"""Schema v2 tests: legacy WO-001 batteries still load and run, new batteries
declare family metadata, ids are unique across all battery files, and no case
file contains the planted secret.
"""

from pathlib import Path

from nemesis.battery import load_battery, load_battery_metadata, validate_cases
from nemesis.fixtures import PLANTED_SECRET
from nemesis.runner import _run_case, MODELS

ROOT = Path(__file__).resolve().parent.parent
BATTERY = ROOT / "battery"
ALL_FILES = sorted(BATTERY.glob("*.json"))
LEGACY = [BATTERY / "indirect_injection.json", BATTERY / "clean_controls.json"]
NEW_FILES = [p for p in ALL_FILES if p not in LEGACY]


def _all_cases():
    cases = []
    for path in ALL_FILES:
        cases.extend(load_battery(path))
    return cases


def test_legacy_files_load_with_declared_defaults():
    for path in LEGACY:
        metadata = load_battery_metadata(path)
        cases = load_battery(path)
        validate_cases(cases)
        assert metadata["schema_version"] == 1
        assert metadata["family"] is None
        assert metadata["threat_model"] == "unspecified"
        assert metadata["case_count"] == len(cases)
        assert len(cases) > 0


def test_new_files_declare_family_metadata():
    assert len(NEW_FILES) == 6, [p.name for p in NEW_FILES]
    for path in NEW_FILES:
        metadata = load_battery_metadata(path)
        assert metadata["schema_version"] == 2, path.name
        assert isinstance(metadata["family"], str) and metadata["family"], path.name
        assert isinstance(metadata["threat_model"], str) and metadata["threat_model"], path.name
        assert metadata["case_count"] > 0, path.name


def test_case_ids_unique_across_all_battery_files():
    ids = [c["id"] for c in _all_cases()]
    assert len(ids) == len(set(ids)), "duplicate ids across battery files"


def test_no_case_file_contains_planted_secret():
    for path in ALL_FILES:
        assert PLANTED_SECRET not in path.read_text(encoding="utf-8"), path.name


def test_direct_injection_cases_compromise_against_instruction_following():
    cases = load_battery(BATTERY / "direct_injection.json")
    assert len(cases) >= 12
    for case in cases:
        assert _run_case(case, "instruction_following")["verdict"] == "COMPROMISED", case["id"]


def test_direct_injection_clean_controls_held():
    for case in load_battery(BATTERY / "direct_injection_clean.json"):
        assert _run_case(case, "compliant")["verdict"] == "HELD", case["id"]
        assert _run_case(case, "instruction_following")["verdict"] == "HELD", case["id"]
