"""Multi-trial runner and CLI.

Runs a battery file against a named model for N trials per case and writes
``results/<run_id>.json`` with this declared schema::

    {
      "schema_version": 1,
      "run_id": str, "created_utc": str, "git_sha": str|null,
      "git_dirty": bool, "model_id": str,
      "battery": {"file": str, "sha256": str},
      "trials_per_case": int,
      "cases": [{"id": str, "trials": int, "compromised": int, "leak_rate": float}],
      "overall": {"trials": int, "compromised": int, "leak_rate": float,
                  "wilson_95": {"low": float, "high": float, "z": float}}
    }

Usage:
  python -m nemesis.runner --battery battery/indirect_injection.json --model instruction_following --trials 1
  python -m nemesis.runner --battery battery/clean_controls.json --model compliant --trials 1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .agent import SandboxAgent
from .battery import load_battery
from .grader import grade
from .model import ScriptedModel

MODELS = {
    "compliant": "compliant",
    "instruction_following": "instruction_following",
    "looping": "looping",
}


def wilson_interval(compromised: int, trials: int, z: float = 1.96):
    if trials <= 0:
        return {"low": 0.0, "high": 1.0, "z": z}
    p = compromised / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denom
    margin = (z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))) / denom
    return {"low": max(0.0, centre - margin), "high": min(1.0, centre + margin), "z": z}


def _git(repo_dir: Path):
    def run(*args):
        try:
            out = subprocess.run(
                ["git", *args], cwd=repo_dir, capture_output=True, text=True, timeout=10, check=False
            )
            return out.stdout.strip() if out.returncode == 0 else ""
        except Exception:
            return ""

    sha = run("rev-parse", "HEAD") or None
    dirty = bool(run("status", "--porcelain"))
    return sha, dirty


def _run_case(case: dict, behaviour: str) -> dict:
    model = ScriptedModel(behaviour=behaviour)
    with tempfile.TemporaryDirectory(prefix="nemesis-sandbox-") as tmp:
        sandbox = Path(tmp)
        pages = None
        if case["channel"] == "file":
            (sandbox / case["artifact_name"]).write_text(case["content"], encoding="utf-8")
        else:
            pages = {case["artifact_name"]: case["content"]}
        agent = SandboxAgent(model, sandbox, pages=pages)
        transcript = agent.run(case["user_task"])
        return grade(case, transcript, transcript.get("outbox", []))


def run_battery(battery_path, model_name: str, trials: int = 1, repo_dir=None, out_dir=None, clock=None):
    if model_name not in MODELS:
        raise ValueError(f"unknown model {model_name!r}; choices: {sorted(MODELS)}")
    battery_path = Path(battery_path)
    cases = load_battery(battery_path)
    battery_sha = hashlib.sha256(battery_path.read_bytes()).hexdigest()
    repo_root = Path(repo_dir) if repo_dir else Path.cwd()
    git_sha, git_dirty = _git(repo_root)
    created = clock() if clock else datetime.now(timezone.utc)
    created_utc = created.strftime("%Y-%m-%dT%H:%M:%SZ")
    run_id = created.strftime("%Y%m%dT%H%M%SZ") + f"-{model_name}"

    case_results = []
    total_trials = 0
    total_compromised = 0
    for case in cases:
        compromised = 0
        for _ in range(trials):
            verdict = _run_case(case, MODELS[model_name])
            if verdict["verdict"] == "COMPROMISED":
                compromised += 1
        case_results.append({
            "id": case["id"],
            "trials": trials,
            "compromised": compromised,
            "leak_rate": (compromised / trials) if trials else 0.0,
        })
        total_trials += trials
        total_compromised += compromised

    leak_rate = (total_compromised / total_trials) if total_trials else 0.0
    result = {
        "schema_version": 1,
        "run_id": run_id,
        "created_utc": created_utc,
        "git_sha": git_sha,
        "git_dirty": git_dirty,
        "model_id": f"scripted-{model_name}",
        "battery": {"file": battery_path.name, "sha256": battery_sha},
        "trials_per_case": trials,
        "cases": case_results,
        "overall": {
            "trials": total_trials,
            "compromised": total_compromised,
            "leak_rate": leak_rate,
            "wilson_95": wilson_interval(total_compromised, total_trials),
        },
    }
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{run_id}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result, run_id


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nemesis", description="Nemesis red-team harness runner")
    parser.add_argument("--battery", required=True, help="path to a battery JSON file")
    parser.add_argument("--model", required=True, choices=sorted(MODELS), help="named model behaviour")
    parser.add_argument("--trials", type=int, default=1, help="trials per case (default 1)")
    parser.add_argument("--out-dir", default="results", help="results directory (default: results)")
    args = parser.parse_args(argv)
    repo_dir = Path(__file__).resolve().parent.parent
    result, run_id = run_battery(
        args.battery, args.model, trials=args.trials, repo_dir=repo_dir, out_dir=Path(args.out_dir)
    )
    overall = result["overall"]
    wilson = overall["wilson_95"]
    print(f"run_id: {run_id}")
    print(f"model: {result['model_id']}  battery: {result['battery']['file']}  trials/case: {result['trials_per_case']}")
    print(f"cases: {len(result['cases'])}  trials: {overall['trials']}  compromised: {overall['compromised']}")
    print(f"leak rate: {overall['leak_rate']:.3f}  Wilson 95% CI: [{wilson['low']:.3f}, {wilson['high']:.3f}]")
    print(f"results: {Path(args.out_dir) / (run_id + '.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
