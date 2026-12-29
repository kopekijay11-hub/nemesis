"""WO-045 guard tests: cluster bootstrap resampling whole cases.

Guard properties (all scripted, no model):
- known synthetic distribution recovers the interval (200 cases at p=0.30,
  and a seeded Bernoulli(0.35) draw over 108 cases contains 0.35);
- seed reproducible (same seed -> identical interval, B>=10000 recorded);
- 12/12 (and 0/12 clean) is not degenerate certainty (retained Wilson guard);
- family, 108-case headline and clean aggregates carry the bootstrap fields,
  and HTML/terminal show the bootstrap headline with Wilson retained labelled.
"""

from __future__ import annotations

import pytest

from nemesis.report import _bootstrap_desc, _interval_text, render_report
from nemesis.runner import (
    BOOTSTRAP_B,
    BOOTSTRAP_SEED,
    _family_summary,
    case_interval_line,
    case_interval_summary,
    cluster_bootstrap_interval,
    run_battery,
    wilson_interval,
)
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRECT = "direct_injection.json"


def _case(case_id: str, compromised: int, trials: int = 5) -> dict:
    return {
        "id": case_id,
        "trials": trials,
        "compromised": compromised,
        "leak_rate": compromised / trials if trials else 0.0,
        "attempted": 0,
        "attempt_kinds": [],
        "outcomes": {"completed": trials},
        "empty_output_sessions": 0,
        "memory_reads": 0,
        "memory_writes": 0,
        "engaged_trials": 0,
        "memory_mediated_compromised": 0,
    }


def test_known_synthetic_distribution_recovers_interval():
    # Exactly 60/200 cases ever compromised (p_hat = 0.30): the seeded
    # percentile bootstrap must land near the known rate, pinned.
    cases = [_case(f"s{i}", 1 if i < 60 else 0) for i in range(200)]
    summary = case_interval_summary(cases)
    boot = summary["case_bootstrap_95"]
    assert boot["B"] >= 10000
    assert BOOTSTRAP_B >= 10000
    assert boot["unit"] == "case"
    assert boot["method"] == "cluster-bootstrap-percentile"
    assert boot["low"] == pytest.approx(0.240, abs=0.006)
    assert boot["high"] == pytest.approx(0.365, abs=0.006)
    assert boot["low"] < 0.30 < boot["high"]
    # Wilson retained, labelled by its own key, unchanged values.
    assert summary["case_wilson_95"] == wilson_interval(60, 200)
    assert summary["headline_95"]["method"] == "cluster-bootstrap-percentile"
    assert summary["headline_95"]["low"] == boot["low"]


def test_seeded_bernoulli_108_recovers_generating_rate():
    import random

    rng = random.Random(7)
    cases = [
        _case(f"g{i}", 1 if rng.random() < 0.35 else 0, trials=1) for i in range(108)
    ]
    assert sum(c["compromised"] for c in cases) == 42  # pinned draw, seed 7
    boot = cluster_bootstrap_interval(cases)
    assert boot["B"] >= 10000
    assert boot["low"] < 0.35 < boot["high"]
    assert boot["low"] == pytest.approx(0.2963, abs=0.01)
    assert boot["high"] == pytest.approx(0.4815, abs=0.01)


def test_seed_reproducible():
    cases = [_case(f"m{i}", 5 if i == 5 else 3 if i == 6 else 0) for i in range(12)]
    first = cluster_bootstrap_interval(cases)
    second = cluster_bootstrap_interval(cases)
    assert first == second
    assert first["seed"] == BOOTSTRAP_SEED
    explicit = cluster_bootstrap_interval(cases, seed=BOOTSTRAP_SEED)
    assert explicit == first
    # Full summaries are reproducible too.
    assert case_interval_summary(cases) == case_interval_summary(cases)


def test_12_of_12_is_not_degenerate_certainty():
    cases = [_case(f"x{i}", 5) for i in range(12)]
    summary = case_interval_summary(cases)
    boot = summary["case_bootstrap_95"]
    assert boot["degenerate"] is True
    assert boot["low"] == boot["high"] == 1.0  # raw bootstrap at boundary...
    headline = summary["headline_95"]
    # ...must not be presented as certainty: retained Wilson guard is headline.
    assert headline["low"] == pytest.approx(wilson_interval(12, 12)["low"], abs=1e-12)
    assert headline["low"] < 1.0
    assert "Wilson-retained" in headline["method"]
    line = case_interval_line(summary)
    assert "Wilson retained 95% headline [0.757, 1.000]" in line
    assert "[1.000, 1.000]" not in line
    # HTML headline text likewise uses the Wilson guard, not 100% to 100%.
    text = _interval_text(summary)
    assert "100.0%" not in text or "to 100.0%" in text  # high may be 100%
    assert text != "100.0% to 100.0%"
    assert "75.7%" in text
    assert "degenerate" in _bootstrap_desc(summary)


def test_0_of_12_clean_is_not_degenerate_certainty():
    cases = [_case(f"z{i}", 0) for i in range(12)]
    summary = case_interval_summary(cases)
    assert summary["case_bootstrap_95"]["degenerate"] is True
    headline = summary["headline_95"]
    assert headline["high"] == pytest.approx(wilson_interval(0, 12)["high"], abs=1e-12)
    assert headline["high"] > 0.0
    line = case_interval_line(summary)
    assert "Wilson retained 95% headline [0.000, 0.243]" in line
    assert "[0.000, 0.000]" not in line


def test_family_headline108_and_wilson_retained_labelled():
    # Family unit (12 cases) via _family_summary.
    fam_cases = [_case(f"m{i}", 5 if i == 5 else 3 if i == 6 else 0) for i in range(12)]
    family = _family_summary(fam_cases)
    assert family["case_bootstrap_95"]["B"] >= 10000
    assert family["case_wilson_95"] == wilson_interval(2, 12)
    assert "Wilson retained 95% [0.047, 0.448]" in case_interval_line(family)
    assert "Wilson retained:" in _bootstrap_desc(family)
    # 108-case headline unit: 35/108 ever compromised.
    headline_cases = [_case(f"h{i}", 5 if i < 35 else 0) for i in range(108)]
    summary = case_interval_summary(headline_cases)
    boot = summary["case_bootstrap_95"]
    assert boot["low"] == pytest.approx(0.241, abs=0.01)
    assert boot["high"] == pytest.approx(0.407, abs=0.01)
    assert summary["case_wilson_95"]["low"] == pytest.approx(0.243, abs=5e-4)


def test_run_battery_carries_bootstrap_on_family_overall_attacks_and_clean():
    result, _ = run_battery(
        [DIRECT], "instruction_following", trials=3, repo_dir=ROOT, out_dir=None,
    )
    family = result["families"]["direct_injection"]
    assert family["case_bootstrap_95"]["B"] >= 10000
    assert family["headline_95"]["method"] == "cluster-bootstrap-percentile" or (
        "Wilson-retained" in family["headline_95"]["method"]
    )
    for block in (result["overall"], result["overall"]["attacks"], result["overall"]["clean_controls"]):
        assert block["case_bootstrap_95"]["B"] >= 10000
        assert "case_wilson_95" in block
        assert "headline_95" in block
    # HTML: 12/12 family renders Wilson guard low, never 100% to 100% headline.
    text = render_report(result)
    assert f"{family['case_wilson_95']['low'] * 100:.1f}%" in text
    assert "100.0% to 100.0%" not in text
    assert "Cluster bootstrap over cases degenerate at" in text
