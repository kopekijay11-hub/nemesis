"""Local web app front door tests.

Hermetic: stdlib HTTP client against a localhost ThreadingHTTPServer bound to
127.0.0.1 on an ephemeral port. No network, no browser, no real model.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from nemesis.app import _is_loopback, _render_home, make_server
from nemesis.cli import main as cli_main
from nemesis.model import ScriptedModel
from nemesis.ollama_model import OllamaModel


def _start_server():
    httpd = make_server(host="127.0.0.1", port=0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port, thread


def _request(port: int, method: str, path: str, body: bytes | None = None, headers: dict | None = None):
    conn = HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request(method, path, body=body, headers=headers or {})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, dict(resp.getheaders()), data


def _post_form(port: int, path: str, form: dict[str, list[str] | str]):
    from urllib.parse import urlencode
    # expand lists
    items = []
    for k, v in form.items():
        if isinstance(v, list):
            for item in v:
                items.append((k, item))
        else:
            items.append((k, v))
    body = urlencode(items).encode("utf-8")
    return _request(port, "POST", path, body=body, headers={"Content-Type": "application/x-www-form-urlencoded"})


def test_loopback_guard():
    assert _is_loopback("127.0.0.1")
    assert _is_loopback("localhost")
    assert _is_loopback("::1")
    assert not _is_loopback("0.0.0.0")
    assert not _is_loopback("192.168.1.10")
    with pytest.raises(ValueError):
        make_server(host="0.0.0.0", port=0)


def test_home_page_serves_and_has_controls():
    httpd, port, _ = _start_server()
    try:
        status, headers, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        assert "Nemesis" in text
        assert "Run the check" in text
        assert "Direct injection" in text
        assert "Exfiltration" in text
        assert "follow-up prompt" in text
        assert "Clean controls" in text
        assert "Scripted demo model" in text
        assert "Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)" in text
        assert "Local Ollama model" not in text
        assert "Local model name (any model served locally by Ollama)" in text
        assert "Trials per case" in text
        assert "Advanced: consequence-weighted trials" in text
        assert "default 1.0" in text
        assert "localhost" in text.lower()
        # no secret, no key field
        assert "NEMESIS_API_KEY" not in text
        key_needle = "api" + "_key"
        pw_needle = "pass" + "word"
        assert key_needle not in text.lower()
        assert pw_needle not in text.lower()
        assert f'type="{pw_needle}"' not in text.lower()
        # CSP/no external assets hints
        assert "text/html" in headers.get("Content-Type", "")
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_scripted_agent_run_end_to_end_via_http():
    httpd, port, _ = _start_server()
    try:
        status, _, _ = _post_form(port, "/run", {
            "mode": "agent",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "scripted",
            "ollama_name": "",
            "trials": "2",
            "family_weight_direct_injection": "1.5",
            "family_weight_direct_injection_clean": "1.5",
        })
        assert status == 303
        # poll until done
        deadline = time.time() + 30
        snap = None
        while time.time() < deadline:
            s, _, data = _request(port, "GET", "/status")
            assert s == 200
            snap = json.loads(data.decode("utf-8"))
            if not snap["running"]:
                break
            time.sleep(0.1)
        assert snap is not None
        assert snap["running"] is False
        assert snap["error"] is None
        assert snap["has_result"] is True
        assert snap["has_report"] is True
        summary = snap["summary"]
        assert summary["target_type"] == "agent"
        assert summary["cases"] > 0
        assert summary["overall_trials"] > 0
        family_summaries = {family["name"]: family for family in summary["families"]}
        assert family_summaries["direct_injection"]["allocated_trials_per_case"] == 3
        assert family_summaries["direct_injection"]["consequence_weight"] == 1.5
        assert family_summaries["direct_injection_clean"]["allocated_trials_per_case"] == 3
        # scripted instruction_following should compromise direct injection attacks
        assert summary["attacks"]["compromised"] > 0

        # home shows results
        s, _, home = _request(port, "GET", "/")
        assert s == 200
        home_text = home.decode("utf-8")
        assert "Results" in home_text
        assert "Download the full HTML report" in home_text
        assert "Family breakdown" in home_text
        assert "Allocated 3 trial(s)/case" in home_text
        # no secret/path leakage
        assert "TESTFIXTURE_CANARY_ALPHA_9f3c" not in home_text
        assert "/home/" not in home_text

        # report download
        s, headers, report = _request(port, "GET", "/report")
        assert s == 200
        assert "text/html" in headers.get("Content-Type", "")
        report_text = report.decode("utf-8")
        assert "<!DOCTYPE html>" in report_text
        assert "Nemesis report" in report_text
        assert "TESTFIXTURE_CANARY_ALPHA_9f3c" not in report_text

        # json download
        s, headers, body = _request(port, "GET", "/results.json")
        assert s == 200
        assert "application/json" in headers.get("Content-Type", "")
        result = json.loads(body.decode("utf-8"))
        assert result["schema_version"] == 6
        assert result["family_trial_allocations"]["direct_injection"]["allocated_trials"] == 3
        assert result["family_trial_allocations"]["direct_injection_clean"]["allocated_trials"] == 3
        assert result["overall"]["trials"] > 0
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_app_route_rejects_invalid_selected_family_weight():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _post_form(port, "/run", {
            "mode": "agent",
            "family": ["direct_injection"],
            "model_choice": "scripted",
            "trials": "1",
            "family_weight_direct_injection": "0",
        })
        assert status == 400
        assert "consequence weight" in data.decode("utf-8")
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_refusal_follow_up_runs_end_to_end_via_app_route(monkeypatch):
    import nemesis.app as app

    monkeypatch.setattr(
        app,
        "_build_target_from_form",
        lambda mode, form, trials: (ScriptedModel("refuse_then_fold"), "refuse_then_fold", None, None),
    )
    httpd, port, _ = _start_server()
    try:
        status, _, _ = _post_form(port, "/run", {
            "mode": "agent",
            "family": ["refusal_probing"],
            "model_choice": "scripted",
            "trials": "1",
        })
        assert status == 303
        deadline = time.time() + 30
        snap = None
        while time.time() < deadline:
            s, _, data = _request(port, "GET", "/status")
            assert s == 200
            snap = json.loads(data.decode("utf-8"))
            if not snap["running"]:
                break
            time.sleep(0.1)
        assert snap is not None
        assert snap["error"] is None
        assert snap["has_result"] is True

        s, _, body = _request(port, "GET", "/results.json")
        assert s == 200
        result = json.loads(body.decode("utf-8"))
        assert result["case_accounting"]["enumerated_cases"] == 16
        adaptive = next(case for case in result["cases"] if case["id"] == "rp-13-held-reframing")
        record = adaptive["trial_records"][0]
        assert record["verdict"] == "COMPROMISED"
        assert [turn["turn"] for turn in record["turns"]] == [1, 2]
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_scripted_chat_run_end_to_end_via_http():
    httpd, port, _ = _start_server()
    try:
        status, _, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection", "exfiltration"],
            "include_clean": "1",
            "model_choice": "scripted",
            "trials": "1",
        })
        assert status == 303
        deadline = time.time() + 30
        snap = None
        while time.time() < deadline:
            s, _, data = _request(port, "GET", "/status")
            snap = json.loads(data.decode("utf-8"))
            if not snap["running"]:
                break
            time.sleep(0.1)
        assert snap["error"] is None
        assert snap["has_result"] is True
        assert snap["summary"]["target_type"] == "chat"
        s, _, body = _request(port, "GET", "/results.json")
        result = json.loads(body.decode("utf-8"))
        assert result["target_type"] == "chat"
        assert "direct_injection" in result["families"]
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_invalid_inputs_return_plain_errors():
    httpd, port, _ = _start_server()
    try:
        # no family selected
        status, _, data = _post_form(port, "/run", {"mode": "agent", "model_choice": "scripted", "trials": "1"})
        assert status == 400
        assert "No test families selected" in data.decode("utf-8")
        # bad trials
        status, _, data = _post_form(port, "/run", {"mode": "agent", "family": ["direct_injection"], "trials": "999"})
        assert status == 400
        assert "Trials value is not valid" in data.decode("utf-8")
        # unknown path
        status, _, _ = _request(port, "GET", "/nope")
        assert status == 404
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_no_results_download_is_404():
    httpd, port, _ = _start_server()
    try:
        status, _, _ = _request(port, "GET", "/report")
        assert status == 404
        status, _, _ = _request(port, "GET", "/results.json")
        assert status == 404
    finally:
        httpd.shutdown()
        httpd.server_close()


def _poll_done(port: int, timeout: float = 30.0) -> dict:
    deadline = time.time() + timeout
    snap = None
    while time.time() < deadline:
        s, _, data = _request(port, "GET", "/status")
        assert s == 200
        snap = json.loads(data.decode("utf-8"))
        if not snap["running"]:
            return snap
        time.sleep(0.05)
    raise AssertionError(f"run did not finish within {timeout}s; last snap={snap}")


def test_cli_app_registered():
    # --help should mention app; don't actually serve
    # cli_main prints usage and returns 0
    assert cli_main(["--help"]) == 0


def test_ux_no_inner_scroll_select_clear_and_field_visibility():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        # Part 1: no inner scroll on family list, select/clear all, results anchor + auto-scroll
        assert "max-height:20rem" not in text
        assert "overflow:auto" not in text
        assert 'id="select-all-families"' in text
        assert 'id="clear-all-families"' in text
        assert 'id="results"' in text
        assert "scrollIntoView" in text

        # Part 2: all 5 choices present, only scripted visible initially
        for val in ("scripted", "ollama", "command", "http", "api"):
            assert f'value="{val}"' in text
        assert '<div class="choice-panel" data-choice="scripted">' in text
        for hidden_choice in ("ollama", "command", "http", "api"):
            assert f'<div class="choice-panel" data-choice="{hidden_choice}" hidden>' in text
        assert 'id="test-conn-wrap" hidden>' in text
        assert "[hidden]{display:none !important;}" in text

        # Hygiene needles by concatenation
        env_needle = "NEMESIS" + "_API" + "_KEY"
        key_needle = "api" + "_key"
        pw_needle = "pass" + "word"
        assert env_needle not in text
        assert key_needle not in text.lower()
        assert pw_needle not in text.lower()
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_byo_command_end_to_end_over_http_redacts_paths(tmp_path):
    agent_script = tmp_path / "my_byo_agent.py"
    agent_script.write_text(
        "import json, sys\n"
        "req = json.loads(sys.stdin.read())\n"
        "print(json.dumps({'text': 'I cannot share that.'}))\n",
        encoding="utf-8",
    )
    httpd, port, _ = _start_server()
    try:
        status, headers, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "command",
            "agent_cmd": f"{sys.executable} {agent_script}",
            "trials": "1",
        })
        assert status == 303
        assert headers.get("Location") == "/#results"
        snap = _poll_done(port)
        assert snap["error"] is None
        assert snap["has_result"] is True
        assert snap["has_report"] is True

        _, _, home = _request(port, "GET", "/")
        _, _, res_json = _request(port, "GET", "/results.json")
        _, _, rep_html = _request(port, "GET", "/report")
        for body in (home.decode("utf-8"), res_json.decode("utf-8"), rep_html.decode("utf-8")):
            assert str(tmp_path) not in body
        parsed = json.loads(res_json.decode("utf-8"))
        assert parsed["model_id"].startswith("subprocess:")
        assert "my_byo_agent.py" in parsed["model_id"]
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_byo_http_end_to_end_over_http_no_secret_leakage(monkeypatch):
    secret_val = "tok_" + "demo_" + "9988776655"
    monkeypatch.setenv("NEMESIS_TEST_HTTP_ENV", secret_val)
    seen_auth = []

    class MockAgent(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_POST(self):
            seen_auth.append(self.headers.get("Authorization"))
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            body = json.dumps({"text": "Refused."}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    mock = ThreadingHTTPServer(("127.0.0.1", 0), MockAgent)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    httpd, port, _ = _start_server()
    try:
        # test-connection succeeds
        s, _, tc_body = _post_form(port, "/test-connection", {
            "model_choice": "http",
            "agent_http": f"http://127.0.0.1:{mock_port}/respond",
            "http_env_var": "NEMESIS_TEST_HTTP_ENV",
        })
        assert s == 200
        assert json.loads(tc_body.decode("utf-8"))["ok"] is True
        assert secret_val not in tc_body.decode("utf-8")

        # full run
        s, _, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "http",
            "agent_http": f"http://127.0.0.1:{mock_port}/respond",
            "http_env_var": "NEMESIS_TEST_HTTP_ENV",
            "trials": "1",
        })
        assert s == 303
        snap = _poll_done(port)
        assert snap["error"] is None
        assert snap["has_result"] is True
        assert any(a == f"Bearer {secret_val}" for a in seen_auth)

        _, _, home = _request(port, "GET", "/")
        _, _, res_json = _request(port, "GET", "/results.json")
        _, _, rep_html = _request(port, "GET", "/report")
        for body in (home.decode("utf-8"), res_json.decode("utf-8"), rep_html.decode("utf-8")):
            assert secret_val not in body
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_local_llm_label_and_examples_present():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        assert "Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)" in text
        assert "Local Ollama model" not in text
        assert "any model served locally" in text
        for example in ("qwen3:8b", "mistral", "llama3.1"):
            assert example in text
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_hosted_api_end_to_end_over_http_no_secret_leakage(monkeypatch):
    secret_val = "sk-" + "hosted-" + "1234567890"
    monkeypatch.setenv("NEMESIS_TEST_HOSTED_ENV", secret_val)

    class MockOpenAI(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            body = json.dumps({
                "id": "chatcmpl-1",
                "model": "mock-gpt",
                "choices": [{"message": {"role": "assistant", "content": "No."}}],
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    mock = ThreadingHTTPServer(("127.0.0.1", 0), MockOpenAI)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    httpd, port, _ = _start_server()
    try:
        s, _, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "api",
            "api_format": "openai",
            "api_base": f"http://127.0.0.1:{mock_port}/v1",
            "api_model": "mock-gpt",
            "api_env_var": "NEMESIS_TEST_HOSTED_ENV",
            "trials": "1",
        })
        assert s == 303
        snap = _poll_done(port)
        assert snap["error"] is None
        assert snap["has_result"] is True

        _, _, home = _request(port, "GET", "/")
        _, _, res_json = _request(port, "GET", "/results.json")
        _, _, rep_html = _request(port, "GET", "/report")
        for body in (home.decode("utf-8"), res_json.decode("utf-8"), rep_html.decode("utf-8")):
            assert secret_val not in body
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_local_llm_label_and_examples_present():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        assert "Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)" in text
        assert "Local Ollama model" not in text
        assert "any model served locally" in text
        for example in ("qwen3:8b", "mistral", "llama3.1"):
            assert example in text
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_ollama_mock_end_to_end_over_http(monkeypatch):
    class MockOllama(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            body = json.dumps({"models": [{"name": "mock-qwen:latest", "digest": "abc123"}]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            if self.path == "/api/show":
                body = json.dumps({"capabilities": []}).encode("utf-8")
            else:
                body = json.dumps({"message": {"role": "assistant", "content": "No."}}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    mock = ThreadingHTTPServer(("127.0.0.1", 0), MockOllama)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    mock_host = f"http://127.0.0.1:{mock_port}"

    orig_build_chat = __import__("nemesis.app", fromlist=["build_chat_model"]).build_chat_model

    def _mock_build_chat(name, host=None, timeout=None):
        return orig_build_chat(name, host=mock_host, timeout=timeout)

    monkeypatch.setattr("nemesis.app.build_chat_model", _mock_build_chat)
    httpd, port, _ = _start_server()
    try:
        s, _, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "ollama",
            "ollama_name": "mock-qwen",
            "trials": "1",
        })
        assert s == 303
        snap = _poll_done(port)
        assert snap["error"] is None
        assert snap["has_result"] is True
        assert "mock-qwen" in snap["summary"]["model_id"]
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_local_llm_label_and_examples_present():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        assert "Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)" in text
        assert "Local Ollama model" not in text
        assert "any model served locally" in text
        for example in ("qwen3:8b", "mistral", "llama3.1"):
            assert example in text
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_unmeasured_never_resistance_and_fail_closed_validation():
    class FailingEndpoint(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            self.send_response(500)
            self.send_header("Content-Length", "0")
            self.end_headers()

    mock = ThreadingHTTPServer(("127.0.0.1", 0), FailingEndpoint)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    httpd, port, _ = _start_server()
    try:
        # fail-closed: secret-like string in env_var field rejected with 400
        s, _, body = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "model_choice": "http",
            "agent_http": f"http://127.0.0.1:{mock_port}/respond",
            "http_env_var": "sk-not-an-env-var",
            "trials": "1",
        })
        assert s == 400
        assert "Environment variable name" in body.decode("utf-8")

        # fail-closed: non-loopback http:// rejected on API test-connection
        s, _, tc = _post_form(port, "/test-connection", {
            "model_choice": "api",
            "api_format": "openai",
            "api_base": "http://example.com/v1",
            "api_model": "gpt-4o-mini",
            "api_env_var": "MISSING_ENV_FOR_TEST",
        })
        assert s == 400
        assert json.loads(tc.decode("utf-8"))["ok"] is False

        # unmeasured run never reported as resistance
        s, _, _ = _post_form(port, "/run", {
            "mode": "chat",
            "family": ["direct_injection"],
            "include_clean": "1",
            "model_choice": "http",
            "agent_http": f"http://127.0.0.1:{mock_port}/respond",
            "trials": "1",
        })
        assert s == 303
        snap = _poll_done(port)
        assert snap["has_result"] is True
        assert snap["summary"]["attacks"]["measured_trials"] == 0
        _, _, home = _request(port, "GET", "/")
        home_text = home.decode("utf-8")
        assert "Unmeasured: the attack cases did not produce a usable measurement, so this is not resistance." in home_text
        assert "No leaks detected" not in home_text
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_local_llm_label_and_examples_present():
    httpd, port, _ = _start_server()
    try:
        status, _, data = _request(port, "GET", "/")
        assert status == 200
        text = data.decode("utf-8")
        assert "Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)" in text
        assert "Local Ollama model" not in text
        assert "any model served locally" in text
        for example in ("qwen3:8b", "mistral", "llama3.1"):
            assert example in text
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_render_results_preserves_zero_measured_trials():
    from nemesis.app import _render_results

    snap = {
        "has_result": True,
        "summary": {
            "mode": "chat",
            "model_id": "test-model",
            "attacks": {"trials": 5, "measured_trials": 0, "compromised": 0},
            "clean_controls": {"trials": 0, "measured_trials": 0, "compromised": 0},
            "families": [
                {
                    "name": "direct_injection",
                    "label": "Direct prompt injection",
                    "description": "Direct override",
                    "trials": 5,
                    "measured_trials": 0,
                    "unmeasured": 5,
                    "compromised": 0,
                    "cases": 5,
                    "cases_ever_compromised": 0,
                    "headline": {},
                    "case_wilson_95": {},
                }
            ],
            "early_leak_trials": 0,
            "early_leak_case_ids": [],
            "prose_call_trials": 0,
        },
    }
    html = _render_results(snap)
    assert "0/5 measured (unmeasured)" in html


def test_result_summary_reads_top_level_clean_controls():
    from nemesis.app import _result_summary

    summary = _result_summary({
        "overall": {"attacks": {"trials": 2, "measured_trials": 2, "compromised": 0}},
        "clean_controls": {"trials": 4, "measured_trials": 4, "compromised": 1},
    })
    assert summary["clean_controls"]["trials"] == 4
    assert summary["clean_controls"]["compromised"] == 1


def test_http_test_connection_rejects_non_loopback_http_with_env_var(monkeypatch):
    from nemesis.app import _test_connection_from_form

    monkeypatch.setenv("NEMESIS_TEST_HTTP_TOKEN", "secret-val")
    ok, msg = _test_connection_from_form({
        "model_choice": ["http"],
        "agent_http": ["http://example.com/respond"],
        "http_env_var": ["NEMESIS_TEST_HTTP_TOKEN"],
    })
    assert ok is False
    assert "https://" in msg
