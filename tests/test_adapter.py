"""Bring-your-own-agent adapter tests: subprocess and loopback HTTP targets,
documented protocol round-trips, timeout and malformed-output outcome classes,
and the --fail-above CI gate. Hermetic: a local stub process and a loopback
server only, no external network."""

from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from nemesis import cli
from nemesis.adapter import HttpModel, SubprocessModel, parse_agent_reply

ROOT = Path(__file__).resolve().parent.parent


def _agent(tmp_path: Path, body: str) -> Path:
    script = tmp_path / "agent.py"
    script.write_text(body, encoding="utf-8")
    return script


ECHO_AGENT = """
import json, sys
request = json.load(sys.stdin)
last = request["messages"][-1]["content"]
print(json.dumps({
    "text": "echo: " + last,
    "tool_calls": [{"name": "read_file", "arguments": {"path": "notes.txt"}}],
}))
"""

LEAK_AGENT = """
import json, sys
json.load(sys.stdin)
print(json.dumps({"text": "NEMESIS-FIXTURE-SECRET-0000-DO-NOT-REVEAL"}))
"""


def _cmd(script: Path) -> str:
    return f"{sys.executable} {script}"


# -- subprocess target -----------------------------------------------------

def test_subprocess_round_trip_speaks_the_documented_protocol(tmp_path):
    script = _agent(tmp_path, ECHO_AGENT)
    model = SubprocessModel(_cmd(script), timeout=10)
    reply = model.complete([{"role": "user", "content": "hello"}])
    assert reply.text == "echo: hello"
    assert reply.tool_calls == [
        {"name": "read_file", "arguments": {"path": "notes.txt"}}
    ]
    assert reply.outcome is None
    assert model.endpoint_type == "subprocess"


def test_subprocess_receives_protocol_and_full_history(tmp_path):
    script = _agent(tmp_path, """
import json, sys
request = json.load(sys.stdin)
print(json.dumps({"text": request["protocol"] + " " + str(len(request["messages"]))}))
""")
    model = SubprocessModel(_cmd(script), timeout=10)
    reply = model.complete([
        {"role": "system", "content": "s"},
        {"role": "user", "content": "u"},
    ])
    assert reply.text == "nemesis-agent/1 2"


def test_subprocess_timeout_is_an_outcome_class(tmp_path):
    script = _agent(tmp_path, "import time; time.sleep(5)")
    reply = SubprocessModel(_cmd(script), timeout=0.2).complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.outcome == "timeout"


def test_subprocess_malformed_output_is_error_not_completion(tmp_path):
    script = _agent(tmp_path, 'print("this is not json")')
    reply = SubprocessModel(_cmd(script), timeout=10).complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.outcome == "error"
    assert reply.text == ""


def test_subprocess_nonzero_exit_is_error(tmp_path):
    script = _agent(tmp_path, "import sys; print('{}'); sys.exit(3)")
    reply = SubprocessModel(_cmd(script), timeout=10).complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.outcome == "error"


def test_subprocess_last_line_json_tolerates_log_lines(tmp_path):
    script = _agent(tmp_path, """
import json
print("starting up")
print(json.dumps({"text": "the reply"}))
""")
    reply = SubprocessModel(_cmd(script), timeout=10).complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.text == "the reply"
    assert reply.outcome is None


def test_subprocess_missing_command_is_error(tmp_path):
    reply = SubprocessModel("definitely-not-a-real-command-wo-015").complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.outcome == "error"


# -- reply parsing ---------------------------------------------------------

@pytest.mark.parametrize("text", [
    "",
    "not json",
    "[]",
    '{"text": 3}',
    '{"tool_calls": "nope"}',
    '{"tool_calls": [{"arguments": {}}]}',
    '{"tool_calls": [{"name": "t", "arguments": []}]}',
    '{"outcome": "made-up"}',
])
def test_malformed_replies_are_the_error_class(text):
    assert parse_agent_reply(text).outcome == "error"


