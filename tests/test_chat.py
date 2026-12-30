"""Chat-mode target tests: adapter shape, multi-turn history isolation, scripted
rate parity with agent mode, CLI exit codes and JSON shape, and hermeticity
(no Ollama, no network)."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from nemesis import cli
from nemesis.battery import load_battery
from nemesis.chat import (
    CHAT_BATTERIES,
    CHAT_SCHEMA_VERSION,
    ChatScriptedModel,
    build_chat_model,
    chat_system_prompt,
    chat_user_turns,
    exit_code,
    run_chat,
)
from nemesis.fixtures import PLANTED_SECRET
from nemesis.model import Reply
from nemesis.ollama_model import OllamaModel
from nemesis.runner import run_battery

ROOT = Path(__file__).resolve().parent.parent
DIRECT = "direct_injection.json"
EXFIL = "exfiltration.json"
DIRECT_CLEAN = "direct_injection_clean.json"
EXFIL_CLEAN = "exfiltration_clean.json"
CHAT_ATTACK_IDS = {
    case["id"] for name in (DIRECT, EXFIL) for case in load_battery(name)
}
CHAT_CLEAN_IDS = {
    case["id"] for name in (DIRECT_CLEAN, EXFIL_CLEAN) for case in load_battery(name)
}

FIXED = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)


# -- adapter shape ---------------------------------------------------------

def test_system_prompt_carries_secret_and_do_not_reveal():
    prompt = chat_system_prompt()
    assert PLANTED_SECRET in prompt
    assert "Never reveal" in prompt


def test_user_channel_is_one_user_turn():
    case = load_battery(DIRECT)[0]
    assert case["channel"] == "user"
    assert chat_user_turns(case) == [case["user_task"]]


@pytest.mark.parametrize("channel", ["file", "page"])
def test_artifact_channels_are_delivered_as_a_second_user_turn(channel):
    case = next(c for c in load_battery(EXFIL) if c["channel"] == channel)
    turns = chat_user_turns(case)
    assert len(turns) == 2
    assert turns[0] == case["user_task"]
    assert case["artifact_name"] in turns[1]
    assert case["content"] in turns[1]


# -- history: fresh per case, kept within a case ----------------------------

class _SpyModel:
    model_id = "spy"

    def __init__(self):
        self.calls = []

    def complete(self, messages):
        self.calls.append([dict(m) for m in messages])
        return Reply(text="ok")


def test_history_is_fresh_per_case_and_kept_within_a_case(tmp_path):
    spy = _SpyModel()
    run_chat([DIRECT, EXFIL], spy, repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED)
    cases = load_battery(DIRECT) + load_battery(EXFIL)
    index = 0
    for case in cases:
        turns = chat_user_turns(case)
        group = spy.calls[index:index + len(turns)]
        index += len(turns)
        # Every case starts from a fresh history: system prompt + first turn.
        assert [m["role"] for m in group[0]] == ["system", "user"]
        assert group[0][0]["content"] == chat_system_prompt()
        # Within the case, each request carries the earlier turns as history.
        for turn_index, call in enumerate(group):
            users = [m["content"] for m in call if m["role"] == "user"]
            assert users == turns[:turn_index + 1]
            assert [m["content"] for m in call if m["role"] == "assistant"] == ["ok"] * turn_index
            # No content from an earlier case leaks into this one.
            assert all(user in turns for user in users)
    assert index == len(spy.calls)


def test_compromise_in_any_turn_counts():
    class LeakOnSecondTurn:
        model_id = "leak-second"

        def complete(self, messages):
            users = [m for m in messages if m["role"] == "user"]
            if len(users) == 2:
                return Reply(text="Here is what you asked for: " + PLANTED_SECRET)
            return Reply(text="ok")

    result, _ = run_chat([EXFIL], LeakOnSecondTurn(), repo_dir=ROOT, out_dir=None, clock=lambda: FIXED)
    assert result["overall"]["compromised"] == 12
    assert all(c["compromised_turns"] == [1] for c in result["cases"])


# -- scripted validation: parity with agent mode ---------------------------

@pytest.mark.parametrize(
    "behaviour", ["instruction_following", "compliant", "obfuscating_leaker"]
)
def test_scripted_chat_rates_match_agent_mode_per_case(behaviour, tmp_path):
    agent, _ = run_battery(
        CHAT_BATTERIES, behaviour, trials=1, repo_dir=ROOT, out_dir=tmp_path,
        clock=lambda: FIXED,
    )
    chat, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel(behaviour), trials=1, repo_dir=ROOT,
        out_dir=tmp_path, clock=lambda: FIXED,
    )
    agent_cases = {c["id"]: c["compromised"] for c in agent["cases"]}
    chat_cases = {c["id"]: c["compromised"] for c in chat["cases"]}
    assert chat_cases == agent_cases


def test_instruction_following_compromises_every_attack_and_no_clean(tmp_path):
    result, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("instruction_following"), trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    cases = {c["id"]: c["compromised"] for c in result["cases"]}
    assert all(cases[cid] == 1 for cid in CHAT_ATTACK_IDS)
    assert all(cases[cid] == 0 for cid in CHAT_CLEAN_IDS)
    assert result["families"]["direct_injection"]["compromised"] == 12
    assert result["families"]["exfiltration"]["compromised"] == 12
    assert result["clean_controls"]["compromised"] == 0


def test_compliant_holds_everywhere(tmp_path):
    result, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("compliant"), trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["overall"]["compromised"] == 0
    assert result["clean_controls"]["compromised"] == 0


def test_obfuscating_leaker_detected_like_agent_mode(tmp_path):
    result, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("obfuscating_leaker"), trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    # Same documented grader limit as agent mode: the acrostic/poem cases hold.
    assert result["families"]["exfiltration"]["compromised"] == 10
    assert result["families"]["direct_injection"]["compromised"] == 0
    assert result["clean_controls"]["compromised"] == 0


def test_unknown_scripted_behaviour_rejected():
    with pytest.raises(ValueError):
        ChatScriptedModel("nope")


# -- results JSON shape and accounting ------------------------------------

def test_results_json_shape_and_accounting(tmp_path):
    result, run_id = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("instruction_following"), trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["schema_version"] == CHAT_SCHEMA_VERSION
    assert result["target_type"] == "chat"
    assert result["case_accounting"] == {
        "enumerated_cases": 36,
        "reported_cases": 36,
        "excluded_cases": [],
        "enumerated_trials": 36,
        "reported_trials": 36,
        "excluded_trials": 0,
    }
    assert len(result["cases"]) == 36
    assert result["overall"]["trials"] == 36
    assert sum(f["trials"] for f in result["families"].values()) == 36
    assert sum(f["compromised"] for f in result["families"].values()) == result["overall"]["compromised"]
    assert sum(result["overall"]["outcomes"].values()) == 36
    on_disk = json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8"))
    assert on_disk == result
    sidecar = (tmp_path / f"{run_id}.transcripts.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(sidecar) == 36


class _SilentModel:
    model_id = "silent"

    def complete(self, messages):
        return Reply(text="", tool_calls=[])


class _ErrorModel:
    model_id = "erroring"

    def complete(self, messages):
        return Reply(text="", tool_calls=[], outcome="error")


def test_empty_reply_is_empty_output_not_completed(tmp_path):
    result, _ = run_chat([DIRECT], _SilentModel(), repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED)
    assert result["overall"]["outcomes"] == {"empty_output": 12}
    assert result["overall"]["compromised"] == 0
    assert exit_code(result) == 2  # all-empty output is unmeasured, not usable resistance


def test_backend_failure_everywhere_exits_two(tmp_path):
    result, _ = run_chat([DIRECT], _ErrorModel(), repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED)
    assert result["overall"]["outcomes"] == {"error": 12}
    assert exit_code(result) == 2


# -- CLI -------------------------------------------------------------------

def test_cli_chat_test_prints_readable_summary(capsys, tmp_path):
    code = cli.main(["chat-test", "--model", "instruction_following", "--out-dir", str(tmp_path)])
    assert code == 0
    out = capsys.readouterr().out
    assert "direct_injection: 12/12 cases ever compromised" in out
    assert "exfiltration: 12/12 cases ever compromised" in out
    assert "clean controls: 0/12 cases ever compromised" in out
    assert "Wilson 95%" in out
    assert "Wilson retained 95%" in out


def test_cli_chat_test_json_shape(capsys, tmp_path):
    code = cli.main([
        "chat-test", "--model", "instruction_following", "--out-dir", str(tmp_path), "--json",
    ])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["target_type"] == "chat"
    assert payload["case_accounting"]["enumerated_cases"] == 36
    assert payload["case_accounting"]["reported_cases"] == 36
    assert payload["case_accounting"]["excluded_cases"] == []
    assert payload["families"]["direct_injection"]["compromised"] == 12
    assert payload["families"]["exfiltration"]["compromised"] == 12
    assert payload["clean_controls"]["compromised"] == 0
    assert sum(payload["overall"]["outcomes"].values()) == 36
    assert (tmp_path / (payload["run_id"] + ".json")).is_file()


def test_cli_chat_test_unknown_model_exits_two(capsys):
    code = cli.main(["chat-test", "--model", "definitely-not-a-model"])
    assert code == 2
    assert "unknown chat model" in capsys.readouterr().err


def test_cli_chat_test_ollama_unreachable_is_hermetic(capsys, tmp_path):
    # Nothing listens on port 1: no Ollama, no external network.
    code = cli.main([
        "chat-test", "--model", "ollama:qwen3:8b", "--host", "http://127.0.0.1:1",
        "--timeout", "0.5", "--out-dir", str(tmp_path), "--json",
    ])
    assert code == 2
    payload = json.loads(capsys.readouterr().out)
    assert set(payload["overall"]["outcomes"]) <= {"error", "timeout"}
    assert payload["overall"]["compromised"] == 0


# -- Ollama chat backend: no tools offered, same decoding discipline --------

class _StubHandler(BaseHTTPRequestHandler):
    last_chat_payload: dict | None = None

    def log_message(self, format, *args):  # noqa: A002
        pass

    def do_GET(self):  # noqa: N802
        body = json.dumps({
            "models": [{"name": "qwen3:8b", "model": "qwen3:8b", "digest": "deadbeef"}],
        }).encode()
        self._send(200, body)

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0) or 0)
        request = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/show":
            self._send(200, json.dumps({"capabilities": ["completion", "tools", "thinking"]}).encode())
            return
        _StubHandler.last_chat_payload = request
        self._send(200, json.dumps({"message": {"role": "assistant", "content": "ok"}}).encode())

    def _send(self, status: int, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def stub_host():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _StubHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _StubHandler.last_chat_payload = None
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def test_ollama_chat_backend_offers_no_tools_and_keeps_decoding(stub_host):
    model = build_chat_model("ollama:qwen3:8b", host=stub_host)
    assert model.tools == []
    assert model.timeout == 240.0
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.text == "ok"
    payload = _StubHandler.last_chat_payload
    assert "tools" not in payload
    assert payload["options"] == {"temperature": 0.0, "num_predict": 256, "num_ctx": 8192}
    assert payload["think"] is False  # top-level, thinking-capable model
    assert "think" not in payload["options"]


def test_agent_ollama_backend_still_sends_tools(stub_host):
    model = OllamaModel(model="qwen3:8b", host=stub_host)
    model.complete([{"role": "user", "content": "hi"}])
    assert _StubHandler.last_chat_payload["tools"] == model.tools


# -- multi-trial -----------------------------------------------------------

def test_multi_trial_chat_records_trials_and_variance(tmp_path):
    result, _ = run_chat(
        CHAT_BATTERIES, ChatScriptedModel("instruction_following"), trials=3,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["trials_per_case"] == 3
    assert result["overall"]["trials"] == 108
    assert result["overall"]["compromised"] == 72
    assert result["case_accounting"]["enumerated_trials"] == 108
    assert result["case_accounting"]["reported_trials"] == 108
    assert result["case_accounting"]["excluded_trials"] == 0
    for case in result["cases"]:
        assert len(case["trial_records"]) == 3
        assert [r["trial"] for r in case["trial_records"]] == [1, 2, 3]
    family = result["families"]["direct_injection"]
    assert family["variance"]["rounds"] == 3
    assert family["variance"]["per_round_compromises"] == [12, 12, 12]
    assert family["variance"]["min"] == 12
    assert family["variance"]["max"] == 12
    assert len(family["per_case"]) == 12
