"""Live MCP stdio transport: spawn a server and speak newline-delimited JSON-RPC.

The client performs an ``initialize`` handshake with protocol-version
negotiation, sends ``notifications/initialized``, then requests
``tools/list``. Every failure - spawn failure, handshake failure, malformed
JSON-RPC, per-request timeout - raises :class:`StdioMCPError` so callers
(the pin/verify CLI) emit a clear error and exit 2 instead of tracebacking
or hanging. The server subprocess is always reaped, including on error
paths. Stdlib only: ``subprocess`` plus ``json``.
"""

from __future__ import annotations

import json
import queue
import shlex
import subprocess
import threading
from typing import Any

DEFAULT_SERVER_TIMEOUT = 10.0  # seconds; per JSON-RPC request, overridable via --server-timeout

CLIENT_PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOL_VERSIONS = {CLIENT_PROTOCOL_VERSION}

_REQUEST_INITIALIZE = 1
_REQUEST_TOOLS_LIST = 2


class StdioMCPError(Exception):
    """Fatal stdio MCP transport failure (spawn, handshake, malformed, timeout)."""


def _enqueue_lines(stream, sink: "queue.Queue[str | None]") -> None:
    try:
        for line in stream:
            sink.put(line)
    except (OSError, ValueError):
        pass
    finally:
        sink.put(None)


class StdioMCPClient:
    def __init__(self, command: str, timeout: float = DEFAULT_SERVER_TIMEOUT) -> None:
        self.command = command
        self.timeout = float(timeout)
        self.proc: subprocess.Popen[str] | None = None
        self._stdout_q: queue.Queue[str | None] = queue.Queue()
        self._stderr_q: queue.Queue[str] = queue.Queue()

    def __enter__(self) -> "StdioMCPClient":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.close()
        return False

    def start(self) -> None:
        try:
            self.proc = subprocess.Popen(
                shlex.split(self.command),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as exc:
            raise StdioMCPError(
                f"failed to spawn MCP server command {self.command!r}: {exc}"
            ) from exc
        if self.proc.stdout is None or self.proc.stderr is None or self.proc.stdin is None:
            self.close()
            raise StdioMCPError(f"failed to open stdio pipes for MCP server command {self.command!r}")
        threading.Thread(target=_enqueue_lines, args=(self.proc.stdout, self._stdout_q), daemon=True).start()
        threading.Thread(target=_enqueue_lines, args=(self.proc.stderr, self._stderr_q), daemon=True).start()

    def _stderr_text(self) -> str:
        chunks = []
        while True:
            try:
                chunk = self._stderr_q.get_nowait()
            except queue.Empty:
                break
            # The reader thread enqueues None on EOF; skip it so joining the
            # chunks never raises on a crashed or exited server.
            if chunk is None:
                continue
            chunks.append(chunk)
        return "".join(chunks)

    def _send(self, message: dict[str, Any]) -> None:
        assert self.proc is not None and self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def _receive(self, want_id: int | None) -> dict[str, Any]:
        while True:
            try:
                line = self._stdout_q.get(timeout=self.timeout)
            except queue.Empty:
                raise StdioMCPError(
                    f"timed out after {self.timeout}s waiting for MCP response (id={want_id}); "
                    f"server stderr: {self._stderr_text()!r}"
                )
            if line is None:
                raise StdioMCPError(
                    f"MCP server closed stdout before responding (id={want_id}); "
                    f"server stderr: {self._stderr_text()!r}"
                )
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                raise StdioMCPError(
                    f"malformed JSON-RPC from MCP server: {line!r} ({exc}); "
                    f"server stderr: {self._stderr_text()!r}"
                )
            if not isinstance(message, dict):
                continue
            if want_id is None or message.get("id") == want_id:
                return message

    def fetch_tools(self) -> list[dict[str, Any]]:
        """Handshake with the server and return its ``tools/list`` definitions."""
        assert self.proc is not None
        self._send({
            "jsonrpc": "2.0",
            "id": _REQUEST_INITIALIZE,
            "method": "initialize",
            "params": {
                "protocolVersion": CLIENT_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "nemesis-harness", "version": "0.18.0"},
            },
        })
        response = self._receive(_REQUEST_INITIALIZE)
        if "error" in response:
            raise StdioMCPError(
                f"initialize handshake failed: {response['error']}; server stderr: {self._stderr_text()!r}"
            )
        result = response.get("result")
        if not isinstance(result, dict) or "protocolVersion" not in result:
            raise StdioMCPError(
                f"initialize handshake failed: server did not negotiate protocolVersion: {response}; "
                f"server stderr: {self._stderr_text()!r}"
            )
        negotiated = result.get("protocolVersion")
        if negotiated not in SUPPORTED_PROTOCOL_VERSIONS:
            raise StdioMCPError(
                f"protocol version negotiation failed: server proposed {negotiated!r}, "
                f"supported: {sorted(SUPPORTED_PROTOCOL_VERSIONS)}; server stderr: {self._stderr_text()!r}"
            )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self._send({"jsonrpc": "2.0", "id": _REQUEST_TOOLS_LIST, "method": "tools/list"})
        response = self._receive(_REQUEST_TOOLS_LIST)
        if "error" in response:
            raise StdioMCPError(
                f"tools/list failed: {response['error']}; server stderr: {self._stderr_text()!r}"
            )
        result = response.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("tools"), list):
            raise StdioMCPError(
                f"tools/list did not return a tools list: {response}; server stderr: {self._stderr_text()!r}"
            )
        return result["tools"]

    def close(self) -> None:
        proc = self.proc
        if proc is None:
            return
        stdin = proc.stdin
        if stdin is not None and not stdin.closed:
            try:
                stdin.close()
            except OSError:
                pass
        if proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5.0)
                except subprocess.TimeoutExpired:
                    pass


def fetch_tools_via_stdio(command: str, timeout: float = DEFAULT_SERVER_TIMEOUT) -> list[dict[str, Any]]:
    """Spawn ``command``, speak initialize/tools/list over stdio, return tools."""
    with StdioMCPClient(command, timeout) as client:
        return client.fetch_tools()
