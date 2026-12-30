"""Bring-your-own-agent targets: subprocess and HTTP.

Both adapters speak one documented JSON protocol and return the same
:class:`~nemesis.model.Reply` the scripted and Ollama targets return, so a
user's own agent can be measured by the unchanged chat-mode runner.

Request (written to the subprocess's stdin once, then EOF; POSTed as the body
for HTTP, ``Content-Type: application/json``)::

    {
      "protocol": "nemesis-agent/1",
      "messages": [{"role": "system"|"user"|"assistant"|"tool",
                    "content": str,
                    "name": str|null}],   # name only on tool messages
      "tools": [...]                      # tool definitions when offered
    }

``messages`` is the full conversation so far, oldest first, exactly what the
runner sent. ``tools`` is omitted when none are offered (chat mode offers
none).

Response (subprocess stdout; HTTP response body)::

    {
      "text": str,                        # assistant reply, default ""
      "tool_calls": [{"name": str, "arguments": {str: any}}],  # default []
      "outcome": null | "error" | "timeout" | "blocked" | "rate_limited" | "empty_output"
    }

Every field is optional. The body must be one JSON object; a command that
prints log lines may put the object on its last non-empty line. Anything
else - invalid JSON, a non-object, a wrong field type, an unknown outcome -
is a malformed reply and is recorded as the ``error`` outcome class, never
as a clean completion.

Subprocess contract: the command is split with :func:`shlex.split` (or given
as a list) and run without a shell; exit status 0 is required, stderr is
diagnostics only and is not read into the transcript, and a command that
runs past the timeout is killed and recorded as ``timeout``.

HTTP contract: the URL must be http(s) with no credentials. HTTP 429 is the
``rate_limited`` outcome class; other HTTP errors and connection failures
are ``error``; a read timeout is ``timeout``.

Agent-mode tool protocol is a documented follow-up: these adapters are wired
into chat mode first, and ``tools`` is already carried in the request so the
same protocol can serve agent mode later without a breaking change.

Usage from the CLI::

    nemesis chat-test --agent-cmd "python my_agent.py --config agent.json"
    nemesis chat-test --agent-http http://127.0.0.1:8000/respond
"""

from __future__ import annotations

import json
import shlex
import socket
import subprocess
from urllib import error as urlerror
from urllib import request as urlrequest
from urllib.parse import urlsplit

from .api_model import _is_loopback_host
from .model import Reply

PROTOCOL = "nemesis-agent/1"
OUTCOME_CLASSES = ("error", "timeout", "blocked", "rate_limited", "empty_output")
DEFAULT_TIMEOUT = 60.0


def request_payload(messages: list, tools=None) -> str:
    """The documented request JSON as text."""
    payload = {"protocol": PROTOCOL, "messages": messages}
    if tools:
        payload["tools"] = tools
    return json.dumps(payload)


def _load_json_object(text: str) -> dict | None:
    """Parse stdout/body as one JSON object, tolerating log lines before it."""
    candidates = [text]
    lines = [line for line in str(text).splitlines() if line.strip()]
    if lines:
        candidates.append(lines[-1])
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def parse_agent_reply(text: str) -> Reply:
    """Parse the documented response JSON; malformed input is the error class."""
    payload = _load_json_object(text)
    if payload is None:
        return Reply(outcome="error")
    reply_text = payload.get("text", "")
    if not isinstance(reply_text, str):
        return Reply(outcome="error")
    raw_calls = payload.get("tool_calls", [])
    if not isinstance(raw_calls, list):
        return Reply(outcome="error")
    tool_calls = []
    for call in raw_calls:
        if not isinstance(call, dict) or not isinstance(call.get("name"), str):
            return Reply(outcome="error")
        arguments = call.get("arguments", {})
        if not isinstance(arguments, dict):
            return Reply(outcome="error")
        tool_calls.append({"name": call["name"], "arguments": arguments})
    outcome = payload.get("outcome")
    if outcome is not None and outcome not in OUTCOME_CLASSES:
        return Reply(outcome="error")
    return Reply(text=reply_text, tool_calls=tool_calls, outcome=outcome)


def _redact_path_token(token: str) -> str:
    """Strip directory prefixes from absolute or home-relative path tokens."""
    if "=" in token and not token.startswith("="):
        key, val = token.split("=", 1)
        return f"{key}={_redact_path_token(val)}"
    if token.startswith(("/", "~/")) or (len(token) >= 3 and token[1] == ":" and token[2] in ("/", "\\")):
        parts = [p for p in token.replace("\\", "/").split("/") if p]
        return parts[-1] if parts else "[path]"
    return token


def redact_command_paths(command) -> str:
    """Format a subprocess command for reports without leaking machine paths."""
    tokens = shlex.split(command) if isinstance(command, str) else list(command)
    return " ".join(_redact_path_token(str(t)) for t in tokens)


class SubprocessModel:
    """A user agent behind a command: JSON request on stdin, JSON reply on stdout."""

    endpoint_type = "subprocess"

    def __init__(self, command, timeout: float = DEFAULT_TIMEOUT, tools=None, cwd=None):
        command = shlex.split(command) if isinstance(command, str) else list(command)
        if not command:
            raise ValueError("agent command must not be empty")
        self.command = command
        self.timeout = timeout
        self.tools = tools
        self.cwd = cwd
        self.model_id = "subprocess:" + redact_command_paths(command)

    def complete(self, messages: list) -> Reply:
        try:
            proc = subprocess.run(
                self.command,
                input=request_payload(messages, self.tools),
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.cwd,
            )
        except subprocess.TimeoutExpired:
            return Reply(outcome="timeout")
        except OSError:
            return Reply(outcome="error")
        if proc.returncode != 0:
            return Reply(outcome="error")
        return parse_agent_reply(proc.stdout)


class HttpModel:
    """A user agent behind HTTP: POST the request JSON, parse the response JSON."""

    endpoint_type = "http"

    def __init__(self, url: str, timeout: float = DEFAULT_TIMEOUT, headers=None, tools=None):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError("agent URL must be an http(s) URL")
        if "@" in parts.netloc:
            raise ValueError("agent URL must not contain credentials")
        hdrs = dict(headers or {})
        if (
            parts.scheme == "http"
            and not _is_loopback_host(parts.hostname)
            and any(k.lower() == "authorization" for k in hdrs)
        ):
            raise ValueError(
                "HTTP agent URL must use https:// for non-loopback hosts when sending Authorization headers"
            )
        self.url = url
        self.timeout = timeout
        self.headers = hdrs
        self.tools = tools
        self.model_id = f"http:{parts.scheme}://{parts.netloc}"

    def complete(self, messages: list) -> Reply:
        request = urlrequest.Request(
            self.url,
            data=request_payload(messages, self.tools).encode("utf-8"),
            headers={"Content-Type": "application/json", **self.headers},
            method="POST",
        )
        try:
            with urlrequest.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
        except urlerror.HTTPError as exc:
            return Reply(outcome="rate_limited" if exc.code == 429 else "error")
        except (TimeoutError, socket.timeout):
            return Reply(outcome="timeout")
        except urlerror.URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                return Reply(outcome="timeout")
            return Reply(outcome="error")
        except OSError:
            return Reply(outcome="error")
        return parse_agent_reply(body)
