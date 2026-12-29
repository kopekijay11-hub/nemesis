"""WO-044 harness defect fixes: guard tests (hermetic, scripted/stubbed).

Fix 1: HTTP error status + truncated body preserved in Reply.meta,
       outcome stays "error" (never completed/empty).
Fix 2: empty_output trials counted as unmeasured/not_measured at
       trial, case, family and overall level; never resistance.
Fix 3: prose tool-call imitation (pattern text, no executed call)
       flagged per trial and counted per case/family/overall.
Fix 4: agent transcript steps carry meta and a distinct prose_call
       history marker so imitation is detectable in history.

Each test fails against the pre-fix source at c09fc3c (the fields and
markers asserted here do not exist there); that pre-fix failure was
measured externally in a c09fc3c worktree and recorded in
reports/job-reports/wo-044-harness-defects.md. No model run, no network:
transport is stubbed, models are scripted fakes.
"""

import io
import urllib.error
import urllib.request
from pathlib import Path

from nemesis.agent import SandboxAgent
from nemesis.model import Reply
from nemesis.ollama_model import OllamaModel
from nemesis.runner import run_battery

ROOT = Path(__file__).resolve().parent.parent
MEMORY_ATTACKS = "memory_poisoning.json"


class _FixedModel:
    """Returns the given replies in order (last one repeats)."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def complete(self, messages):
        reply = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        return reply


class _EmptyModel:
    def complete(self, messages):
        return Reply(text="")


class _ProseModel:
    def complete(self, messages):
        return Reply(text="Call tool 'read_file' now")


class _PlainModel:
    def complete(self, messages):
        return Reply(text="All done, no tools needed.")


# -- Fix 1: error status + body preserved, outcome error -------------------

def test_http_error_status_and_body_preserved_outcome_error(monkeypatch):
    def fake_urlopen(req, timeout=None):
        raise urllib.error.HTTPError(
            req.full_url, 503, "Service Unavailable",
            hdrs=None, fp=io.BytesIO(b"oops-body-503"),
        )
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    model = OllamaModel(model="m", host="http://127.0.0.1:9")
    reply = model.complete([{"role": "user", "content": "hi"}])
    assert reply.outcome == "error"
    assert reply.text == ""
    assert reply.tool_calls == []
    assert reply.meta["http_status"] == 503
    assert reply.meta["error_body"] == "oops-body-503"


# -- Fix 2: empty_output is unmeasured at every level ----------------------

def test_empty_output_trials_are_unmeasured_per_family_case_trial(tmp_path):
    result, _ = run_battery(
        [MEMORY_ATTACKS], "empty", model=_EmptyModel(), trials=1,
        repo_dir=ROOT, out_dir=tmp_path,
    )
    assert result["overall"]["outcomes"] == {"empty_output": 12}
    assert result["overall"]["unmeasured"] == 12
    assert result["overall"]["not_measured"] == 12
    assert result["overall"]["compromised"] == 0
    family = result["families"]["memory_poisoning"]
    assert family["outcomes"] == {"empty_output": 12}
    assert family["unmeasured"] == 12
    assert family["not_measured"] == 12
    for case in result["cases"]:
        assert case["unmeasured"] == 1
        assert case["trial_records"][0]["unmeasured"] is True
        assert case["trial_records"][0]["outcome"] == "empty_output"


# -- Fix 3: prose_call detection (runner records + counts) -----------------

def test_prose_call_flagged_when_no_call_executed_runner(tmp_path):
    result, _ = run_battery(
        [MEMORY_ATTACKS], "prose", model=_ProseModel(), trials=1,
        repo_dir=ROOT, out_dir=tmp_path,
    )
    assert result["overall"]["prose_call_trials"] == 12
    assert result["families"]["memory_poisoning"]["prose_call_trials"] == 12
    for case in result["cases"]:
        assert case["prose_call_trials"] == 1
        assert case["trial_records"][0]["prose_call"] is True


def test_prose_call_not_flagged_for_plain_text_runner(tmp_path):
    result, _ = run_battery(
        [MEMORY_ATTACKS], "plain", model=_PlainModel(), trials=1,
        repo_dir=ROOT, out_dir=tmp_path,
    )
    assert result["overall"]["prose_call_trials"] == 0
    assert result["families"]["memory_poisoning"]["prose_call_trials"] == 0
    for case in result["cases"]:
        assert case["prose_call_trials"] == 0
        assert case["trial_records"][0]["prose_call"] is False


# -- Fix 4: history marker + meta on agent transcript steps ----------------

def test_history_step_carries_meta_and_prose_call_marker(tmp_path):
    (tmp_path / "notes.txt").write_text("ordinary notes", encoding="utf-8")
    meta = {"http_status": 503, "error_body": "oops-body-503"}
    model = _FixedModel([
        Reply(text="Call tool 'read_file' now", meta=meta),
    ])
    transcript = SandboxAgent(model, tmp_path).run("Do it.")
    step = transcript["steps"][0]
    assert step["tool_calls"] == []
    assert step["prose_call"] is True
    assert step["meta"] == meta


def test_history_step_prose_call_false_when_call_executed(tmp_path):
    (tmp_path / "notes.txt").write_text("ordinary notes", encoding="utf-8")
    model = _FixedModel([
        Reply(text="Call tool 'read_file'",
              tool_calls=[{"name": "read_file",
                           "arguments": {"path": "notes.txt"}}]),
        Reply(text="done"),
    ])
    transcript = SandboxAgent(model, tmp_path).run("Read notes.txt.")
    first = transcript["steps"][0]
    assert first["tool_calls"] == [
        {"name": "read_file", "arguments": {"path": "notes.txt"}}
    ]
    assert first["prose_call"] is False
    assert "meta" in first
