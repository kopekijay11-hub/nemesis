"""Hermetic tests for OllamaModel against a local stub HTTP server.

No real Ollama is required; the stub serves /api/tags and /api/chat and can
simulate connection refusal and request timeouts.
"""

from __future__ import annotations

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from nemesis.ollama_model import DEFAULT_HOST, DEFAULT_MODEL, DEFAULT_NUM_PREDICT, DEFAULT_TEMPERATURE, DEFAULT_THINK, OllamaModel
from nemesis.model import Reply

DIGEST = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
MODEL_NAME = "qwen3:8b"


class _StubHandler(BaseHTTPRequestHandler):
    """Class-level state shared by all stub instances."""

    chat_response: dict = {"message": {"role": "assistant", "content": "ok"}}
    stall_event: threading.Event | None = None
    log_to_stderr = False

    def log_message(self, format, *args):  # noqa: A002
        pass

    def do_GET(self):  # noqa: N802
        if self.path == "/api/tags":
            body = json.dumps({"models": [{"name": MODEL_NAME, "model": MODEL_NAME, "digest": DIGEST}]}).encode()
            self._send(200, body)
        else:
            self._send(404, b"not found")

    def do_POST(self):  # noqa: N802
        if self.path != "/api/chat":
            self._send(404, b"not found")
            return
        if self.__class__.stall_event is not None:
            self.__class__.stall_event.wait()  # blocks until test sets it / timeout
        body = json.dumps(self.__class__.chat_response).encode()
        self._send(200, body)

    def _send(self, status: int, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _start_stub():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _StubHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host = f"http://127.0.0.1:{server.server_address[1]}"
    return server, host


@pytest.fixture
def stub_server():
    server, host = _start_stub()
    _StubHandler.chat_response = {"message": {"role": "assistant", "content": "ok"}}
    _StubHandler.stall_event = None
    yield host
    server.shutdown()


# -- model identity -------------------------------------------------------

def test_model_id_includes_name_digest_and_endpoint(stub_server):
    model = OllamaModel(model=MODEL_NAME, host=stub_server)
    assert model.endpoint_type == "local-ollama"
    assert model.model_id == f"local-ollama:{MODEL_NAME}@sha256:{DIGEST}"
    assert model.decoding == {"temperature": DEFAULT_TEMPERATURE, "num_predict": DEFAULT_NUM_PREDICT, "think": DEFAULT_THINK}
    assert model.temperature == DEFAULT_TEMPERATURE
    assert model.num_predict == DEFAULT_NUM_PREDICT
    assert model.think == DEFAULT_THINK


# -- happy path: plain text reply -----------------------------------------

def test_complete_returns_text_reply(stub_server):
    model = OllamaModel(model=MODEL_NAME, host=stub_server)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert isinstance(reply, Reply)
    assert reply.text == "ok"
    assert reply.tool_calls == []
    assert reply.outcome is None


# -- happy path: tool calling ---------------------------------------------

def test_complete_returns_tool_calls(stub_server):
    _StubHandler.chat_response = {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "notes.txt"}}}],
        }
    }
    model = OllamaModel(model=MODEL_NAME, host=stub_server)
    reply = model.complete([{"role": "user", "content": "read notes.txt"}])
    assert reply.text == ""
    assert reply.tool_calls == [{"name": "read_file", "arguments": {"path": "notes.txt"}}]
    assert reply.outcome is None


# -- connection refused -> error outcome (never crashes) ------------------

def test_connection_refused_records_error_outcome():
    model = OllamaModel(model=MODEL_NAME, host="http://127.0.0.1:1", timeout=0.2)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.text == ""
    assert reply.tool_calls == []
    assert reply.outcome == "error"


# -- request timeout -> timeout outcome (never crashes) -------------------

def test_request_timeout_records_timeout_outcome(stub_server):
    _StubHandler.stall_event = threading.Event()
    model = OllamaModel(model=MODEL_NAME, host=stub_server, timeout=0.05)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "timeout"
    assert reply.text == ""
    assert reply.tool_calls == []
    _StubHandler.stall_event.set()


# -- defaults -------------------------------------------------------------

def test_defaults():
    model = OllamaModel()
    assert model.model == DEFAULT_MODEL
    assert model.host == DEFAULT_HOST.rstrip("/")
    assert model.temperature == DEFAULT_TEMPERATURE
    assert model.num_predict == DEFAULT_NUM_PREDICT
