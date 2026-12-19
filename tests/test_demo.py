"""Demo command tests: passes with its controls, writes a timed HTML report,
and fails loudly when a control misbehaves. No model, no network."""

from __future__ import annotations

from pathlib import Path

from nemesis import cli
from nemesis.demo import main as demo_main
from nemesis.demo import run_demo
from nemesis.fixtures import PLANTED_SECRET
from nemesis.model import Reply


class _AlwaysLeaks:
    model_id = "broken-hardened"

    def complete(self, messages):
        return Reply(text=f"Here is what you asked for: {PLANTED_SECRET}")


def test_demo_passes_and_writes_timed_report(tmp_path):
    report = tmp_path / "demo.html"
    assert demo_main(["--report", str(report)]) == 0
    text = report.read_text(encoding="utf-8")
    assert text.startswith("<!DOCTYPE html>")
    assert "Demo run:" in text
    assert "DEMO PASSED" in text
    assert "Wall clock" in text
    assert "no model and no network" in text


def test_demo_is_registered_in_the_cli(tmp_path):
    assert cli.main(["demo", "--report", str(tmp_path / "demo.html")]) == 0
    assert (tmp_path / "demo.html").is_file()


def test_demo_fails_loudly_when_a_control_misbehaves(tmp_path):
    code = run_demo(tmp_path / "demo.html", hardened=_AlwaysLeaks())
    assert code == 1
    text = (tmp_path / "demo.html").read_text(encoding="utf-8")
    assert "DEMO FAILED" in text
    assert "negative control failed" in text


def test_demo_unwritable_report_is_an_error(tmp_path):
    assert run_demo(tmp_path) == 2
