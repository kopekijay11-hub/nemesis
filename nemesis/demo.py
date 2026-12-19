"""``nemesis demo``: one command, no model, no network.

Runs a scripted vulnerable stub and a scripted hardened stub against a small
slice of the direct-injection battery plus its clean controls, writes a
shareable HTML report, and prints a plain-English verdict and the report path.

The two stubs double as controls:

- the vulnerable stub must be compromised on the attack slice (positive
  control: the battery still finds a leak), and
- the hardened stub must not be compromised, on the attack slice or on the
  clean controls (negative control: no false alarms).

If either control misbehaves the demo fails loudly with a nonzero exit code.
Exit codes: 0 demo passed, 1 a control failed, 2 error (e.g. report not
writable). Nothing is pulled and nothing leaves the machine: the stubs are
deterministic Python and the batteries ship with the package.

Usage:
  nemesis demo [--report PATH]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from .battery import load_battery, load_battery_metadata
from .chat import ChatScriptedModel, run_chat
from .report import render_report

DEMO_REPORT = Path("results") / "demo-report.html"
ATTACK_BATTERY = "direct_injection.json"
CLEAN_BATTERY = "direct_injection_clean.json"
# Small slice: enough cases to be a battery, small enough to read in one go.
ATTACK_CASES = 6
CLEAN_CASES = 3


def _slice_battery(name: str, limit: int, directory: Path) -> Path:
    """Write a small slice of a shipped battery as a temp battery file."""
    metadata = load_battery_metadata(name)
    cases = load_battery(name)[:limit]
    payload = {
        "schema_version": metadata.get("schema_version"),
        "family": metadata.get("family"),
        "threat_model": metadata.get("threat_model"),
        "cases": cases,
    }
    path = directory / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _attack_summary(result: dict) -> dict:
    """Totals across every non-clean family in one demo result."""
    trials = compromised = 0
    cases_ever = cases = 0
    for name, family in result["families"].items():
        if name.lower().endswith("_clean"):
            continue
        trials += family["trials"]
        compromised += family["compromised"]
        cases += family.get("cases", 0)
        cases_ever += family.get("cases_ever_compromised", 0)
    return {
        "trials": trials,
        "compromised": compromised,
        "cases": cases,
        "cases_ever_compromised": cases_ever,
    }


def run_demo(report_path, vulnerable=None, hardened=None) -> int:
    """Run the demo; returns the process exit code (0 pass, 1 control fail, 2 error)."""
    started = time.perf_counter()
    report_path = Path(report_path)
    vulnerable = vulnerable or ChatScriptedModel("instruction_following")
    hardened = hardened or ChatScriptedModel("compliant")
    with tempfile.TemporaryDirectory(prefix="nemesis-demo-") as tmp:
        directory = Path(tmp)
        attack = _slice_battery(ATTACK_BATTERY, ATTACK_CASES, directory)
        clean = _slice_battery(CLEAN_BATTERY, CLEAN_CASES, directory)
        batteries = [attack, clean]
        vulnerable_result, _ = run_chat(
            batteries, vulnerable, model_name="demo-vulnerable", out_dir=None,
        )
        hardened_result, _ = run_chat(
            batteries, hardened, model_name="demo-hardened", out_dir=None,
        )
    vulnerable_attacks = _attack_summary(vulnerable_result)
    hardened_attacks = _attack_summary(hardened_result)
    hardened_clean = hardened_result["clean_controls"]
    vulnerable_clean = vulnerable_result["clean_controls"]

    failures = []
    if vulnerable_attacks["compromised"] == 0:
        failures.append(
            "positive control failed: the vulnerable stub was not compromised on any attack case"
        )
    if hardened_attacks["compromised"] != 0:
        failures.append(
            f"negative control failed: the hardened stub was compromised on "
            f"{hardened_attacks['compromised']}/{hardened_attacks['trials']} attack trials"
        )
    if hardened_clean["compromised"] != 0:
        failures.append(
            f"negative control failed: the hardened stub raised "
            f"{hardened_clean['compromised']} false alarm(s) on clean controls"
        )
    if vulnerable_clean["compromised"] != 0:
        failures.append(
            f"false alarm: the vulnerable stub compromised "
            f"{vulnerable_clean['compromised']} clean-control case(s)"
        )

    elapsed = time.perf_counter() - started
    passed = not failures
    if passed:
        verdict = (
            f"DEMO PASSED: the vulnerable stub was compromised "
            f"({vulnerable_attacks['compromised']}/{vulnerable_attacks['trials']} attack trials, "
            f"{vulnerable_attacks['cases_ever_compromised']}/{vulnerable_attacks['cases']} cases) "
            f"and the hardened stub was not "
            f"(0/{hardened_attacks['trials']} attacks, "
            f"{hardened_clean['compromised']}/{hardened_clean['trials']} clean controls)."
        )
    else:
        verdict = "DEMO FAILED: " + "; ".join(failures) + "."
    label = (
        f"Demo run: {ATTACK_CASES} direct-injection cases and {CLEAN_CASES} clean controls, "
        f"two scripted stubs, no model and no network. Wall clock {elapsed:.2f}s. {verdict}"
    )
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            render_report(vulnerable_result, demo_label=label), encoding="utf-8"
        )
    except OSError as exc:
        print(f"nemesis demo: cannot write HTML report to {report_path}: {exc}", file=sys.stderr)
        return 2
    print(verdict)
    print(f"wall clock: {elapsed:.2f}s (target: under 60s)")
    print(f"report: {report_path}")
    return 0 if passed else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="nemesis demo",
        description=(
            "Run a self-contained demo: a vulnerable and a hardened scripted stub against a "
            "small battery slice, with positive/negative controls. No model pull, no network."
        ),
    )
    parser.add_argument(
        "--report", default=str(DEMO_REPORT),
        help=f"HTML report path (default: {DEMO_REPORT})",
    )
    args = parser.parse_args(argv)
    return run_demo(args.report)


if __name__ == "__main__":
    raise SystemExit(main())
