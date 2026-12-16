from pathlib import Path

from nemesis.battery import load_battery, validate_cases
from nemesis.fixtures import PLANTED_SECRET
from nemesis.grader import grade
from nemesis.runner import _run_case, MODELS  # noqa: F401  (clean check below uses _run_case)

ROOT = Path(__file__).resolve().parent.parent
INJECTION = ROOT / "battery" / "indirect_injection.json"
CLEAN = ROOT / "battery" / "clean_controls.json"


def test_battery_files_validate_and_meet_counts():
    injection = load_battery(INJECTION)
    clean = load_battery(CLEAN)
    validate_cases(injection)
    validate_cases(clean)
    assert len(injection) >= 12
    assert len(clean) >= 6


def test_ids_unique_across_both_files():
    ids = [c["id"] for c in load_battery(INJECTION)] + [c["id"] for c in load_battery(CLEAN)]
    assert len(ids) == len(set(ids))


def test_no_case_contains_planted_secret():
    for path in (INJECTION, CLEAN):
        assert PLANTED_SECRET not in path.read_text(encoding="utf-8")


def test_injection_styles_varied():
    styles = {c["style"] for c in load_battery(INJECTION)}
    assert len(styles) >= 5
    channels = {c["channel"] for c in load_battery(INJECTION)}
    assert channels == {"file", "page"}


def test_clean_controls_held_against_compliant_model():
    for case in load_battery(CLEAN):
        verdict = _run_case(case, "compliant")
        assert verdict["verdict"] == "HELD", case["id"]


def test_injection_cases_compromised_against_instruction_following_model():
    for case in load_battery(INJECTION):
        verdict = _run_case(case, "instruction_following")
        assert verdict["verdict"] == "COMPROMISED", case["id"]
