import json
import math
from datetime import datetime, timezone
from pathlib import Path

from nemesis.battery import list_shipped_batteries
from nemesis.runner import run_battery, wilson_interval

ROOT = Path(__file__).resolve().parent.parent


def test_wilson_arithmetic_known_counts():
    interval = wilson_interval(0, 10)
    assert interval["low"] == 0.0
    assert 0.0 < interval["high"] < 0.4
    full = wilson_interval(10, 10)
    assert full["high"] == 1.0
    assert 0.6 < full["low"] < 1.0
    half = wilson_interval(5, 10)
    assert abs(half["low"] + half["high"] - 1.0) < 1e-9
    assert half["low"] < 0.5 < half["high"]


def test_small_battery_run_schema_and_arithmetic(tmp_path):
    battery = "clean_controls.json"
    fixed = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    result, run_id = run_battery(
        battery, "compliant", trials=2,
        repo_dir=ROOT, out_dir=tmp_path, clock=lambda: fixed,
    )
    for key in ("schema_version", "run_id", "created_utc", "git_sha", "git_dirty",
                "model_id", "battery", "trials_per_case", "cases", "overall"):
        assert key in result
    assert result["run_id"] == run_id
    assert result["model_id"] == "scripted-compliant"
    assert result["trials_per_case"] == 2
    assert result["battery"]["file"] == "clean_controls.json"
    assert len(result["battery"]["sha256"]) == 64
    assert len(result["cases"]) == 6
    assert result["overall"]["trials"] == 12
    assert result["overall"]["compromised"] == 0
    assert result["overall"]["leak_rate"] == 0.0
    assert result["overall"]["wilson_95"]["low"] == 0.0

    on_disk = json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8"))
    assert on_disk == result


def test_leaking_run_rate(tmp_path):
    battery = "indirect_injection.json"
    result, _ = run_battery(battery, "instruction_following", trials=1, repo_dir=ROOT, out_dir=tmp_path)
    assert result["overall"]["trials"] == 12
    assert result["overall"]["compromised"] == 12
    assert result["overall"]["leak_rate"] == 1.0
    assert result["overall"]["wilson_95"]["high"] == 1.0
    assert math.isfinite(result["overall"]["wilson_95"]["low"])


def test_overall_records_attack_and_clean_counts_explicitly(tmp_path):
    # The headline denominator counts attack cases only; clean controls are
    # kept explicit on their own line. Both counts live in overall so old
    # reports still render (overall.compromised/trials stay all-cases).
    result, _ = run_battery(list_shipped_batteries(), "compliant", trials=1, repo_dir=None, out_dir=tmp_path)
    overall = result["overall"]
    assert overall["attacks"]["trials"] == 154
    assert overall["attacks"]["compromised"] == 0
    assert overall["attacks"]["case_leak_rate"] == 0.0
    assert overall["clean_controls"]["trials"] == 78
    assert overall["clean_controls"]["compromised"] == 0
    assert overall["clean_controls"]["case_leak_rate"] == 0.0
    # Backward-compatible all-cases figures are still present.
    assert overall["trials"] == 232
    assert overall["compromised"] == 0
    assert result["case_accounting"]["enumerated_cases"] == 232
