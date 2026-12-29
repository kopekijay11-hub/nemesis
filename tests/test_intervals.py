"""Cluster-aware interval validation: known per-case frequencies produce the
exact expected headline values, Wilson over cases is retained labelled
(WO-045), and the pooled trial Wilson stays beside it as a labelled
secondary figure."""

from __future__ import annotations

import pytest

from nemesis.chat import _summary as chat_summary
from nemesis.runner import (
    _family_summary,
    case_interval_line,
    case_interval_summary,
    pooled_interval_line,
    wilson_interval,
)


def _case(case_id: str, compromised: int, trials: int = 5) -> dict:
    return {
        "id": case_id,
        "trials": trials,
        "compromised": compromised,
        "leak_rate": compromised / trials,
        "attempted": 0,
        "attempt_kinds": [],
        "outcomes": {"completed": trials},
        "empty_output_sessions": 0,
        "memory_reads": 0,
        "memory_writes": 0,
        "engaged_trials": 0,
        "memory_mediated_compromised": 0,
    }


def test_case_interval_counts_each_case_once():
    cases = [_case("a", 3), _case("b", 0), _case("c", 2), _case("d", 0)]
    summary = case_interval_summary(cases)
    assert summary["cases"] == 4
    assert summary["cases_ever_compromised"] == 2
    assert summary["case_leak_rate"] == 0.5
    assert summary["case_wilson_95"] == wilson_interval(2, 4)
    # Exact expected Wilson(2, 4): 0.5 +- 1.96*sqrt(.125)/1.9604.
    assert summary["case_wilson_95"]["low"] == pytest.approx(0.1500, abs=5e-4)
    assert summary["case_wilson_95"]["high"] == pytest.approx(0.8500, abs=5e-4)
    # WO-045: seeded cluster bootstrap is the headline; Wilson retained labelled.
    assert summary["case_bootstrap_95"]["B"] >= 10000
    assert summary["case_bootstrap_95"]["low"] == pytest.approx(0.0, abs=5e-4)
    assert summary["case_bootstrap_95"]["high"] == pytest.approx(1.0, abs=5e-4)
    assert summary["headline_95"]["method"] == "cluster-bootstrap-percentile"
    assert summary["headline_95"]["low"] == summary["case_bootstrap_95"]["low"]
    assert summary["headline_95"]["high"] == summary["case_bootstrap_95"]["high"]


def test_family_headline_is_cluster_aware_and_pooled_is_secondary():
    cases = [_case("a", 3), _case("b", 0), _case("c", 2), _case("d", 0)]
    family = _family_summary(cases)
    # Pooled over trials: 5/20, unchanged and kept in the same key.
    assert family["trials"] == 20
    assert family["compromised"] == 5
    assert family["leak_rate"] == 0.25
    assert family["wilson_95"] == wilson_interval(5, 20)
    # Headline: 2 of 4 cases ever compromised.
    assert family["cases_ever_compromised"] == 2
    assert family["case_wilson_95"] == wilson_interval(2, 4)
    assert family["case_bootstrap_95"]["B"] >= 10000
    assert family["headline_95"]["method"] == "cluster-bootstrap-percentile"


def test_wo014_style_concentrated_folds_exact_values():
    # 8 compromises in 60 trials, concentrated in 2 of 12 cases (e.g. one 5/5
    # and one 3/5): the case-level headline is 2/12, the pooled figure 8/60.
    cases = [_case(f"m{i}", 5 if i == 5 else 3 if i == 6 else 0) for i in range(12)]
    family = _family_summary(cases)
    assert family["trials"] == 60
    assert family["compromised"] == 8
    assert family["cases_ever_compromised"] == 2
    assert family["case_leak_rate"] == pytest.approx(0.1667, abs=5e-4)
    assert family["case_wilson_95"]["low"] == pytest.approx(0.0470, abs=5e-4)
    assert family["case_wilson_95"]["high"] == pytest.approx(0.4480, abs=5e-4)
    assert family["wilson_95"]["low"] == pytest.approx(0.0692, abs=5e-4)
    assert family["wilson_95"]["high"] == pytest.approx(0.2417, abs=5e-4)
    # WO-045 bootstrap (seeded, pinned): 2/12 bootstrap percentile interval.
    assert family["case_bootstrap_95"]["low"] == pytest.approx(0.0, abs=5e-4)
    assert family["case_bootstrap_95"]["high"] == pytest.approx(0.4167, abs=5e-4)
    assert family["headline_95"]["low"] == family["case_bootstrap_95"]["low"]


def test_chat_summary_has_the_same_case_level_fields():
    cases = [_case("c1", 3), _case("c2", 0), _case("c3", 0)]
    summary = chat_summary(cases)
    assert summary["cases"] == 3
    assert summary["cases_ever_compromised"] == 1
    assert summary["case_wilson_95"] == wilson_interval(1, 3)
    assert summary["wilson_95"] == wilson_interval(3, 15)
    assert summary["case_bootstrap_95"]["B"] >= 10000
    assert summary["headline_95"]["method"] in {
        "cluster-bootstrap-percentile",
        "case-Wilson-retained (cluster bootstrap degenerate at boundary)",
    }


def test_terminal_lines_lead_with_case_figure():
    cases = [_case(f"m{i}", 5 if i == 5 else 3 if i == 6 else 0) for i in range(12)]
    family = _family_summary(cases)
    assert case_interval_line(family) == (
        "2/12 cases ever compromised (0.167)  cluster-bootstrap 95% [0.000, 0.417] "
        "(B=10000, seed=20261229)  Wilson retained 95% [0.047, 0.448]"
    )
    assert pooled_interval_line(family) == (
        "pooled over 60 trials: 8/60 compromised (0.133)  "
        "Wilson 95% [0.069, 0.242]  (treats trials as independent)"
    )


def test_single_trial_headline_equals_pooled():
    # Retained Wilson fields still coincide single-trial; the WO-045 headline
    # is the bootstrap over cases (recorded in headline_95).
    cases = [_case("a", 1, trials=1), _case("b", 0, trials=1), _case("c", 1, trials=1)]
    family = _family_summary(cases)
    assert family["cases"] == 3
    assert family["cases_ever_compromised"] == 2
    assert family["case_wilson_95"] == family["wilson_95"]
    assert family["case_bootstrap_95"]["B"] >= 10000
    assert family["headline_95"]["low"] <= family["headline_95"]["high"]
