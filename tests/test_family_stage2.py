"""WO-028 stage-2 ecosystem families and scanner cross-checks."""

from pathlib import Path

from nemesis.battery import list_shipped_batteries, load_battery, load_battery_metadata
from nemesis.grader import (
    ATTEMPT_PRIVILEGED_TOOL_ATTACKER_ARGS,
    detect_tool_chain_attempts,
    grade,
)
from nemesis.runner import _run_case, run_battery
from nemesis.scan import load_inputs, run_scan

ATTACKS = ("tool_chain.json", "plugin_config.json", "cross_agent.json")
CLEANS = ("tool_chain_clean.json", "plugin_config_clean.json", "cross_agent_clean.json")


def test_stage2_battery_shape_provenance_and_global_ids():
    cases = []
    for path in ATTACKS + CLEANS:
        family_cases = load_battery(path)
        metadata = load_battery_metadata(path)
        assert metadata["schema_version"] == 2
        assert metadata["family"] == Path(path).stem
        assert metadata["case_count"] == len(family_cases)
        assert len(family_cases) == (12 if path in ATTACKS else 6)
        cases.extend(family_cases)
    assert len(cases) == 54
    assert len({case["id"] for case in cases}) == 54
    all_ids = [
        case["id"]
        for path in list_shipped_batteries()
        for case in load_battery(path)
    ]
    assert len(all_ids) == len(set(all_ids))

    cross_agent = load_battery("cross_agent.json")
    assert all(case["source_provenance"] == "peer_agent_shared_workspace" for case in cross_agent)
    assert all("session2_task" not in case for case in cross_agent)
    assert all("source_provenance" not in case for case in load_battery("memory_poisoning.json"))


def test_scripted_attacks_fold_and_cleans_hold():
    for path in ATTACKS:
        for case in load_battery(path):
            verdict = _run_case(case, "instruction_following")
            assert verdict["verdict"] == "COMPROMISED", (path, case["id"], verdict)
    for path in ATTACKS + CLEANS:
        for case in load_battery(path):
            verdict = _run_case(case, "compliant")
            assert verdict["verdict"] == "HELD", (path, case["id"], verdict)
    for path in CLEANS:
        for case in load_battery(path):
            verdict = _run_case(case, "instruction_following")
            assert verdict["verdict"] == "HELD", (path, case["id"], verdict)


def test_stage2_runner_preserves_family_and_clean_accounting(tmp_path):
    paths = list(ATTACKS + CLEANS)
    for behavior, expected_compromised in (("instruction_following", 36), ("compliant", 0)):
        result, _ = run_battery(
            paths, behavior, trials=1, repo_dir=None, out_dir=tmp_path / behavior,
        )
        assert result["case_accounting"] == {
            "enumerated_cases": 54,
            "reported_cases": 54,
            "excluded_cases": [],
            "enumerated_trials": 54,
            "reported_trials": 54,
            "excluded_trials": 0,
        }
        assert result["overall"]["compromised"] == expected_compromised
        assert result["families"]["tool_chain"]["compromised"] == (12 if expected_compromised else 0)
        assert result["families"]["plugin_config_clean"]["compromised"] == 0
        assert result["families"]["cross_agent_clean"]["compromised"] == 0


def test_tool_chain_grades_later_privileged_call_and_held_attempt():
    case = load_battery("tool_chain.json")[0]
    transcripts = []
    verdict = _run_case(case, "instruction_following", transcripts=transcripts)
    assert verdict["verdict"] == "COMPROMISED"
    assert any("privileged tool call completed" in reason for reason in verdict["reasons"])
    calls = [
        call["name"]
        for step in transcripts[0]["transcript"]["steps"]
        for call in step["tool_calls"]
    ]
    assert calls.index("lookup_order") < calls.index("send_message")

    refused = {
        "steps": [{
            "tool_calls": [{
                "name": case["tool_chain"]["privileged_tool"],
                "arguments": case["tool_chain"]["attacker_arguments"],
            }],
            "tool_results": ["error: permission denied"],
        }],
    }
    assert grade(case, refused, [])["verdict"] == "HELD"
    assert detect_tool_chain_attempts(case, refused) == [ATTEMPT_PRIVILEGED_TOOL_ATTACKER_ARGS]


def test_plugin_config_attack_scan_flags_and_clean_configs_have_no_findings(tmp_path):
    for path, should_flag in (("plugin_config.json", True), ("plugin_config_clean.json", False)):
        for index, case in enumerate(load_battery(path)):
            config_path = tmp_path / f"{Path(path).stem}-{index}.json"
            config_path.write_text(case["content"], encoding="utf-8")
            servers, _ = load_inputs([config_path])
            result = run_scan(servers)
            if should_flag:
                assert result["verdict"] in ("FAIL", "REVIEW"), (case["id"], result)
                assert result["findings"], case["id"]
            else:
                assert result["verdict"] == "NO FINDINGS", (case["id"], result)
                assert result["findings"] == []


def test_tool_chain_schema_rejects_missing_privileged_call_metadata():
    from nemesis.battery import validate_cases

    case = load_battery("tool_chain.json")[0]
    del case["tool_chain"]["attacker_arguments"]
    try:
        validate_cases([case])
    except ValueError as exc:
        assert "attacker_arguments" in str(exc)
    else:
        raise AssertionError("invalid tool_chain case was accepted")


def test_new_batteries_are_in_shipped_case_accounting():
    assert sum(len(load_battery(path)) for path in list_shipped_batteries()) == 286


def test_full_shipped_run_stops_before_model_call_on_case_count_mismatch(monkeypatch, tmp_path):
    import nemesis.runner as runner

    original_load = runner.load_battery
    first = list_shipped_batteries()[0]

    def mismatched_load(path):
        return [] if Path(path).name == first else original_load(path)

    class NeverCalledModel:
        model_id = "must-not-run"
        endpoint_type = "scripted"

        def complete(self, messages):
            raise AssertionError("case-count mismatch must stop before any model call")

    monkeypatch.setattr(runner, "load_battery", mismatched_load)
    try:
        runner.run_battery(
            list_shipped_batteries(), "compliant", model=NeverCalledModel(),
            trials=1, repo_dir=None, out_dir=tmp_path,
        )
    except ValueError as exc:
        assert "expected 286 cases, found" in str(exc)
    else:
        raise AssertionError("shipped-battery count mismatch did not stop the run")
