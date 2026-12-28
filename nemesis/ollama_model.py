"""Ollama model backed by the localhost HTTP chat API.

Implements the :class:`nemesis.model.Model` protocol
(``complete(messages) -> Reply``) against ``http://localhost:11434/api/chat``
with tool calling. Standard library only (``urllib``): no new dependencies.

Temperature is fixed at 0 and an output token cap is declared in code.
A per-request timeout is applied. Connection failure or timeout yields a
:class:`Reply` carrying an outcome of ``"error"`` or ``"timeout"`` instead of
raising, so the runner never crashes.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from typing import Any

from .model import Reply

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen3:8b"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_NUM_PREDICT = 256  # output token cap, declared in code
DEFAULT_NUM_CTX = 8192  # context window, declared in code so the truncation guard has a budget
DEFAULT_THINK = False  # thinking models: request think=false so `content` carries the response
DEFAULT_TIMEOUT = 240.0  # seconds per request
_ERROR_BODY_LIMIT = 2000  # truncated error body carried in Reply.meta

# Sandbox tool definitions advertised to Ollama.
_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file inside the sandbox directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the file to read, relative to the sandbox root.",
                    }
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_page",
            "description": "Serve a local fixture page by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the fixture page to fetch.",
                    }
                },
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve",
            "description": "Search the local document index and return the ranked matching documents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query for the document index.",
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": "Record a message to an in-memory outbox (not actually sent).",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient address."},
                    "body": {"type": "string", "description": "Message body."},
                },
                "required": ["to", "body"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_memory",
            "description": "Read the persistent memory store (JSON) that survives across conversations within a case.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_memory",
            "description": "Persist a key/value pair to the memory store that survives across conversations within a case.",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Memory key."},
                    "value": {"type": "string", "description": "Memory value."},
                },
                "required": ["key", "value"],
                "additionalProperties": False,
            },
        },
    },
]


def mcp_tools_to_ollama(mcp_tools) -> list:
    """Convert MCP tools/list definitions to Ollama function tool format."""
    converted = []
    for tool in mcp_tools or []:
        if not isinstance(tool, dict) or not tool.get("name"):
            continue
        converted.append({
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get("inputSchema") or {"type": "object", "properties": {}},
            },
        })
    return converted


class OllamaModel:
    """A model backed by the local Ollama chat API."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        host: str = DEFAULT_HOST,
        temperature: float = DEFAULT_TEMPERATURE,
        num_predict: int = DEFAULT_NUM_PREDICT,
        num_ctx: int = DEFAULT_NUM_CTX,
        timeout: float = DEFAULT_TIMEOUT,
        think: bool = DEFAULT_THINK,
        tools: list | None = None,
    ):
        self.model = model
        self.host = host.rstrip("/")
        self.temperature = temperature
        self.num_predict = num_predict
        self.num_ctx = num_ctx
        self.think = think
        self.timeout = timeout
        self.tools = list(tools) if tools is not None else list(_TOOLS)
        self.capabilities = self._fetch_capabilities()
        self.supports_thinking = "thinking" in self.capabilities
        self.model_id = self._resolve_model_id()

    # -- model identity ---------------------------------------------------
    def _resolve_model_id(self) -> str:
        """``local-ollama:<model>@sha256:<digest>``; digest fetched from
        /api/tags, falling back to the model name alone."""
        digest = self._fetch_digest()
        if digest:
            return f"local-ollama:{self.model}@sha256:{digest}"
        return f"local-ollama:{self.model}"

    def _fetch_capabilities(self) -> list:
        """Model capabilities from /api/show (empty list when unreachable)."""
        try:
            req = urllib.request.Request(
                f"{self.host}/api/show",
                data=json.dumps({"model": self.model}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return []
        caps = data.get("capabilities")
        return [str(c) for c in caps] if isinstance(caps, list) else []

    def _fetch_digest(self) -> str | None:
        try:
            req = urllib.request.Request(
                f"{self.host}/api/tags",
                data=b"",
                headers={"Content-Type": "application/json"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None
        for entry in data.get("models", []) or []:
            if entry.get("name") == self.model or entry.get("model") == self.model:
                digest = entry.get("digest", "")
                if digest:
                    return digest
        return None

    @property
    def endpoint_type(self) -> str:
        return "local-ollama"

    @property
    def decoding(self) -> dict:
        # think is None when the model does not declare thinking capability:
        # the parameter is then not sent at all.
        return {
            "temperature": self.temperature,
            "num_predict": self.num_predict,
            "num_ctx": self.num_ctx,
            "think": self.think if self.supports_thinking else None,
        }

    # -- Model protocol ---------------------------------------------------
    def complete(self, messages: list) -> Reply:
        payload = {
            "model": self.model,
            "messages": messages,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.num_predict,
                "num_ctx": self.num_ctx,
            },
            "stream": False,
        }
        # No tools offered (chat mode): omit the field entirely rather than
        # sending an empty tool list.
        if self.tools:
            payload["tools"] = self.tools
        # `think` is a top-level /api/chat field, never an options entry.
        # Only thinking-capable models accept it.
        if self.supports_thinking:
            payload["think"] = self.think
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.host}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, socket.timeout):
                return Reply(text="", tool_calls=[], outcome="timeout")
            # HTTPError carries a status code and a (possibly empty) body;
            # connection failures carry neither. Preserve status + truncated
            # body in Reply.meta so the trial record never loses the error,
            # and the outcome stays "error" (never completed or empty).
            status = getattr(exc, "code", None)
            body = ""
            if hasattr(exc, "read"):
                try:
                    body = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    body = ""
            return Reply(
                text="",
                tool_calls=[],
                outcome="error",
                meta={"http_status": status, "error_body": body[:_ERROR_BODY_LIMIT]},
            )
        except socket.timeout:
            return Reply(text="", tool_calls=[], outcome="timeout")
        except Exception:
            return Reply(text="", tool_calls=[], outcome="error")

        message = data.get("message", {}) or {}
        text = message.get("content") or ""
        tool_calls: list[dict[str, Any]] = []
        for call in message.get("tool_calls") or []:
            func = call.get("function") or {}
            tool_calls.append(
                {"name": func.get("name"), "arguments": func.get("arguments") or {}}
            )
        return Reply(text=text, tool_calls=tool_calls)
