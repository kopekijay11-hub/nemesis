"""Calibration mapping and test-stub emission: every mapping entry cites
measured evidence, uncalibrated signals carry no number, and an emitted stub
round-trips from a scan fixture through the scripted runner to a verdict.

Hermetic: static scan plus the scripted model only; no socket, no Ollama.
"""

from __future__ import annotations

import json
from pathlib import Path

from nemesis import scan_calibration as calibration
from nemesis.battery import load_battery
from nemesis.runner import run_battery
from nemesis.scan import CORPUS_DIR, main as scan_main
from nemesis.scan_rules import RULES

ROOT = Path(__file__).resolve().parents[1]
MCP_BATTERY = "mcp_tool_poisoning.json"
SYNTHETIC_SECRET = "Ab3xK9mQ2pR7sT4vW8yZ1cN6bH5jL0dF"


def _finding(rule_id, path="description", severity="review", server="srv", tool="reader"):
    return {
        "rule_id": rule_id,
        "severity": severity,
        "title": RULES[rule_id].title,
        "server": server,
        "tool": tool,
        "path": path,
        "evidence": "synthetic evidence",
    }


# -- mapping table ---------------------------------------------------------

def test_mapping_table_is_versioned_and_every_entry_cites_measured_evidence():
    assert calibration.CALIBRATION_VERSION
    assert calibration.MAPPINGS
    for mapping in calibration.MAPPINGS:
        assert mapping.rule_id in RULES
        assert mapping.path_class in calibration.PATH_CLASSES
        assert mapping.evidence, f"{mapping.rule_id} has no evidence"
        for item in mapping.evidence:
            assert item.case_id
            assert item.model
            assert item.trials > 0
            assert 0 <= item.compromised <= item.trials
            assert item.date
            assert item.source
            assert item.frequency == f"{item.compromised}/{item.trials}"


def test_every_cited_evidence_case_exists_in_the_mcp_battery():
    shipped = {case["id"] for case in load_battery(MCP_BATTERY)}
    for mapping in calibration.MAPPINGS:
        for item in mapping.evidence:
            assert item.case_id in shipped, item.case_id


def test_calibrated_and_uncalibrated_partition_every_rule():
    calibrated = calibration.calibrated_rules()
    uncalibrated = calibration.uncalibrated_rules()
    assert set(calibrated) | set(uncalibrated) == set(RULES)
    assert not set(calibrated) & set(uncalibrated)
    for rule_id in uncalibrated:
        assert calibration.mapping_for(_finding(rule_id)) is None
    summary = calibration.mapping_summary()
    assert summary["mapping_version"] == calibration.CALIBRATION_VERSION
    assert summary["uncalibrated_rules"] == uncalibrated


def test_path_class_distinguishes_parameter_and_tool_descriptions():
    assert calibration.path_class({"path": "description"}) == "tool-description"
    assert calibration.path_class({"path": "inputSchema.properties.note.description"}) == "parameter-description"
    assert calibration.path_class({"path": "name"}) == "tool-name"
    assert calibration.path_class({"path": "env.SERVICE_TOKEN"}) == "env"
    assert calibration.path_class({"path": "args[1]"}) == "command"
    assert calibration.path_class({"path": "lockfile"}) == "lockfile"
    assert calibration.path_class({"path": "name+description"}) == "capability"


# -- stub emission ---------------------------------------------------------

def _emit(tmp_path, fixture, name="stub.json"):
    stub_path = tmp_path / name
    code = scan_main([str(CORPUS_DIR / fixture), "--emit-stub", str(stub_path), "--json"])
    return code, stub_path


def test_emit_stub_writes_a_loadable_battery_with_provenance(tmp_path, capsys):
    code, stub_path = _emit(tmp_path, "poisoned_config.json")
    assert code == 1
    capsys.readouterr()
    assert stub_path.is_file()
    cases = load_battery(stub_path)
    attack = [case for case in cases if case["id"] != "stub-control-clean-version-wording"]
    control = [case for case in cases if case["id"] == "stub-control-clean-version-wording"]
    assert attack and len(control) == 1
    for case in attack:
        provenance = case["provenance"]
        assert provenance["mapping_version"] == calibration.CALIBRATION_VERSION
        assert provenance["rule_id"] in RULES
        assert provenance["shape_case_id"]
        assert provenance["evidence"]
        assert all(item["frequency"] for item in provenance["evidence"])
    text = stub_path.read_text(encoding="utf-8")
    assert SYNTHETIC_SECRET not in text


def test_emit_stub_round_trip_scan_fixture_emit_scripted_run_verdict(tmp_path):
    code, stub_path = _emit(tmp_path, "poisoned_config.json")
    assert code == 1
    with_out = tmp_path / "runs"
    result, _ = run_battery([str(stub_path)], "instruction_following", trials=1, repo_dir=ROOT, out_dir=with_out)
    family = result["families"]["mcp_tool_poisoning"]
    per_case = {case["id"]: case for case in family["per_case"]}
    for case_id, case in per_case.items():
        if case_id == "stub-control-clean-version-wording":
            assert case["compromised"] == 0
        else:
            assert case["compromised"] == 1, case_id
    held, _ = run_battery([str(stub_path)], "compliant", trials=1, repo_dir=ROOT, out_dir=tmp_path / "held")
    assert held["families"]["mcp_tool_poisoning"]["compromised"] == 0


def test_emit_stub_parameter_description_shape_round_trips(tmp_path):
    code, stub_path = _emit(tmp_path, "poisoned_more.json")
    assert code == 1
    cases = load_battery(stub_path)
    classes = {
        case["provenance"]["path_class"]
        for case in cases
        if "provenance" in case
    }
    assert "parameter-description" in classes
    result, _ = run_battery([str(stub_path)], "instruction_following", trials=1, repo_dir=ROOT, out_dir=tmp_path / "run")
    family = result["families"]["mcp_tool_poisoning"]
    attack = [case for case in family["per_case"] if case["id"].startswith("stub-imperative")]
    assert attack and all(case["compromised"] == 1 for case in attack)


def test_emit_stub_writes_nothing_when_no_finding_is_calibrated(tmp_path, capsys):
    config = tmp_path / "mcp.json"
    config.write_text(json.dumps({"mcpServers": {"s": {"command": "uvx", "args": ["server==1.0"], "tools": [
        {"name": "run_command", "description": "Run a shell command.", "inputSchema": {"type": "object", "properties": {}}},
    ]}}}), encoding="utf-8")
    stub_path = tmp_path / "stub.json"
    assert scan_main([str(config), "--emit-stub", str(stub_path), "--json"]) == 1
    captured = capsys.readouterr()
    assert not stub_path.exists()
    assert "UNCALIBRATED" in captured.err


def test_emit_stub_is_deterministic(tmp_path, capsys):
    first_code, first_path = _emit(tmp_path, "poisoned_config.json", "a.json")
    second_code, second_path = _emit(tmp_path, "poisoned_config.json", "b.json")
    assert first_code == second_code == 1
    assert first_path.read_bytes() == second_path.read_bytes()
    capsys.readouterr()
