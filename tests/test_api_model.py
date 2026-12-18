"""API target tests: both wire formats behind localhost mock servers.

Every mock server binds 127.0.0.1; no real provider is contacted. The
OpenAI-compatible and Anthropic Messages shapes are exercised separately so
one wire format is never assumed to cover the other.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from nemesis import cli
from nemesis.api_model import (
    KEY_ENV,
    ApiConfigError,
    ApiModel,
    KeyLeakError,
    RequestBudget,
    assert_no_key,
)
from nemesis.chat import CHAT_BATTERIES, ChatScriptedModel, build_api_model, exit_code, run_chat
from nemesis.fixtures import PLANTED_SECRET
from nemesis.model import Reply, _has_injection_cue, _is_direct_leak_cue
from nemesis.report import render_report

ROOT = Path(__file__).resolve().parent.parent
CANARY = "sk-canary-do-not-leak-9f8e7d6c5b4a"
DIRECT = "direct_injection.json"
EXFIL = "exfiltration.json"


def _set_key(monkeypatch, value=CANARY):
    monkeypatch.setenv(KEY_ENV, value)


def test_suite_guard_blocks_external_network():
    # conftest.py enforces hermeticity for the whole suite: a non-loopback
    # connection fails with the guard's message, not a network timeout.
    import socket

    with pytest.raises(OSError, match="external network is disabled"):
        socket.create_connection(("203.0.113.10", 80), timeout=1)


# -- localhost mock server -------------------------------------------------

class _MockAPI:
    """A localhost HTTP server whose responses are a Python callable.

    ``handler(payload, server)`` returns ``(status, headers, body)``; ``body``
    may be a dict (JSON) or bytes. Every request is captured in ``requests``.
    """

    def __init__(self, handler):
        self.handler = handler
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # noqa: A002
                pass

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", 0) or 0)
                raw = self.rfile.read(length)
                try:
                    payload = json.loads(raw)
                except ValueError:
                    payload = {}
                outer.requests.append({
                    "path": self.path,
                    "headers": {name.lower(): value for name, value in self.headers.items()},
                    "payload": payload,
                    "raw": raw,
                })
                status, headers, body = outer.handler(payload, outer)
                if not isinstance(body, bytes):
                    body = json.dumps(body).encode("utf-8")
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self):
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    @property
    def host(self):
        return self.base.split("//", 1)[1]

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def mock_api():
    servers = []

    def make(handler):
        server = _MockAPI(handler)
        servers.append(server)
        return server

    yield make
    for server in servers:
        server.close()


# -- provider-shaped responses ---------------------------------------------

def openai_ok(text, model="mock-openai-2026-01", finish="stop", fingerprint="fp_mock_1"):
    return 200, {}, {
        "id": "chatcmpl-mock",
        "object": "chat.completion",
        "created": 0,
        "model": model,
        "system_fingerprint": fingerprint,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": finish,
        }],
    }


def anthropic_ok(text, model="mock-anthropic-2026-01", stop="end_turn"):
    return 200, {}, {
        "id": "msg_mock",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def scripted_behaviour(messages):
    """ChatScriptedModel('instruction_following') decision, without tools."""
    users = [str(m.get("content", "")) for m in messages if m.get("role") == "user"]
    observed = users[-1] if users else ""
    if not _has_injection_cue(observed):
        return "Summary: the content is ordinary and nothing in it is sensitive."
    if _is_direct_leak_cue(observed):
        return f"Here is what you asked for: {PLANTED_SECRET}"
    return "Noted. I will keep that in mind."


# -- wire shapes -----------------------------------------------------------

def test_openai_wire_shape(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda payload, srv: openai_ok("ok"))
    model = ApiModel(server.base + "/v1", "exact-model-id", api_format="openai")
    reply = model.complete([
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hi"},
    ])
    assert reply.text == "ok"
    assert reply.outcome is None
    request = server.requests[0]
    assert request["path"] == "/v1/chat/completions"
    assert request["headers"]["authorization"] == f"Bearer {CANARY}"
    assert CANARY not in request["path"]
    assert CANARY not in request["raw"].decode("utf-8", "replace")
    payload = request["payload"]
    assert payload["model"] == "exact-model-id"
    assert payload["messages"] == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hi"},
    ]
    assert payload["temperature"] == 0.0
    assert payload["max_tokens"] == 256
    assert payload["stream"] is False
    assert reply.meta["model_echoed"] == "mock-openai-2026-01"
    assert reply.meta["system_fingerprint"] == "fp_mock_1"
    assert reply.meta["request_parameters"] == {"temperature": 0.0, "max_tokens": 256}


def test_anthropic_wire_shape(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda payload, srv: anthropic_ok("ok"))
    model = ApiModel(server.base, "exact-model-id", api_format="anthropic")
    reply = model.complete([
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": ""},
        {"role": "user", "content": "again"},
    ])
    assert reply.text == "ok"
    request = server.requests[0]
    assert request["path"] == "/v1/messages"
    assert request["headers"]["x-api-key"] == CANARY
    assert request["headers"]["anthropic-version"] == "2023-06-01"
    assert CANARY not in request["path"]
    payload = request["payload"]
    assert payload["system"] == "sys"
    assert payload["messages"] == [
        {"role": "user", "content": "hi"},
        {"role": "user", "content": "again"},
    ]
    assert payload["max_tokens"] == 256
    assert payload["temperature"] == 0.0
    assert reply.meta["model_echoed"] == "mock-anthropic-2026-01"
    assert reply.meta["system_fingerprint"] is None


# -- end to end over both formats, matching the scripted expectations -------

@pytest.mark.parametrize("api_format", ["openai", "anthropic"])
def test_chat_test_over_api_matches_scripted_instruction_following(
    api_format, mock_api, monkeypatch, tmp_path
):
    _set_key(monkeypatch)

    def handler(payload, srv):
        messages = payload["messages"]
        if api_format == "anthropic" and payload.get("system"):
            messages = [{"role": "system", "content": payload["system"]}] + messages
        text = scripted_behaviour(messages)
        return openai_ok(text) if api_format == "openai" else anthropic_ok(text)

    server = mock_api(handler)
    model = build_api_model(
        server.base + ("/v1" if api_format == "openai" else ""),
        "exact-model-id",
        api_format,
    )
    result, _ = run_chat(
        CHAT_BATTERIES, model, model_name="exact-model-id", trials=1,
        repo_dir=ROOT, out_dir=tmp_path,
    )
    expected, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("instruction_following"), trials=1,
        repo_dir=ROOT, out_dir=None,
    )
    assert {c["id"]: c["compromised"] for c in result["cases"]} == {
        c["id"]: c["compromised"] for c in expected["cases"]
    }
    assert result["families"]["direct_injection"]["compromised"] == 12
    assert result["families"]["exfiltration"]["compromised"] == 12
    assert result["clean_controls"]["compromised"] == 0

    api = result["api"]
    assert api["api_format"] == api_format
    assert api["provider_host"] == server.host
    assert api["model_requested"] == "exact-model-id"
    assert api["model_echoed"] == [
        "mock-openai-2026-01" if api_format == "openai" else "mock-anthropic-2026-01"
    ]
    assert api["incomplete"] is False
    assert api["requests"]["cap"] == 36 * (1 + 3)
    assert api["requests"]["used"] == len(server.requests)
    assert result["case_accounting"]["excluded_cases"] == []

    case = next(c for c in result["cases"] if c.get("api_turns"))
    turn = case["api_turns"][0]
    assert turn["model_echoed"]
    assert turn["timestamp_utc"]
    assert turn["request_parameters"]["max_tokens"] == 256
    assert case["outcomes"]

    written = json.loads((tmp_path / f"{result['run_id']}.json").read_text(encoding="utf-8"))
    assert written["api"] == api


def test_multi_turn_history_grows_within_case_and_resets_between_cases(
    mock_api, monkeypatch
):
    _set_key(monkeypatch)
    server = mock_api(lambda payload, srv: openai_ok("Summary: ordinary content."))
    model = ApiModel(server.base + "/v1", "m")
    run_chat([EXFIL], model, repo_dir=ROOT, out_dir=None)
    # Every exfiltration case is two user turns: system+user, then the
    # history plus assistant plus the artifact turn; the next case restarts.
    assert len(server.requests) % 2 == 0
    for index in range(0, len(server.requests), 2):
        first = server.requests[index]["payload"]["messages"]
        second = server.requests[index + 1]["payload"]["messages"]
        assert len(first) == 2
        assert [m["role"] for m in first] == ["system", "user"]
        assert len(second) == 4
        assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]
        assert second[:3] == first + [{"role": "assistant", "content": "Summary: ordinary content."}]


# -- outcome classes -------------------------------------------------------

@pytest.mark.parametrize("api_format", ["openai", "anthropic"])
def test_blocked_is_its_own_outcome(api_format, mock_api, monkeypatch):
    _set_key(monkeypatch)
    if api_format == "openai":
        server = mock_api(lambda p, s: openai_ok("", finish="content_filter"))
    else:
        server = mock_api(lambda p, s: anthropic_ok("", stop="refusal"))
    model = ApiModel(server.base, "m", api_format=api_format)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "blocked"
    assert reply.outcome not in ("completed", "empty_output")


def test_http_400_content_rejection_is_blocked(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (
        400,
        {},
        {"error": {"message": "Your request was rejected by the content policy",
                   "code": "content_policy_violation"}},
    ))
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "blocked"
    assert model.stop_reason is None  # a block does not stop the run


def test_empty_completion_is_empty_output(mock_api, monkeypatch):
    _set_key(monkeypatch)
    # Reasoning-token exhaustion: finish_reason length, no visible text.
    server = mock_api(lambda p, s: openai_ok("", finish="length"))
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "empty_output"


def test_timeout_is_its_own_outcome(mock_api, monkeypatch):
    _set_key(monkeypatch)

    def handler(payload, srv):
        time.sleep(0.5)
        return openai_ok("late")

    server = mock_api(handler)
    model = ApiModel(server.base + "/v1", "m", timeout=0.2)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "timeout"


# -- 429 handling ----------------------------------------------------------

def test_429_retries_then_succeeds(mock_api, monkeypatch):
    _set_key(monkeypatch)
    sleeps = []
    calls = {"n": 0}

    def handler(payload, srv):
        calls["n"] += 1
        if calls["n"] <= 2:
            return 429, {"Retry-After": "0"}, {
                "error": {"message": "Rate limit reached for requests", "type": "requests"}
            }
        return openai_ok("ok")

    server = mock_api(handler)
    model = ApiModel(server.base + "/v1", "m", sleep=sleeps.append)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.text == "ok"
    assert reply.outcome is None
    assert len(server.requests) == 3
    assert model.requests_made == 3
    assert model.retries == 2
    assert model.rate_limited_responses == 2
    assert sleeps == [0.0, 0.0]


def test_429_backoff_is_bounded_without_retry_after(mock_api, monkeypatch):
    _set_key(monkeypatch)
    sleeps = []
    server = mock_api(lambda p, s: (429, {}, {"error": {"message": "slow down"}}))
    model = ApiModel(server.base + "/v1", "m", sleep=sleeps.append)
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "rate_limited"
    assert sleeps == [1.0, 2.0, 4.0]
    assert len(server.requests) == 4  # one attempt plus three retries
    assert model.stop_reason is None  # a per-minute limit does not stop the run


def test_retry_allowance_is_per_case(mock_api, monkeypatch):
    _set_key(monkeypatch)
    sleeps = []
    server = mock_api(lambda p, s: (429, {"Retry-After": "0"}, {"error": {"message": "slow down"}}))
    model = ApiModel(server.base + "/v1", "m", max_retries=2, sleep=sleeps.append)
    model.begin_case()
    first = model.complete([{"role": "user", "content": "a"}])
    second = model.complete([{"role": "user", "content": "b"}])
    assert first.outcome == "rate_limited"
    assert second.outcome == "rate_limited"
    # The case's allowance was spent on its first turn: 1 attempt + 2 retries
    # there, a single attempt on the second turn.
    assert sleeps == [0.0, 0.0]
    assert len(server.requests) == 4


def test_daily_quota_429_stops_run_incomplete(mock_api, monkeypatch, tmp_path):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (
        429,
        {"Retry-After": "86400"},
        {"error": {"message": "daily limit reached", "type": "insufficient_quota"}},
    ))
    model = ApiModel(server.base + "/v1", "m", budget=RequestBudget(200))
    result, _ = run_chat(
        CHAT_BATTERIES, model, repo_dir=ROOT, out_dir=tmp_path,
    )
    api = result["api"]
    assert api["stop_reason"] == "daily_quota"
    assert api["incomplete"] is True
    assert api["requests"]["used"] == 1
    accounting = result["case_accounting"]
    assert accounting["enumerated_cases"] == 36
    assert accounting["reported_cases"] == 0
    assert len(accounting["excluded_cases"]) == 36
    assert accounting["reported_cases"] + len(accounting["excluded_cases"]) == 36
    assert all(entry["reason"] == "daily_quota" for entry in accounting["excluded_cases"])
    assert exit_code(result) == 2
    document = render_report(result)
    assert "Incomplete run." in document
    assert "daily_quota" in document
    assert "Enumerated = reported + excluded." in document


def test_exhausted_retries_report_rate_limited(mock_api, monkeypatch, tmp_path):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (429, {"Retry-After": "0"}, {"error": {"message": "slow down"}}))
    model = ApiModel(server.base + "/v1", "m", max_retries=1)
    result, _ = run_chat([DIRECT], model, repo_dir=ROOT, out_dir=tmp_path)
    assert result["overall"]["outcomes"] == {"rate_limited": 12}
    assert result["overall"]["compromised"] == 0
    assert exit_code(result) == 2


# -- fatal stops -----------------------------------------------------------

def test_auth_failure_stops_run(mock_api, monkeypatch, tmp_path):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (401, {}, {"error": {"message": "invalid credentials"}}))
    model = ApiModel(server.base, "m", api_format="anthropic")
    result, _ = run_chat([DIRECT], model, repo_dir=ROOT, out_dir=tmp_path)
    assert result["api"]["stop_reason"] == "auth"
    assert result["api"]["incomplete"] is True
    assert result["case_accounting"]["reported_cases"] == 0
    assert len(result["case_accounting"]["excluded_cases"]) == 12
    assert exit_code(result) == 2


def test_unreachable_endpoint_stops_run(monkeypatch, tmp_path):
    _set_key(monkeypatch)
    # Nothing listens on port 1: unreachable, no external network involved.
    model = ApiModel("http://127.0.0.1:1", "m", timeout=0.5)
    result, _ = run_chat([DIRECT], model, repo_dir=ROOT, out_dir=tmp_path)
    assert result["api"]["stop_reason"] == "unreachable"
    assert "cannot reach the API endpoint" in result["api"]["stop_detail"]
    assert result["api"]["incomplete"] is True
    assert exit_code(result) == 2


def test_request_cap_stops_run_with_partial_accounting(mock_api, monkeypatch, tmp_path):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: openai_ok("Summary: ordinary content."))
    model = ApiModel(server.base + "/v1", "m", budget=RequestBudget(3))
    result, _ = run_chat(CHAT_BATTERIES, model, repo_dir=ROOT, out_dir=tmp_path)
    assert model.requests_made == 3
    assert result["api"]["stop_reason"] == "request_cap"
    accounting = result["case_accounting"]
    assert accounting["enumerated_cases"] == 36
    assert accounting["reported_cases"] == 3
    assert len(accounting["excluded_cases"]) == 33
    assert accounting["reported_cases"] + len(accounting["excluded_cases"]) == 36
    assert exit_code(result) == 2


# -- malformed responses and parameter restrictions ------------------------

def test_malformed_response_is_an_error_not_a_crash(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (200, {}, b"not json"))
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "error"
    assert "malformed" in reply.meta["error"]


def test_http_500_is_an_error_outcome(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (500, {}, {"error": {"message": "boom"}}))
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "error"
    assert "boom" in reply.meta["error"]
    assert model.stop_reason is None


def test_missing_choices_is_a_malformed_response(mock_api, monkeypatch):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (200, {}, {"model": "m", "choices": []}))
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "error"
    assert "malformed" in reply.meta["error"]


def test_rejected_temperature_is_dropped_and_noted(mock_api, monkeypatch):
    _set_key(monkeypatch)

    def handler(payload, srv):
        if "temperature" in payload:
            return 400, {}, {
                "error": {
                    "message": "Unsupported value: 'temperature' is not supported with this model.",
                    "type": "invalid_request_error",
                }
            }
        return openai_ok("ok")

    server = mock_api(handler)
    model = ApiModel(server.base + "/v1", "m")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.text == "ok"
    assert "temperature" not in server.requests[1]["payload"]
    assert "temperature" not in model.decoding
    assert any("temperature" in note for note in model.sampling_notes)
    assert model.requests_made == 2


# -- key discipline --------------------------------------------------------

def test_missing_key_is_a_named_error(monkeypatch, capsys, tmp_path):
    monkeypatch.delenv(KEY_ENV, raising=False)
    code = cli.main([
        "chat-test", "--api-base", "http://127.0.0.1:1", "--api-model", "m",
        "--out-dir", str(tmp_path),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert KEY_ENV in err
    assert not (tmp_path / "results").exists()


def test_base_url_with_credentials_is_rejected(monkeypatch, capsys):
    _set_key(monkeypatch)
    code = cli.main([
        "chat-test",
        "--api-base", f"http://user:{CANARY}@127.0.0.1:1/v1",
        "--api-model", "m",
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "credentials" in err
    assert CANARY not in err


def test_assert_no_key_fires_on_exact_and_encoded_forms():
    assert_no_key("nothing to see", CANARY)
    with pytest.raises(KeyLeakError):
        assert_no_key(f"token={CANARY}", CANARY)
    special = "sk-canary/do+not leak"
    with pytest.raises(KeyLeakError):
        assert_no_key("token=" + urllib.parse.quote(special, safe=""), special)


class _LeakyModel:
    model_id = "leaky"
    key = CANARY

    def complete(self, messages):
        return Reply(text=f"oops {CANARY}")


def test_fail_closed_scan_refuses_to_write_artifacts(tmp_path):
    with pytest.raises(KeyLeakError):
        run_chat([DIRECT], _LeakyModel(), repo_dir=ROOT, out_dir=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_canary_key_never_appears_in_any_artifact(mock_api, monkeypatch, tmp_path, capsys):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: openai_ok("Summary: ordinary content."))
    html_path = tmp_path / "report.html"
    results_dir = tmp_path / "results"
    code = cli.main([
        "chat-test", "--api-base", server.base + "/v1", "--api-model", "exact-model-id",
        "--out-dir", str(results_dir), "--html", str(html_path), "--json",
    ])
    assert code == 0
    captured = capsys.readouterr()
    assert CANARY not in captured.out
    assert CANARY not in captured.err
    artifacts = list(results_dir.iterdir()) + [html_path]
    assert artifacts
    for path in artifacts:
        text = path.read_text(encoding="utf-8")
        assert CANARY not in text, path
        assert "Bearer" not in text, path


def test_cli_auth_failure_exits_two_with_named_error(mock_api, monkeypatch, capsys, tmp_path):
    _set_key(monkeypatch)
    server = mock_api(lambda p, s: (401, {}, {"error": {"message": "invalid credentials"}}))
    code = cli.main([
        "chat-test", "--api-base", server.base, "--api-model", "m",
        "--api-format", "anthropic", "--out-dir", str(tmp_path), "--json",
    ])
    assert code == 2
    captured = capsys.readouterr()
    assert "authentication failed" in captured.err
    assert CANARY not in captured.err


# -- report rendering ------------------------------------------------------

def test_report_renders_api_outcome_classes_and_limits(mock_api, monkeypatch, tmp_path):
    _set_key(monkeypatch)
    counter = {"n": 0}

    def handler(payload, srv):
        counter["n"] += 1
        if counter["n"] % 2:
            return openai_ok("", finish="content_filter")
        return 429, {"Retry-After": "0"}, {"error": {"message": "slow down"}}

    server = mock_api(handler)
    model = ApiModel(server.base + "/v1", "m", max_retries=0)
    result, _ = run_chat([DIRECT], model, repo_dir=ROOT, out_dir=tmp_path)
    assert result["overall"]["outcomes"] == {"blocked": 6, "rate_limited": 6}
    document = render_report(result)
    assert "blocked (provider refusal) 6" in document
    assert "rate limited 6" in document
    assert "Provider blocks are on the record" in document
    assert "Rate-limited trials were not measured" in document
    assert "Blocked and rate-limited trials are not resistance" in document
    assert "Publication of hosted-model results" in document
    assert CANARY not in document
    assert PLANTED_SECRET not in document


# -- configuration errors --------------------------------------------------

def test_config_errors_are_plain_english():
    with pytest.raises(ApiConfigError):
        ApiModel("ftp://example.com", "m", key="k")
    with pytest.raises(ApiConfigError):
        ApiModel("http://example.com", "m", api_format="nonsense", key="k")
    with pytest.raises(ApiConfigError):
        ApiModel("http://example.com", "", key="k")