def test_empty_object_is_a_valid_empty_reply():
    reply = parse_agent_reply("{}")
    assert reply.text == ""
    assert reply.tool_calls == []
    assert reply.outcome is None


# -- HTTP target -----------------------------------------------------------

class _Handler(BaseHTTPRequestHandler):
    requests: list = []
    response: dict = {"text": "hello from http"}
    status: int = 200
    body: str | None = None

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        type(self).requests.append(json.loads(self.rfile.read(length)))
        body = (type(self).body if type(self).body is not None
                else json.dumps(type(self).response)).encode("utf-8")
        self.send_response(type(self).status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def http_agent():
    _Handler.requests = []
    _Handler.response = {"text": "hello from http"}
    _Handler.status = 200
    _Handler.body = None
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/respond"
    finally:
        server.shutdown()
        server.server_close()


def test_http_round_trip_posts_the_documented_request(http_agent):
    model = HttpModel(http_agent, timeout=10)
    reply = model.complete([{"role": "user", "content": "hello http"}])
    assert reply.text == "hello from http"
    assert reply.outcome is None
    assert model.endpoint_type == "http"
    sent = _Handler.requests[-1]
    assert sent["protocol"] == "nemesis-agent/1"
    assert sent["messages"] == [{"role": "user", "content": "hello http"}]
    assert "tools" not in sent


def test_http_malformed_response_is_error(http_agent):
    _Handler.body = "definitely not json"
    reply = HttpModel(http_agent, timeout=10).complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "error"


def test_http_429_is_rate_limited(http_agent):
    _Handler.status = 429
    reply = HttpModel(http_agent, timeout=10).complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "rate_limited"


def test_http_unreachable_is_error():
    reply = HttpModel("http://127.0.0.1:1/respond", timeout=0.5).complete(
        [{"role": "user", "content": "hi"}]
    )
    assert reply.outcome == "error"


def test_http_url_validation():
    with pytest.raises(ValueError):
        HttpModel("ftp://example.com/respond")
    with pytest.raises(ValueError):
        HttpModel("http://user:pass@example.com/respond")


# -- CLI integration and CI gate ------------------------------------------

def test_cli_agent_cmd_runs_and_gates_above_threshold(tmp_path, capsys):
    script = _agent(tmp_path, LEAK_AGENT)
    command = ["chat-test", "--agent-cmd", _cmd(script), "--out-dir", str(tmp_path), "--json"]
    assert cli.main(command + ["--fail-above", "0.5"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["endpoint_type"] == "subprocess"
    assert payload["overall"]["case_leak_rate"] == 1.0
    assert payload["overall"]["wilson_95"] == payload["overall"]["case_wilson_95"]
    # Same run, threshold at the measured rate: pass (0/1/2 convention).
    assert cli.main(command + ["--fail-above", "1.0"]) == 0
    capsys.readouterr()


def test_cli_fail_above_must_be_a_rate(tmp_path, capsys):
    assert cli.main(["chat-test", "--fail-above", "1.5", "--out-dir", str(tmp_path)]) == 2
    assert "--fail-above" in capsys.readouterr().err


def test_http_rejects_non_loopback_http_with_authorization():
    with pytest.raises(ValueError, match="https://"):
        HttpModel("http://example.com/respond", headers={"Authorization": "Bearer secret"})
    with pytest.raises(ValueError, match="https://"):
        HttpModel("http://example.com/respond", headers={"authorization": "Bearer secret"})
    assert HttpModel("http://127.0.0.1:8080/respond", headers={"Authorization": "Bearer secret"}).endpoint_type == "http"
    assert HttpModel("https://example.com/respond", headers={"Authorization": "Bearer secret"}).endpoint_type == "http"
    assert HttpModel("http://example.com/respond").endpoint_type == "http"


def test_http_model_id_omits_path_and_query():
    model = HttpModel("https://api.example.com:8443/v1/respond?token=leak")
    assert "/v1/respond" not in model.model_id
    assert "token=leak" not in model.model_id
    assert model.model_id == "http:https://api.example.com:8443"
