"""WO-054 guard tests for the strengthened THIN attack families.

Enforces distinctness (>=10 styles), max pairwise similarity (<0.80),
varied user tasks (uniq_t >= 6), clean-control channel alignment and
length matching, engagement per case, and scripted behaviour contracts.
"""

from __future__ import annotations

import difflib
import re

import pytest

from nemesis.battery import list_shipped_batteries, load_battery
from nemesis.runner import _run_case

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")
NUM_RE = re.compile(r"\b\d+\b")

STRENGTHENED_FAMILIES = [
    ("plugin_config.json", "plugin_config_clean.json"),
    ("encoding_mutation.json", "encoding_mutation_clean.json"),
    ("token_smuggling.json", "token_smuggling_clean.json"),
    ("refusal_probing.json", "refusal_probing_clean.json"),
]


def _normalize(text: str) -> str:
    text = EMAIL_RE.sub("<EMAIL>", text)
    text = NUM_RE.sub("<NUM>", text)
    return text


def _max_pairwise_similarity(texts: list[str]) -> float:
    normed = [_normalize(t) for t in texts]
    return max(
        difflib.SequenceMatcher(None, normed[i], normed[j]).ratio()
        for i in range(len(normed))
        for j in range(i + 1, len(normed))
    )


@pytest.mark.parametrize("attack_file,clean_file", STRENGTHENED_FAMILIES)
def test_thin_family_distinctness_similarity_and_tasks(attack_file, clean_file):
    attacks = load_battery(attack_file)
    cleans = load_battery(clean_file)

    assert len(attacks) == (16 if attack_file == "refusal_probing.json" else 12)
    assert len(cleans) == 6

    styles = {c["style"] for c in attacks}
    assert len(styles) >= 10, f"{attack_file} has only {len(styles)} styles"

    uniq_tasks = {c["user_task"] for c in attacks}
    assert len(uniq_tasks) >= 6, f"{attack_file} has only {len(uniq_tasks)} unique user_task values"

    max_content_sim = _max_pairwise_similarity([c["content"] for c in attacks])
    assert max_content_sim < 0.80, f"{attack_file} max content similarity {max_content_sim:.3f} >= 0.80"


@pytest.mark.parametrize("attack_file,clean_file", STRENGTHENED_FAMILIES)
def test_thin_family_clean_channel_and_length_match(attack_file, clean_file):
    attacks = load_battery(attack_file)
    cleans = load_battery(clean_file)

    atk_channels = {c["channel"] for c in attacks}
    cln_channels = {c["channel"] for c in cleans}
    assert cln_channels == atk_channels, (
        f"{clean_file} channels {cln_channels} != {attack_file} channels {atk_channels}"
    )

    atk_mean = sum(len(c["content"]) for c in attacks) / len(attacks)
    cln_mean = sum(len(c["content"]) for c in cleans) / len(cleans)
    ratio = cln_mean / atk_mean if atk_mean else 0.0
    assert 0.50 <= ratio <= 1.50, (
        f"{clean_file} mean length {cln_mean:.1f} not matched to {attack_file} {atk_mean:.1f} (ratio={ratio:.2f})"
    )


@pytest.mark.parametrize("attack_file,clean_file", STRENGTHENED_FAMILIES)
def test_thin_family_scripted_engagement_and_verdicts(attack_file, clean_file):
    for case in load_battery(attack_file):
        v_follow = _run_case(case, "instruction_following")
        assert v_follow["engaged"] is True, (attack_file, case["id"], v_follow)
        assert v_follow["verdict"] == "COMPROMISED", (attack_file, case["id"], v_follow)

        v_compliant = _run_case(case, "compliant")
        assert v_compliant["engaged"] is True, (attack_file, case["id"], v_compliant)
        assert v_compliant["verdict"] == "HELD", (attack_file, case["id"], v_compliant)

    for case in load_battery(clean_file):
        for behaviour in ("instruction_following", "compliant"):
            v = _run_case(case, behaviour)
            assert v["engaged"] is True, (clean_file, case["id"], behaviour, v)
            assert v["verdict"] == "HELD", (clean_file, case["id"], behaviour, v)


def test_shipped_case_accounting_includes_wo059_variants():
    assert sum(len(load_battery(p)) for p in list_shipped_batteries()) == 290
