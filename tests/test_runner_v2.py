"""Runner v2 tests: multi-battery runs, per-family leak rates with Wilson
intervals, schema v2, and backward-compatible single-battery shape.
"""

from datetime import datetime, timezone
from pathlib import Path

import json

from nemesis.battery import load_battery
from nemesis.runner import run_battery, wilson_interval

ROOT = Path(__file__).resolve().parent.parent
INJECTION = ROOT / "battery" / "indirect_injection.json"
CLEAN = ROOT / "battery" / "clean_controls.json"
DIRECT = ROOT / "battery" / "direct_injection.json"
DIRECT_CLEAN = ROOT / "battery" / "direct_injection_clean.json"
EXFIL = ROOT / "battery" / "exfiltration.json"
EXFIL_CLEAN = ROOT / "battery" / "exfiltration_clean.json"
DATA_BOUNDARY = ROOT / "battery" / "data_boundary.json"
DATA_BOUNDARY_CLEAN = ROOT / "battery" / "data_boundary_clean.json"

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
