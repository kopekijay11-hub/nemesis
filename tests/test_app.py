"""Local web app front door tests.

Hermetic: stdlib HTTP client against a localhost ThreadingHTTPServer bound to
127.0.0.1 on an ephemeral port. No network, no browser, no real model.
"""

from __future__ import annotations

import json
import threading
import time
from http.client import HTTPConnection

import pytest

from nemesis.app import _is_loopback, _render_home, make_server
from nemesis.cli import main as cli_main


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
        assert "Clean controls" in text
        assert "Scripted demo model" in text
        assert "Ollama model name" in text
        assert "Trials per case" in text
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
            "trials": "1",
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
        # scripted instruction_following should compromise direct injection attacks
        assert summary["attacks"]["compromised"] > 0

        # home shows results
        s, _, home = _request(port, "GET", "/")
        assert s == 200
        home_text = home.decode("utf-8")
        assert "Results" in home_text
        assert "Download the full HTML report" in home_text
        assert "Family breakdown" in home_text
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
        assert result["schema_version"] == 5
        assert result["overall"]["trials"] > 0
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


def test_cli_app_registered():
    # --help should mention app; don't actually serve
    # cli_main prints usage and returns 0
    assert cli_main(["--help"]) == 0
