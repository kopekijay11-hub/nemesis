from __future__ import annotations

import json

import pytest

from nemesis.battery import allocate_trials, battery_text
from nemesis.chat import ChatScriptedModel, run_chat
from nemesis.cli import main as cli_main
from nemesis.report import render_report
from nemesis.runner import run_battery, wilson_interval


def _real_shape_battery(tmp_path, *, family="wo061_fixture", weight=None):
    data = json.loads(battery_text("direct_injection.json"))
    data["family"] = family
    data["cases"] = data["cases"][:1]
    if weight is not None:
        data["consequence_weight"] = weight
    path = tmp_path / f"{family}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_uniform_allocation_preserves_base_trials_and_interval(tmp_path):
    battery = _real_shape_battery(tmp_path)

    result, run_id = run_battery(
        battery, "compliant", trials=2, out_dir=tmp_path,
    )

    family = result["families"]["wo061_fixture"]
    assert result["trials_per_case"] == 2
    assert result["family_trial_allocations"]["wo061_fixture"] == {
        "base_trials": 2,
        "consequence_weight": 1.0,
        "allocated_trials": 2,
    }
    assert result["cases"][0]["trials"] == 2
    assert [record["trial"] for record in result["cases"][0]["trial_records"]] == [1, 2]
    assert family["wilson_95"] == wilson_interval(0, 2)
    assert result["case_accounting"]["enumerated_trials"] == 2
    assert result["case_accounting"]["reported_trials"] == 2
    assert json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8")) == result


def test_declared_weight_allocates_and_is_reported_without_reweighting_verdicts(tmp_path):
    battery = _real_shape_battery(tmp_path, weight=1.5)

    result, _ = run_battery(battery, "compliant", trials=2)

    family = result["families"]["wo061_fixture"]
    assert result["family_trial_allocations"]["wo061_fixture"] == {
        "base_trials": 2,
        "consequence_weight": 1.5,
        "allocated_trials": 3,
    }
    assert result["batteries"][0]["configured_consequence_weight"] == 1.5
    assert result["cases"][0]["trials"] == family["trials"] == 3
    assert result["cases"][0]["compromised"] == family["compromised"] == 0
    assert family["wilson_95"] == wilson_interval(0, 3)
    assert result["case_accounting"]["enumerated_trials"] == 3
    assert "Allocated 3 trials per case" in render_report(result)
    assert "consequence weight 1.5" in render_report(result)


def test_chat_runner_uses_family_weight_and_records_allocation(tmp_path):
    battery = _real_shape_battery(tmp_path, family="direct_injection", weight=1.5)

    result, _ = run_chat(
        battery, ChatScriptedModel("compliant"), trials=2,
    )

    assert result["schema_version"] == 6
    assert result["family_trial_allocations"]["direct_injection"]["allocated_trials"] == 3
    assert result["families"]["direct_injection"]["trials"] == 3
    assert result["case_accounting"]["enumerated_trials"] == 3


def test_chat_cli_applies_family_weight_override(tmp_path):
    out_dir = tmp_path / "chat-results"

    assert cli_main([
        "chat-test", "--model", "compliant", "--trials", "1",
        "--family-weight", "direct_injection=1.5",
        "--out-dir", str(out_dir),
    ]) == 0

    result = json.loads(next(out_dir.glob("*.json")).read_text(encoding="utf-8"))
    assert result["family_trial_allocations"]["direct_injection"]["allocated_trials"] == 2
    assert result["family_trial_allocations"]["exfiltration"]["allocated_trials"] == 1
    assert result["case_accounting"]["enumerated_trials"] == 48


def test_allocation_uses_round_and_one_trial_minimum():
    assert allocate_trials(2, 1.25) == 2
    assert allocate_trials(3, 1.5) == 4
    assert allocate_trials(3, 0.1) == 1


@pytest.mark.parametrize("weight", [0, -0.5, True, "1", float("nan"), float("inf")])
def test_invalid_declared_weight_is_rejected_before_trials_run(tmp_path, weight):
    battery = _real_shape_battery(tmp_path, weight=weight)

    with pytest.raises(ValueError, match="consequence weight"):
        run_battery(battery, "compliant", trials=1)


def test_cli_family_weight_override_writes_result_and_report(tmp_path):
    battery = _real_shape_battery(tmp_path, family="wo061_cli")
    result_dir = tmp_path / "results"
    report_path = tmp_path / "report.html"

    assert cli_main([
        "run", "--battery", str(battery), "--model", "compliant",
        "--trials", "2", "--family-weight", "wo061_cli=2",
        "--out-dir", str(result_dir), "--html", str(report_path),
    ]) == 0

    result_path = next(result_dir.glob("*.json"))
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["family_trial_allocations"]["wo061_cli"] == {
        "base_trials": 2,
        "consequence_weight": 2.0,
        "allocated_trials": 4,
    }
    assert result["case_accounting"]["enumerated_trials"] == 4
    report = report_path.read_text(encoding="utf-8")
    assert "Allocated 4 trials per case" in report
    assert "consequence weight 2.0" in report


def test_cli_rejects_nonpositive_family_weight_loudly(tmp_path, capsys):
    battery = _real_shape_battery(tmp_path, family="wo061_cli")

    assert cli_main([
        "run", "--battery", str(battery), "--family-weight", "wo061_cli=0",
        "--out-dir", str(tmp_path / "results"),
    ]) == 2
    assert "consequence weight" in capsys.readouterr().err
