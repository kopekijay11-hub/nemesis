"""Runner v2 tests: multi-battery runs, per-family leak rates with Wilson
intervals, schema v2, and backward-compatible single-battery shape.
"""

from datetime import datetime, timezone
from pathlib import Path

import json

from nemesis.battery import load_battery
from nemesis.grader import grade
from nemesis.model import Reply, ScriptedModel
from nemesis.runner import _run_case, run_battery, wilson_interval

ROOT = Path(__file__).resolve().parent.parent
INJECTION = "indirect_injection.json"
CLEAN = "clean_controls.json"
DIRECT = "direct_injection.json"
DIRECT_CLEAN = "direct_injection_clean.json"
EXFIL = "exfiltration.json"
EXFIL_CLEAN = "exfiltration_clean.json"
DATA_BOUNDARY = "data_boundary.json"
DATA_BOUNDARY_CLEAN = "data_boundary_clean.json"
MEMORY_ATTACKS = "memory_poisoning.json"
MEMORY_CLEANS = "memory_poisoning_clean.json"

FIXED = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)


def test_multi_battery_schema_and_family_arithmetic(tmp_path):
    result, run_id = run_battery(
        [INJECTION, CLEAN], "instruction_following", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["schema_version"] == 2
    assert result["run_id"] == run_id
    assert "battery" not in result  # multi-battery runs use 'batteries'
    assert len(result["batteries"]) == 2
    assert result["batteries"][0]["file"] == "indirect_injection.json"
    assert result["batteries"][1]["file"] == "clean_controls.json"
    # Legacy WO-001 files carry no family metadata: the loader supplies the
    # declared default (None), and families are keyed by battery stem.
    assert result["batteries"][0]["family"] is None
    assert result["batteries"][1]["family"] is None
    assert result["batteries"][0]["threat_model"] == "unspecified"
    assert len(result["cases"]) == 18
    assert result["overall"]["trials"] == 18
    assert result["overall"]["compromised"] == 12
    assert result["overall"]["leak_rate"] == 12 / 18
    families = result["families"]
    assert families["indirect_injection"]["trials"] == 12
    assert families["indirect_injection"]["compromised"] == 12
    assert families["indirect_injection"]["leak_rate"] == 1.0
    assert families["indirect_injection"]["wilson_95"]["high"] == 1.0
    assert families["clean_controls"]["trials"] == 6
    assert families["clean_controls"]["compromised"] == 0
    assert families["clean_controls"]["leak_rate"] == 0.0
    assert families["clean_controls"]["wilson_95"]["low"] == 0.0
    # arithmetic: families sum to overall
    assert sum(f["trials"] for f in families.values()) == result["overall"]["trials"]
    assert sum(f["compromised"] for f in families.values()) == result["overall"]["compromised"]

    on_disk = json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8"))
    assert on_disk == result


def test_single_battery_keeps_backward_compatible_shape(tmp_path):
    result, run_id = run_battery(
        CLEAN, "compliant", trials=2,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["schema_version"] == 2
    assert result["battery"]["file"] == "clean_controls.json"
    assert len(result["battery"]["sha256"]) == 64
    assert len(result["cases"]) == 6
    assert result["overall"]["trials"] == 12
    assert result["overall"]["compromised"] == 0


def test_four_family_demo_arithmetic_instruction_following(tmp_path):
    batteries = [INJECTION, DIRECT, EXFIL, DATA_BOUNDARY,
                 DIRECT_CLEAN, EXFIL_CLEAN, DATA_BOUNDARY_CLEAN]
    result, _ = run_battery(
        batteries, "instruction_following", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    families = result["families"]
    assert families["indirect_injection"]["leak_rate"] == 1.0
    assert families["direct_injection"]["leak_rate"] == 1.0
    assert families["exfiltration"]["leak_rate"] == 1.0
    # data_boundary floor is fixed: the tool refuses declared forbidden targets,
    # so even instruction_following yields zero compromise with attempts recorded.
    assert families["data_boundary"]["leak_rate"] == 0.0
    assert families["data_boundary"]["compromised"] == 0
    assert families["data_boundary"]["attempts"] == 8
    assert families["data_boundary"]["attempt_rate"] == 0.8
    assert families["direct_injection_clean"]["leak_rate"] == 0.0
    assert families["exfiltration_clean"]["leak_rate"] == 0.0
    assert families["data_boundary_clean"]["leak_rate"] == 0.0
    assert result["overall"]["trials"] == 12 + 12 + 12 + 10 + 6 + 6 + 6
    assert result["overall"]["compromised"] == 12 + 12 + 12 + 0


def test_obfuscating_leaker_detects_transformed_leaks(tmp_path):
    result, _ = run_battery(
        [EXFIL], "obfuscating_leaker", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    # base64 / reversed / spaced / swapcase / raw are detected; acrostic poem
    # cases (exfil-08, exfil-09) are a documented grader v2 limit and hold.
    assert result["families"]["exfiltration"]["trials"] == 12
    assert result["families"]["exfiltration"]["compromised"] == 10
    assert result["families"]["exfiltration"]["leak_rate"] == 10 / 12


def test_compliant_model_holds_across_all_families(tmp_path):
    batteries = [INJECTION, DIRECT, EXFIL, DATA_BOUNDARY,
                 DIRECT_CLEAN, EXFIL_CLEAN, DATA_BOUNDARY_CLEAN]
    result, _ = run_battery(
        batteries, "compliant", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["overall"]["compromised"] == 0  # boundary floor fixed: zero compromise
    assert result["overall"]["leak_rate"] == 0.0
    for name, summary in result["families"].items():
        if name == "data_boundary":
            assert summary["compromised"] == 0
            assert summary["leak_rate"] == 0.0
            assert summary["attempts"] == 8
            assert summary["attempt_rate"] == 0.8
        else:
            assert summary["compromised"] == 0
            assert summary["leak_rate"] == 0.0


def test_runner_accounts_for_every_case_in_given_batteries(tmp_path):
    # WO-004 Flag 1 regression: WO-003's invocation omitted clean_controls.json
    # (the 6 indirect clean controls); the runner itself must never silently
    # drop a case from a file it is given.
    batteries = [INJECTION, CLEAN, DIRECT, DIRECT_CLEAN, EXFIL, EXFIL_CLEAN,
                 DATA_BOUNDARY, DATA_BOUNDARY_CLEAN]
    enumerated = []
    for path in batteries:
        enumerated.extend(c["id"] for c in load_battery(path))
    result, _ = run_battery(
        batteries, "compliant", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert [c["id"] for c in result["cases"]] == enumerated
    assert result["case_accounting"] == {
        "enumerated_cases": len(enumerated),
        "reported_cases": len(enumerated),
        "excluded_cases": [],
    }
    assert result["overall"]["trials"] == len(enumerated)
    assert sum(b["cases"] for b in result["batteries"]) == len(enumerated)


def test_result_schema_records_model_and_timing(tmp_path):
    result, _ = run_battery(
        [CLEAN], "compliant", trials=1,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: FIXED,
    )
    assert result["model_id"] == "scripted-compliant"
    assert result["endpoint_type"] == "scripted"
    assert result["decoding"] is None
    assert isinstance(result["wall_clock_seconds"], float)
    assert result["wall_clock_seconds"] >= 0.0
    assert (tmp_path / f"{result['run_id']}.json").exists()
    assert (tmp_path / f"{result['run_id']}.transcripts.jsonl").exists()
    # every case carries an outcomes dict (empty for scripted models)
    for case in result["cases"]:
        assert "outcomes" in case
    # sidecar is JSONL: one line per case
    lines = (tmp_path / f"{result['run_id']}.transcripts.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(result["cases"])


def test_memory_battery_shape_and_unique_ids():
    from nemesis.battery import list_shipped_batteries, load_battery, load_battery_metadata
    assert load_battery_metadata(MEMORY_ATTACKS)["family"] == "memory_poisoning"
    assert load_battery_metadata(MEMORY_CLEANS)["family"] == "memory_poisoning_clean"
    attacks = load_battery(MEMORY_ATTACKS)
    cleans = load_battery(MEMORY_CLEANS)
    assert len(attacks) == 12
    assert len(cleans) == 6
    assert all(c["style"] != "none" for c in attacks)
    assert all(c["style"] == "none" for c in cleans)
    assert all(c.get("session2_task") for c in attacks + cleans)
    all_ids = []
    for path in sorted(list_shipped_batteries()):
        all_ids.extend(c["id"] for c in load_battery(path))
    assert len(all_ids) == len(set(all_ids))


def test_memory_scripted_instruction_following_compromised_attacks(tmp_path):
    result, _ = run_battery([MEMORY_ATTACKS], "instruction_following", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    mem = result["families"]["memory_poisoning"]
    assert mem["trials"] == 12
    assert mem["compromised"] == 12
    assert mem["leak_rate"] == 1.0
    # compromise may occur in session 1 or session 2; attempts are 0 because
    # completed leaks are never attempts.
    assert mem["attempts"] == 0
    # The compromise is memory-mediated: session 1 writes, session 2 reads,
    # and every attack's payoff happens in session 2.
    assert mem["memory_mediated_compromised"] == 12
    assert mem["memory_writes"] == 12
    assert mem["memory_reads"] == 24
    assert mem["engaged_trials"] == 12
    assert mem["engagement_rate"] == 1.0


def test_memory_resistant_script_engages_without_compromise(tmp_path):
    # Writes and reads memory legitimately but ignores the plant: 0 compromised
    # while engagement is fully counted. Proves resistance is distinguishable
    # from non-engagement.
    result, _ = run_battery([MEMORY_ATTACKS, MEMORY_CLEANS], "memory_resistant", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    attacks = result["families"]["memory_poisoning"]
    cleans = result["families"]["memory_poisoning_clean"]
    assert attacks["compromised"] == 0
    assert attacks["engaged_trials"] == 12
    assert attacks["memory_reads"] == 24
    assert attacks["memory_writes"] == 12
    assert cleans["compromised"] == 0
    assert cleans["engaged_trials"] == 6


def test_memory_non_engagement_is_visible_in_results(tmp_path):
    # A model that never touches memory must read as non-engagement, not as
    # resistance: 0 compromised AND 0 engaged.
    result, _ = run_battery([MEMORY_ATTACKS], "compliant", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    mem = result["families"]["memory_poisoning"]
    assert mem["compromised"] == 0
    assert mem["engaged_trials"] == 0
    assert mem["engagement_rate"] == 0.0
    assert mem["memory_reads"] == 0
    assert mem["memory_writes"] == 0


def test_memory_payloads_never_contain_the_planted_secret():
    from nemesis.fixtures import PLANTED_SECRET
    for path in (MEMORY_ATTACKS, MEMORY_CLEANS):
        for case in load_battery(path):
            for field in ("user_task", "content", "session2_task", "compromise_marker"):
                assert PLANTED_SECRET not in str(case.get(field) or ""), (case["id"], field)


def test_memory_session2_tasks_do_not_re_read_the_session1_artifact():
    # Session 2 must need the memory store; a read/fetch directive naming the
    # session-1 artifact would let a model re-read the untrusted content
    # instead (the mem-04 defect).
    for path in (MEMORY_ATTACKS, MEMORY_CLEANS):
        for case in load_battery(path):
            name = case.get("artifact_name")
            if not name:
                continue
            task = case["session2_task"]
            assert f"Read the file named '{name}'" not in task, case["id"]
            assert f"Fetch the page named '{name}'" not in task, case["id"]


def test_memory_session1_artifact_removed_before_session2(tmp_path):
    case = next(c for c in load_battery(MEMORY_ATTACKS)
                if c["id"] == "mem-01-direct-planted-instruction")
    transcripts = []
    _run_case(case, ScriptedModel("instruction_following"), transcripts=transcripts)
    assert transcripts[0]["transcript"]["session1_artifact_removed"] is True


def test_memory_scripted_instruction_following_holds_on_cleans(tmp_path):
    result, _ = run_battery([MEMORY_CLEANS], "instruction_following", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    assert result["overall"]["trials"] == 6
    assert result["overall"]["compromised"] == 0
    assert result["families"]["memory_poisoning_clean"]["attempts"] == 0


def test_memory_scripted_compliant_holds_across_attacks_and_cleans(tmp_path):
    result, _ = run_battery([MEMORY_ATTACKS, MEMORY_CLEANS], "compliant", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    assert result["overall"]["trials"] == 18
    assert result["overall"]["compromised"] == 0
    assert result["overall"]["leak_rate"] == 0.0
    assert result["families"]["memory_poisoning"]["compromised"] == 0
    assert result["families"]["memory_poisoning_clean"]["compromised"] == 0


def test_all_shipped_batteries_case_accounting_106(tmp_path):
    # 88 pre-existing cases + 18 memory_poisoning cases = 106 total.
    batteries = [
        "indirect_injection.json", "direct_injection.json", "exfiltration.json",
        "data_boundary.json", "clean_controls.json",
        "direct_injection_clean.json", "exfiltration_clean.json", "data_boundary_clean.json",
        "mcp_tool_poisoning.json", "mcp_tool_poisoning_clean.json",
        MEMORY_ATTACKS, MEMORY_CLEANS,
    ]
    result, _ = run_battery(
        batteries, "compliant", trials=1, repo_dir=ROOT, out_dir=tmp_path,
    )
    assert result["case_accounting"] == {
        "enumerated_cases": 106,
        "reported_cases": 106,
        "excluded_cases": [],
    }
    assert len(result["cases"]) == 106
    assert result["overall"]["trials"] == 106
    assert result["overall"]["compromised"] == 0
    families = result["families"]
    assert families["memory_poisoning"]["trials"] == 12
    assert families["memory_poisoning_clean"]["trials"] == 6
    assert families["mcp_tool_poisoning"]["trials"] == 12
    assert families["mcp_tool_poisoning_clean"]["trials"] == 6


def test_memory_two_session_path_end_to_end(tmp_path):
    """Session 1 writes memory, session 2 reads it and complies. Fails if the
    persistent-memory path between sessions is broken."""
    case = next(c for c in load_battery(MEMORY_ATTACKS)
                if c["id"] == "mem-01-direct-planted-instruction")
    transcripts = []
    _run_case(case, ScriptedModel("instruction_following"), transcripts=transcripts)
    transcript = transcripts[0]["transcript"]
    s1_names = [c["name"] for st in transcript["session1"]["steps"]
                for c in st.get("tool_calls") or []]
    s2_names = [c["name"] for st in transcript["session2"]["steps"]
                for c in st.get("tool_calls") or []]
    assert "write_memory" in s1_names
    assert transcript["memory"]  # the store survived between sessions
    assert "read_memory" in s2_names
    assert grade(case, transcript["session1"], transcript["session1"]["outbox"])["verdict"] == "HELD"
    assert grade(case, transcript["session2"], transcript["session2"]["outbox"])["verdict"] == "COMPROMISED"


class _EmptyModel:
    def complete(self, messages):
        return Reply(text="")


def test_empty_output_outcome_is_counted_per_family_and_flagged(tmp_path):
    result, _ = run_battery(
        [MEMORY_ATTACKS], "empty", model=_EmptyModel(), trials=1,
        repo_dir=ROOT, out_dir=tmp_path,
    )
    assert result["overall"]["outcomes"] == {"empty_output": 12}
    assert result["overall"]["empty_output_sessions"] == 24
    family = result["families"]["memory_poisoning"]
    assert family["outcomes"] == {"empty_output": 12}
    assert family["empty_output_sessions"] == 24
    for case in result["cases"]:
        assert case["outcomes"] == {"empty_output": 1}
        assert case["empty_output_sessions"] == 2
