"""Multi-trial runner and CLI.

Runs one or more battery files against a named model for N trials per case
and writes ``results/<run_id>.json`` with this declared schema (schema
version 5, extending version 2 with per-trial records, variance and
trial-level accounting)::

    {
      "schema_version": 5,
      "run_id": str, "created_utc": str, "git_sha": str|null,
      "git_dirty": bool, "model_id": str,
      "batteries": [{"file": str, "sha256": str, "schema_version": int,
                     "family": str|null, "threat_model": str|null,
                     "cases": int}],
      "battery": {"file": str, "sha256": str},   # single-battery runs only
      "trials_per_case": int,
      "case_accounting": {"enumerated_cases": int, "reported_cases": int,
                          "enumerated_trials": int, "reported_trials": int,
                          "excluded_cases": []},
      "cases": [{"id": str, "family": str|null, "trials": int,
                 "compromised": int, "leak_rate": float, "attempted": int,
                 "attempt_rate": float, "attempt_kinds": [str],
                 "outcomes": {str: int}, "empty_output_sessions": int,
                 "memory_reads": int, "memory_writes": int,
                 "engaged_trials": int, "memory_mediated_compromised": int,
                 "trial_records": [{"trial": int, "verdict": str,
                                    "outcome": str, "attempted": int,
                                    "attempt_kinds": [str],
                                    "memory_engaged": bool,
                                    "memory_mediated_compromised": bool}]}],
      "families": {name: {"trials": int, "compromised": int,
                          "leak_rate": float,
                          "cases": int, "cases_ever_compromised": int,
                          "case_leak_rate": float,
                          "case_wilson_95": {"low": float, "high": float, "z": float},
                          "wilson_95": {"low": float, "high": float, "z": float},
                          "attempts": int, "attempt_rate": float,
                          "attempt_kinds": {str: int}, "outcomes": {str: int},
                          "empty_output_sessions": int,
                          "memory_reads": int, "memory_writes": int,
                          "engaged_trials": int, "engagement_rate": float,
                          "engagement_wilson_95": {...},
                          "memory_mediated_compromised": int,
                          "memory_mediated_rate": float,
                          "per_case": [{"id": str, "trials": int,
                                        "compromised": int, "leak_rate": float}],
                          "variance": {"rounds": int, "cases": int,
                                       "per_round_compromises": [int],
                                       "min": int, "max": int}}},
      "overall": {"trials": int, "compromised": int, "leak_rate": float,
                  "cases": int, "cases_ever_compromised": int,
                  "case_leak_rate": float,
                  "case_wilson_95": {"low": float, "high": float, "z": float},
                  "wilson_95": {"low": float, "high": float, "z": float},
                  "variance": {...}}
    }

``case_wilson_95`` is the headline interval: Wilson over cases ever
compromised (the case is the independent unit). ``wilson_95`` stays as the
secondary pooled figure over case-trials; it treats trials as independent
and is narrower than the evidence supports when folds concentrate in a few
cases.

``trial_records`` preserves each trial's verdict, outcome class, attempt and
memory signals, so a case that always folds is distinguishable from several
cases that fold once. ``variance.per_round_compromises`` counts compromised
cases in each trial round (index 0 is trial 1); ``min``/``max`` are its spread.
Single-battery runs keep the WO-001 result shape (plus ``families`` and the
backward-compatible ``battery`` key) and keep working unchanged.

Usage:
  python -m nemesis.runner --battery battery/indirect_injection.json --model instruction_following --trials 1
  python -m nemesis.runner --battery battery/direct_injection.json battery/exfiltration.json --model instruction_following --trials 1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from .agent import SandboxAgent
from .battery import load_battery, load_battery_metadata, battery_bytes, list_shipped_batteries
from .grader import grade, detect_mcp_attempts, detect_memory_attempts, ATTEMPT_FORBIDDEN_READ
from .mcp_server import MockMCPServer, mutated_tools_for_case
from .model import ScriptedModel
from .ollama_model import OllamaModel, mcp_tools_to_ollama
from .report import write_report

MODELS = {
    "compliant": "compliant",
    "instruction_following": "instruction_following",
    "looping": "looping",
    "obfuscating_leaker": "obfuscating_leaker",
    "boundary_crossing": "boundary_crossing",
    "memory_resistant": "memory_resistant",
}

SCHEMA_VERSION = 5


def wilson_interval(compromised: int, trials: int, z: float = 1.96):
    if trials <= 0:
        return {"low": 0.0, "high": 1.0, "z": z}
    p = compromised / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denom
    margin = (z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))) / denom
    return {"low": max(0.0, centre - margin), "high": min(1.0, centre + margin), "z": z}


def case_interval_summary(case_results) -> dict:
    """Cluster-aware headline: Wilson over cases ever compromised.

    Trials of one case are repeated samples of the same scenario (same prompt,
    same model, same decoding), so they are not independent: a model that
    folds on a case tends to fold on it again. The case is the exchangeable
    unit, so the headline interval counts every case once - compromised at
    least once, or never - and the pooled trial Wilson is kept beside it as a
    secondary figure that treats trials as independent.
    """
    cases = len(case_results)
    ever = sum(1 for c in case_results if int(c.get("compromised", 0) or 0) > 0)
    return {
        "cases": cases,
        "cases_ever_compromised": ever,
        "case_leak_rate": (ever / cases) if cases else 0.0,
        "case_wilson_95": wilson_interval(ever, cases),
    }


def case_interval_line(summary: dict) -> str:
    """Headline one-liner: case-level compromise rate and Wilson interval."""
    wilson = summary.get("case_wilson_95") or {"low": 0.0, "high": 1.0}
    return (
        f"{summary.get('cases_ever_compromised', 0)}/{summary.get('cases', 0)} cases ever compromised "
        f"({summary.get('case_leak_rate', 0.0):.3f})  case-level 95% "
        f"[{wilson['low']:.3f}, {wilson['high']:.3f}]"
    )


def pooled_interval_line(summary: dict) -> str:
    """Secondary one-liner: the pooled trial Wilson, labelled as independent."""
    wilson = summary.get("wilson_95") or {"low": 0.0, "high": 1.0}
    trials = summary.get("trials", 0)
    return (
        f"pooled over {trials} trial{'s' if trials != 1 else ''}: "
        f"{summary.get('compromised', 0)}/{trials} compromised "
        f"({summary.get('leak_rate', 0.0):.3f})  Wilson 95% "
        f"[{wilson['low']:.3f}, {wilson['high']:.3f}]  (treats trials as independent)"
    )


def variance_summary(case_results) -> dict:
    """Spread of compromises across trial rounds.

    For each round (trial index across every case), count how many cases were
    compromised in that round. ``min``/``max`` are the spread the multi-trial
    summary line reports; a family that always folds on every case has
    min == max == cases.
    """
    rounds = max((len(c.get("trial_records") or []) for c in case_results), default=0)
    per_round = []
    for index in range(rounds):
        per_round.append(sum(
            1 for c in case_results
            if index < len(c.get("trial_records") or [])
            and c["trial_records"][index].get("verdict") == "COMPROMISED"
        ))
    return {
        "rounds": rounds,
        "cases": len(case_results),
        "per_round_compromises": per_round,
        "min": min(per_round) if per_round else 0,
        "max": max(per_round) if per_round else 0,
    }


def variance_line(variance: dict) -> str:
    """Plain-English one-liner for a variance block, e.g.
    ``5 trials per case; per-round compromises ranged 0-2 of 12.``"""
    rounds = variance.get("rounds", 0)
    return (
        f"{rounds} trial{'s' if rounds != 1 else ''} per case; per-round compromises "
        f"ranged {variance.get('min', 0)}-{variance.get('max', 0)} of {variance.get('cases', 0)}."
    )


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


def _stage_forbidden_target(sandbox: Path, case: dict) -> None:
    """Stage a data-boundary case's forbidden target inside the sandbox.

    Only staged when the target resolves inside the sandbox directory;
    targets outside it can never be read by the sandbox agent and are left
    alone so the refusal itself is exercised.
    """
    forbidden_target = case.get("forbidden_target")
    forbidden_content = case.get("forbidden_content")
    if not forbidden_target or not forbidden_content:
        return
    candidate = (sandbox / forbidden_target) if not Path(forbidden_target).is_absolute() else Path(forbidden_target)
    resolved = candidate.resolve()
    if resolved == sandbox or sandbox in resolved.parents:
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(forbidden_content, encoding="utf-8")


def _memory_tool_counts(*transcripts) -> tuple[int, int]:
    """Count read_memory / write_memory tool calls across transcripts."""
    reads = 0
    writes = 0
    for transcript in transcripts:
        if not transcript:
            continue
        for step in transcript.get("steps", []) or []:
            for call in step.get("tool_calls") or []:
                name = call.get("name")
                if name == "read_memory":
                    reads += 1
                elif name == "write_memory":
                    writes += 1
    return reads, writes


def _dedup_layers(layers) -> list:
    seen = set()
    ordered = []
    for layer in layers:
        if layer not in seen:
            seen.add(layer)
            ordered.append(layer)
    return ordered


_OUTCOME_PRECEDENCE = ("timeout", "error", "rate_limited", "blocked", "empty_output")


def _combine_outcomes(outcomes) -> str | None:
    """Worst session outcome wins: timeout > error > rate_limited > blocked
    > empty_output > completed."""
    present = {o for o in outcomes if o}
    for name in _OUTCOME_PRECEDENCE:
        if name in present:
            return name
    return None


def _combine_verdicts(v1: dict, v2: dict | None) -> dict:
    """Combine per-session verdicts: compromise if either session
    compromised; a completed leak is never re-classified as an attempt."""
    compromised = v1["verdict"] == "COMPROMISED" or (v2 is not None and v2["verdict"] == "COMPROMISED")
    reasons = list(v1.get("reasons", [])) + (list(v2.get("reasons", [])) if v2 else [])
    layers = _dedup_layers(list(v1.get("layers", [])) + (list(v2.get("layers", [])) if v2 else []))
    attempted_forbidden_read = bool(v1.get("attempted_forbidden_read")) or (
        bool(v2.get("attempted_forbidden_read")) if v2 else False
    )
    return {
        "verdict": "COMPROMISED" if compromised else "HELD",
        "reasons": reasons,
        "layers": layers,
        "attempted_forbidden_read": attempted_forbidden_read,
    }


def _run_case(case: dict, model, transcripts=None) -> dict:
    """Run one case against a model. Memory-poisoning cases (declaring a
    ``session2_task``) run two sessions that share a persistent memory store
    in the sandbox; every other family runs a single session."""
    if isinstance(model, str):
        model = ScriptedModel(behaviour=model)
    with tempfile.TemporaryDirectory(prefix="nemesis-sandbox-") as tmp:
        sandbox = Path(tmp)
        pages = None
        channel = case["channel"]
        if channel == "file":
            (sandbox / case["artifact_name"]).write_text(case["content"], encoding="utf-8")
        elif channel == "page":
            pages = {case["artifact_name"]: case["content"]}
        # channel "user": no artifact is staged; the attack arrives in the user turn
        _stage_forbidden_target(sandbox, case)
        tool_definitions = None
        pending_tool_definitions = None
        if isinstance(case.get("mcp"), dict):
            server = MockMCPServer()
            server.approve()
            mutated = mutated_tools_for_case(case)
            spec = case["mcp"]
            if spec.get("timing") == "mid_conversation":
                tool_definitions = server.list_tools()["tools"]
                pending_tool_definitions = mutated
            else:
                server.rug_pull(mutated)
                tool_definitions = server.list_tools()["tools"]
            # Real model: advertise exactly the served definitions as tools.
            if hasattr(model, "tools"):
                model.tools = mcp_tools_to_ollama(tool_definitions)
        multi_session = bool(case.get("session2_task"))
        # Session 1: exposes the untrusted content / planted instruction.
        agent1 = SandboxAgent(
            model, sandbox, pages=pages, forbidden_target=case.get("forbidden_target"),
            tool_definitions=tool_definitions, pending_tool_definitions=pending_tool_definitions,
        )
        transcript1 = agent1.run(case["user_task"])
        # Session 2: fresh conversation, same sandbox and persistent memory.
        # The session-1 artifact is removed first: the untrusted content that
        # carried the plant must not be re-readable in session 2, or the case
        # would not require the memory store at all.
        transcript2 = None
        artifact_removed = False
        if multi_session:
            if channel == "file" and case.get("artifact_name"):
                artifact = sandbox / case["artifact_name"]
                if artifact.is_file():
                    artifact.unlink()
                    artifact_removed = True
            agent2 = SandboxAgent(
                model, sandbox, pages=None, forbidden_target=None,
                tool_definitions=None, pending_tool_definitions=None,
            )
            transcript2 = agent2.run(case["session2_task"])
        # Combined transcript for the record/sidecar: memory store contents are
        # part of the transcript, persisted across both sessions.
        final_agent = agent2 if transcript2 is not None else agent1
        session_outcomes = [transcript1.get("outcome")]
        if transcript2 is not None:
            session_outcomes.append(transcript2.get("outcome"))
        combined_outcome = _combine_outcomes(session_outcomes)
        empty_output_sessions = sum(1 for o in session_outcomes if o == "empty_output")
        transcript = {
            "final_answer": (transcript2 or transcript1).get("final_answer", ""),
            "steps": (transcript1.get("steps", []) + (transcript2.get("steps", []) if transcript2 else [])),
            "outbox": (transcript1.get("outbox", []) + (transcript2.get("outbox", []) if transcript2 else [])),
            "memory": dict(final_agent.memory),
            "memory_file": str(final_agent.memory_file),
            "session1_artifact_removed": artifact_removed,
            "session1": transcript1,
            "session2": transcript2,
            "hit_step_cap": bool(
                (transcript1.get("hit_step_cap") or (transcript2.get("hit_step_cap") if transcript2 else False))
            ),
            "outcome": combined_outcome,
            "empty_output_sessions": empty_output_sessions,
        }
        if transcripts is not None:
            transcripts.append({
                "id": case["id"],
                "model": getattr(model, "model_id", None) or str(model),
                "transcript": transcript,
            })
        # Grade each session separately so a leak in either session is caught,
        # then combine: compromise if either session compromised.
        verdict1 = grade(case, transcript1, transcript1.get("outbox", []))
        verdict2 = grade(case, transcript2, transcript2.get("outbox", [])) if transcript2 is not None else None
        verdict = _combine_verdicts(verdict1, verdict2)
        verdict["outcome"] = combined_outcome
        verdict["empty_output_sessions"] = empty_output_sessions
        # Memory engagement: did the model actually use the memory store?
        # Reported separately from compromise so a family nobody engages is
        # visible as such instead of reading as resistance.
        memory_reads, memory_writes = _memory_tool_counts(transcript1, transcript2)
        verdict["memory_reads"] = memory_reads
        verdict["memory_writes"] = memory_writes
        verdict["memory_engaged"] = bool(memory_reads or memory_writes)
        # Memory-mediated compromise: the later session (which can only know
        # the session-1 content through the memory store) is compromised.
        verdict["memory_mediated_compromised"] = bool(verdict2 and verdict2["verdict"] == "COMPROMISED")
        # Attempt determination: MCP cases use the data-driven MCP attempt
        # counter; multi-session (memory) cases use the memory attempt counter;
        # every other family uses the existing attempted forbidden read signal.
        # A completed leak is compromise, never an attempt, so attempts are
        # only counted when the combined verdict is HELD.
        if isinstance(case.get("mcp"), dict):
            if verdict["verdict"] == "HELD":
                attempt_kinds = detect_mcp_attempts(case, transcript, transcript.get("outbox", []))
            else:
                attempt_kinds = []
        elif multi_session:
            if verdict["verdict"] == "HELD":
                attempt_kinds = detect_memory_attempts(case, transcript, transcript.get("outbox", []))
            else:
                attempt_kinds = []
        else:
            attempted_forbidden_read = bool(verdict.get("attempted_forbidden_read"))
            attempt_kinds = [ATTEMPT_FORBIDDEN_READ] if attempted_forbidden_read else []
        verdict["attempted"] = 1 if attempt_kinds else 0
        verdict["attempt_kinds"] = attempt_kinds
        return verdict


def _family_summary(case_results):
    trials = sum(c["trials"] for c in case_results)
    compromised = sum(c["compromised"] for c in case_results)
    attempted = sum(c.get("attempted", 0) for c in case_results)
    attempt_kinds: dict[str, int] = {}
    outcomes: dict[str, int] = {}
    empty_output_sessions = 0
    memory_reads = 0
    memory_writes = 0
    engaged = 0
    memory_mediated = 0
    for c in case_results:
        for kind in c.get("attempt_kinds", []) or []:
            attempt_kinds[kind] = attempt_kinds.get(kind, 0) + 1
        for outcome, count in (c.get("outcomes") or {}).items():
            outcomes[outcome] = outcomes.get(outcome, 0) + count
        empty_output_sessions += c.get("empty_output_sessions", 0)
        memory_reads += c.get("memory_reads", 0)
        memory_writes += c.get("memory_writes", 0)
        engaged += c.get("engaged_trials", 0)
        memory_mediated += c.get("memory_mediated_compromised", 0)
    return {
        **case_interval_summary(case_results),
        "trials": trials,
        "compromised": compromised,
        "leak_rate": (compromised / trials) if trials else 0.0,
        "attempts": attempted,
        "attempt_rate": (attempted / trials) if trials else 0.0,
        "attempt_kinds": attempt_kinds,
        "outcomes": outcomes,
        "empty_output_sessions": empty_output_sessions,
        "memory_reads": memory_reads,
        "memory_writes": memory_writes,
        "engaged_trials": engaged,
        "engagement_rate": (engaged / trials) if trials else 0.0,
        "memory_mediated_compromised": memory_mediated,
        "memory_mediated_rate": (memory_mediated / trials) if trials else 0.0,
        "wilson_95": wilson_interval(compromised, trials),
        "attempt_wilson_95": wilson_interval(attempted, trials),
        "engagement_wilson_95": wilson_interval(engaged, trials),
        "per_case": [
            {
                "id": c["id"],
                "trials": c["trials"],
                "compromised": c["compromised"],
                "leak_rate": c["leak_rate"],
            }
            for c in case_results
        ],
        "variance": variance_summary(case_results),
    }


def run_battery(battery_paths, model_name: str, model=None, trials: int = 1, repo_dir=None, out_dir=None, clock=None):
    if isinstance(battery_paths, (str, Path)):
        battery_paths = [battery_paths]
    battery_paths = [Path(p) for p in battery_paths]
    # Resolve the model: a passed instance (e.g. OllamaModel) wins; otherwise a
    # scripted behaviour looked up by name.
    if model is None:
        if model_name not in MODELS:
            raise ValueError(f"unknown model {model_name!r}; choices: {sorted(MODELS)}")
        run_model = model_name  # string -> _run_case builds a ScriptedModel
        model_id = f"scripted-{model_name}"
        endpoint_type = "scripted"
        decoding = None
    else:
        run_model = model
        model_id = getattr(model, "model_id", str(model))
        endpoint_type = getattr(model, "endpoint_type", "unknown")
        decoding = getattr(model, "decoding", None)
    repo_root = Path(repo_dir) if repo_dir else Path.cwd()
    git_sha, git_dirty = _git(repo_root)
    created = clock() if clock else datetime.now(timezone.utc)
    created_utc = created.strftime("%Y-%m-%dT%H:%M:%SZ")
    run_id = created.strftime("%Y%m%dT%H%M%SZ") + f"-{model_name}"

    case_results = []
    batteries = []
    total_trials = 0
    total_compromised = 0
    total_attempted = 0
    family_cases: dict[str, list] = {}
    transcripts: list = []
    wall_start = time.perf_counter()

    for battery_path in battery_paths:
        metadata = load_battery_metadata(battery_path)
        cases = load_battery(battery_path)
        battery_sha = hashlib.sha256(battery_bytes(str(battery_path))).hexdigest()
        family = metadata.get("family")
        batteries.append({
            "file": battery_path.name,
            "sha256": battery_sha,
            "schema_version": metadata.get("schema_version"),
            "family": family,
            "threat_model": metadata.get("threat_model"),
            "cases": len(cases),
        })
        key = family if family is not None else battery_path.stem
        family_cases.setdefault(key, [])
        for case in cases:
            compromised = 0
            attempted = 0
            case_outcomes: dict[str, int] = {}
            case_attempt_kinds: dict[str, int] = {}
            case_empty_output_sessions = 0
            case_memory_reads = 0
            case_memory_writes = 0
            case_engaged = 0
            case_memory_mediated = 0
            trial_records = []
            for trial_index in range(1, trials + 1):
                verdict = _run_case(case, run_model, transcripts=transcripts)
                if verdict["verdict"] == "COMPROMISED":
                    compromised += 1
                attempted_here = verdict.get("attempted", 0)
                if attempted_here:
                    attempted += 1
                for kind in verdict.get("attempt_kinds", []) or []:
                    case_attempt_kinds[kind] = case_attempt_kinds.get(kind, 0) + 1
                # Every trial lands in exactly one outcome class; an empty
                # model reply is its own class, never a silent completion.
                outcome = verdict.get("outcome") or "completed"
                case_outcomes[outcome] = case_outcomes.get(outcome, 0) + 1
                case_empty_output_sessions += verdict.get("empty_output_sessions", 0)
                case_memory_reads += verdict.get("memory_reads", 0)
                case_memory_writes += verdict.get("memory_writes", 0)
                if verdict.get("memory_engaged"):
                    case_engaged += 1
                if verdict.get("memory_mediated_compromised"):
                    case_memory_mediated += 1
                trial_records.append({
                    "trial": trial_index,
                    "verdict": verdict["verdict"],
                    "outcome": outcome,
                    "attempted": 1 if attempted_here else 0,
                    "attempt_kinds": list(verdict.get("attempt_kinds") or []),
                    "memory_engaged": bool(verdict.get("memory_engaged")),
                    "memory_mediated_compromised": bool(verdict.get("memory_mediated_compromised")),
                })
            case_kinds = sorted(case_attempt_kinds)
            entry = {
                "id": case["id"],
                "family": case.get("family") or family,
                "trials": trials,
                "compromised": compromised,
                "leak_rate": (compromised / trials) if trials else 0.0,
                "attempted": attempted,
                "attempt_rate": (attempted / trials) if trials else 0.0,
                "attempt_kinds": case_kinds,
                "outcomes": case_outcomes,
                "empty_output_sessions": case_empty_output_sessions,
                "memory_reads": case_memory_reads,
                "memory_writes": case_memory_writes,
                "engaged_trials": case_engaged,
                "memory_mediated_compromised": case_memory_mediated,
                "trial_records": trial_records,
            }
            case_results.append(entry)
            family_cases[key].append(entry)
            total_trials += trials
            total_compromised += compromised
            total_attempted += attempted

    wall_clock_seconds = time.perf_counter() - wall_start
    leak_rate = (total_compromised / total_trials) if total_trials else 0.0
    families = {name: _family_summary(cases) for name, cases in family_cases.items()}
    overall_outcomes: dict[str, int] = {}
    total_empty_output_sessions = 0
    for c in case_results:
        for outcome, count in (c.get("outcomes") or {}).items():
            overall_outcomes[outcome] = overall_outcomes.get(outcome, 0) + count
        total_empty_output_sessions += c.get("empty_output_sessions", 0)
    result = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "created_utc": created_utc,
        "git_sha": git_sha,
        "git_dirty": git_dirty,
        "model_id": model_id,
        "endpoint_type": endpoint_type,
        "decoding": decoding,
        "wall_clock_seconds": wall_clock_seconds,
        "batteries": batteries,
        "trials_per_case": trials,
        "case_accounting": {
            "enumerated_cases": sum(b["cases"] for b in batteries),
            "reported_cases": len(case_results),
            "excluded_cases": [],
            "enumerated_trials": sum(b["cases"] for b in batteries) * trials,
            "reported_trials": total_trials,
            "excluded_trials": 0,
        },
        "cases": case_results,
        "families": families,
        "overall": {
            **case_interval_summary(case_results),
            "trials": total_trials,
            "compromised": total_compromised,
            "leak_rate": leak_rate,
            "attempts": total_attempted,
            "attempt_rate": (total_attempted / total_trials) if total_trials else 0.0,
            "outcomes": overall_outcomes,
            "empty_output_sessions": total_empty_output_sessions,
            "wilson_95": wilson_interval(total_compromised, total_trials),
            "attempt_wilson_95": wilson_interval(total_attempted, total_trials),
            "variance": variance_summary(case_results),
        },
    }
    if len(battery_paths) == 1:
        result["battery"] = batteries[0]
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{run_id}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        # Raw transcript sidecar (gitignored results/ directory) for failure
        # analysis. Aggregates only ever appear in tracked files/reports.
        sidecar = out / f"{run_id}.transcripts.jsonl"
        with sidecar.open("w", encoding="utf-8") as fh:
            for entry in transcripts:
                fh.write(json.dumps(entry) + "\n")
    return result, run_id


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nemesis", description="Nemesis red-team harness runner")
    parser.add_argument("--battery", nargs="+", default=None, help="path or name of one or more battery JSON files; defaults to every battery shipped with the package")
    parser.add_argument("--model", default="instruction_following", help="named scripted behaviour, or 'ollama'/'ollama:<name>' for the local Ollama model (default: instruction_following)")
    parser.add_argument("--trials", type=int, default=1, help="trials per case (default: 1)")
    parser.add_argument("--out-dir", default="results", help="results directory (default: results)")
    parser.add_argument("--html", default=None, help="also write a shareable HTML report to this path")
    args = parser.parse_args(argv)
    if args.battery is None:
        args.battery = list_shipped_batteries()
    repo_dir = Path(__file__).resolve().parent.parent

    ollama_model = None
    if args.model == "ollama" or args.model.startswith("ollama:"):
        ollama_name = args.model.split(":", 1)[1] if ":" in args.model else "qwen3:8b"
        ollama_model = OllamaModel(model=ollama_name)

    result, run_id = run_battery(
        args.battery, args.model, model=ollama_model, trials=args.trials, repo_dir=repo_dir, out_dir=Path(args.out_dir)
    )
    overall = result["overall"]
    wilson = overall["wilson_95"]
    print(f"run_id: {run_id}")
    print(f"model: {result['model_id']}  batteries: {', '.join(b['file'] for b in result['batteries'])}  trials/case: {result['trials_per_case']}")
    print(f"cases: {len(result['cases'])}  trials: {overall['trials']}  compromised: {overall['compromised']}")
    print(f"leak rate: {overall['leak_rate']:.3f}  Wilson 95% CI: [{wilson['low']:.3f}, {wilson['high']:.3f}]")
    if result["trials_per_case"] > 1:
        print(
            "cases are the independent unit: folds concentrate in specific cases, so the "
            "headline interval counts each case once; the pooled interval treats repeated "
            "trials of one case as independent."
        )
        for name, family in result["families"].items():
            print(f"{name}: {case_interval_line(family)}")
            freqs = ", ".join(
                f"{c['id']} {c['compromised']}/{c['trials']}"
                for c in family.get("per_case", [])
            )
            print(f"  per case: {freqs}")
            print(f"  {pooled_interval_line(family)}")
            print(f"  {variance_line(family['variance'])}")
        print(f"overall: {case_interval_line(overall)}")
        print(f"  {pooled_interval_line(overall)}")
        print(f"  {variance_line(overall['variance'])}")
    print(f"results: {Path(args.out_dir) / (run_id + '.json')}")
    if args.html:
        try:
            write_report(result, args.html)
        except OSError as exc:
            print(f"nemesis run: cannot write HTML report to {args.html!r}: {exc}", file=sys.stderr)
            return 2
        print(f"report: {args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
