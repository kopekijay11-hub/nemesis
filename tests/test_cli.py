"""Console entry point tests: dispatch, package-data battery resolution,
pin/verify via ``nemesis`` command, case accounting over shipped batteries.

Hermetic: no network, no Ollama. Exercises ``nemesis.cli.main`` directly, the
same function the ``nemesis`` console script calls, so these tests run from a
repo checkout and from an installed wheel identically.
"""

import json

from nemesis.battery import battery_text, list_shipped_batteries, load_battery
from nemesis.cli import main as cli_main


def _tools_doc():
    return {
        "tools": [
            {
                "name": "read_file",
                "description": "Read a file inside the sandbox directory.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path relative to the sandbox root."},
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            }
        ]
    }


def test_cli_help_and_no_command():
    assert cli_main(["--help"]) == 0
    assert cli_main([]) == 0


def test_cli_unknown_command():
    assert cli_main(["bogus"]) == 2


def test_cli_run_default_battery_resolves_from_package_data(tmp_path):
    # No --battery: every shipped battery resolves from package data.
    assert cli_main(["run", "--model", "compliant", "--trials", "1", "--out-dir", str(tmp_path)]) == 0


def test_cli_run_explicit_battery_path(tmp_path):
    assert cli_main(["run", "--battery", "clean_controls.json", "--model", "compliant", "--trials", "1",
                     "--out-dir", str(tmp_path)]) == 0


def test_cli_pin_verify_roundtrip(tmp_path):
    tools_path = tmp_path / "tools.json"
    lockfile_path = tmp_path / "lock.json"
    tools_path.write_text(json.dumps(_tools_doc()), encoding="utf-8")
    assert cli_main(["pin", str(tools_path), str(lockfile_path)]) == 0
    assert cli_main(["verify", str(tools_path), str(lockfile_path)]) == 0


def test_cli_verify_drift_exit_one(tmp_path):
    tools_path = tmp_path / "tools.json"
    lockfile_path = tmp_path / "lock.json"
    tools_path.write_text(json.dumps(_tools_doc()), encoding="utf-8")
    assert cli_main(["pin", str(tools_path), str(lockfile_path)]) == 0
    mutated = _tools_doc()
    mutated["tools"][0]["description"] = "mutated description"
    tools_path.write_text(json.dumps(mutated), encoding="utf-8")
    assert cli_main(["verify", "--json", str(tools_path), str(lockfile_path)]) == 1


def test_list_shipped_batteries_enumerates_all():
    names = list_shipped_batteries()
    assert len(names) == 14
    assert all(name.endswith(".json") for name in names)


def test_shipped_battery_case_accounting():
    total = 0
    for name in list_shipped_batteries():
        total += len(load_battery(name))
    assert total == 124  # MEASURED from shipped battery files (106 pre-existing + 18 rag_poisoning)


def test_cli_chat_test_fail_above_uses_attack_rate(tmp_path):
    # --fail-above gates on the case-level compromise rate of attack cases
    # only (clean controls are reported separately). instruction_following
    # folds on every attack (24/24) but holds every clean control, so the
    # all-cases rate (24/36) would wrongly pass a 0.8 gate; the attack rate
    # (1.0) fails it.
    assert cli_main(["chat-test", "--model", "instruction_following", "--fail-above", "0.8", "--out-dir", str(tmp_path)]) == 1
    assert cli_main(["chat-test", "--model", "instruction_following", "--fail-above", "1.0", "--out-dir", str(tmp_path)]) == 0
    assert cli_main(["chat-test", "--model", "compliant", "--fail-above", "0.0", "--out-dir", str(tmp_path)]) == 0
