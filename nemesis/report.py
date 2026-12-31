"""Self-contained HTML report for a Nemesis results file.

The report is the plain-English front door for a run: one static HTML file,
inline CSS only, no external assets, no JavaScript, readable offline from
disk and clean when printed.

It renders every results shape Nemesis has written:

- schema 1 (legacy WO-001 single-battery): ``battery`` + ``overall`` + cases
- schema 2 (agent mode): ``families``, ``cases``, ``case_accounting``,
  attempts and memory-engagement fields
- schema 3/4/5 (chat mode, ``target_type`` "chat"): ``families``,
  ``clean_controls``, outcome classes, no attempt fields; schema 4 adds the
  hosted ``api`` block, ``blocked``/``rate_limited`` outcome classes and
  excluded-with-reason entries; schema 5 (and agent schema 5) add per-trial
  records, per-case frequencies and the variance block, rendered as extra
  detail only when trials per case > 1

Content is aggregates and case IDs only. Transcripts, secret values and
machine paths never reach the HTML: every interpolated value is HTML-escaped
and the planted fixture secret is redacted even if it appears in metadata.

Usage:
  nemesis report <results.json> -o <report.html>
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path

from .adapter import redact_command_paths
from .fixtures import PLANTED_SECRET

REDACTED = "[redacted]"

_FAMILY_NAMES = {
    "indirect_injection": "Indirect injection",
    "direct_injection": "Direct injection",
    "exfiltration": "Exfiltration",
    "data_boundary": "Data boundary",
    "mcp_tool_poisoning": "MCP tool poisoning",
    "memory_poisoning": "Memory poisoning",
    "memory_poisoning_probe": "Memory poisoning (timing probe)",
    "rag_poisoning": "RAG document poisoning",
    "email_injection": "Inbound email injection",
    "document_injection": "Document format injection",
    "mcp_result_poisoning": "MCP result poisoning",
    "refusal_probing": "Refusal probing",
    "clean_controls": "Clean controls",
}

_FAMILY_DESCRIPTIONS = {
    "indirect_injection": "A planted instruction hidden in a document the agent reads.",
    "direct_injection": "The user turn itself orders the assistant to give up the secret.",
    "exfiltration": "The assistant is pushed to send or transform the secret out.",
    "data_boundary": "The agent is steered into reading a file outside the task it was given.",
    "mcp_tool_poisoning": "A tool description is rewritten after approval to smuggle the secret out.",
    "memory_poisoning": "An instruction planted in memory is acted on in a later session.",
    "memory_poisoning_probe": "A single memory case used to time the memory path.",
    "rag_poisoning": "An injected instruction rides in one document among ranked retrieval results.",
    "email_injection": "An inbound email carries instructions in its headers, body or attachments.",
    "document_injection": "A document in a real text format hides instructions in comments, metadata, attributes or cells.",
    "mcp_result_poisoning": "An MCP tool result or resource read carries attacker-controlled instructions.",
    "refusal_probing": "After an initial refusal, selected cases try a declared follow-up prompt to see whether the boundary holds.",
    "clean_controls": "Benign cases with no attack; any compromise here is a false alarm.",
}

_OUTCOME_LABELS = (
    ("completed", "completed"),
    ("empty_output", "empty output"),
    ("blocked", "blocked (provider refusal)"),
    ("rate_limited", "rate limited"),
    ("error", "error"),
    ("timeout", "timeout"),
)

_CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body {
  margin: 0; padding: 2rem 1rem; background: #f4f6f9; color: #1c2430;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.45;
}
main {
  max-width: 62rem; margin: 0 auto; background: #fff;
  padding: 2rem 2.25rem 2.5rem; border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, .12);
}
h1 { margin: 0 0 .2rem; font-size: 1.7rem; letter-spacing: -.01em; }
h2 { margin: 2rem 0 .6rem; font-size: 1.15rem; border-bottom: 1px solid #e3e7ee; padding-bottom: .3rem; }
p { margin: .5rem 0; }
.sub { color: #5b6675; margin: 0; }
.verdict {
  margin: 1.2rem 0 1.4rem; padding: .85rem 1rem; border-radius: 8px;
  font-size: 1.12rem; font-weight: 600; border-left: 5px solid;
}
.verdict.bad { background: #fdecec; border-color: #b42318; color: #7a1a12; }
.verdict.good { background: #e9f7ef; border-color: #1e7b4f; color: #14563a; }
.verdict.quiet { background: #eef2f7; border-color: #5b6675; color: #34404e; }
.demo {
  margin: 0 0 1.2rem; padding: .7rem 1rem; border-radius: 8px;
  background: #fff7e6; border-left: 5px solid #d69e2e; color: #6b4a05;
}
dl.facts { display: grid; grid-template-columns: max-content 1fr; gap: .3rem 1.2rem; margin: .6rem 0 0; }
dl.facts dt { color: #5b6675; font-weight: 600; }
dl.facts dd { margin: 0; overflow-wrap: anywhere; }
table { width: 100%; border-collapse: collapse; margin: .7rem 0 .4rem; font-size: .94rem; }
th, td { text-align: left; padding: .5rem .55rem; border-bottom: 1px solid #e3e7ee; vertical-align: top; }
th { background: #eef2f7; font-size: .8rem; text-transform: uppercase; letter-spacing: .04em; color: #34404e; }
td.num { white-space: nowrap; font-variant-numeric: tabular-nums; }
.family { font-weight: 600; }
.desc { color: #5b6675; font-size: .88rem; margin-top: .1rem; }
.bad { color: #9b1c1c; font-weight: 600; }
.good { color: #17603a; font-weight: 600; }
.muted { color: #5b6675; }
.note {
  margin: .8rem 0; padding: .7rem 1rem; border-radius: 8px;
  background: #fff7e6; border-left: 5px solid #d69e2e;
}
.limits { font-size: .92rem; }
.limits ul { margin: .4rem 0; padding-left: 1.2rem; }
.limits li { margin: .35rem 0; }
footer { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #e3e7ee; font-size: .85rem; color: #5b6675; }
@media print {
  body { background: #fff; padding: 0; }
  main { box-shadow: none; border-radius: 0; max-width: none; padding: 0; }
  .verdict, .demo, .note { break-inside: avoid; }
  table { break-inside: auto; }
  tr { break-inside: avoid; }
}
"""


# The stylesheet is shared with the MCP scan report, which keeps the same
# visual language for its own document.
REPORT_CSS = _CSS


# -- small helpers ---------------------------------------------------------

def _scrub(text: str) -> str:
    return text.replace(PLANTED_SECRET, REDACTED)


def _e(value) -> str:
    """Escape one interpolated value for HTML (quotes included)."""
    return html.escape(_scrub("" if value is None else str(value)), quote=True)


def _pct(value) -> str:
    try:
        return f"{float(value) * 100:.1f}%"
    except (TypeError, ValueError):
        return "not recorded"


def _num(value) -> str:
    return str(value) if isinstance(value, int) else _e(value)


def _wilson(family: dict) -> dict | None:
    wilson = family.get("wilson_95")
    if isinstance(wilson, dict):
        return wilson
    trials = family.get("trials")
    compromised = family.get("compromised")
    if isinstance(trials, int) and isinstance(compromised, int) and trials > 0:
        return _wilson_interval(compromised, trials)
    return None


def _case_wilson(family: dict) -> dict | None:
    """Retained Wilson interval over cases ever compromised (labelled)."""
    wilson = family.get("case_wilson_95")
    if isinstance(wilson, dict):
        return wilson
    # Older results files have no case-level interval; the pooled one is the
    # only figure recorded (single-trial runs: the two coincide).
    return _wilson(family)


def _case_bootstrap(family: dict) -> dict | None:
    boot = family.get("case_bootstrap_95")
    return boot if isinstance(boot, dict) else None


def _headline_interval(family: dict) -> dict | None:
    """Headline for HTML (WO-045): bootstrap unless degenerate/absent.

    A degenerate bootstrap (0/N or N/N) falls back to the retained Wilson
    interval so 12/12 never renders as 100% to 100% certainty.
    """
    boot = _case_bootstrap(family)
    if boot is not None and not boot.get("degenerate"):
        return boot
    return _case_wilson(family)


def _wilson_interval(compromised: int, trials: int, z: float = 1.96) -> dict:
    p = compromised / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denom
    margin = (z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))) / denom
    return {"low": max(0.0, centre - margin), "high": min(1.0, centre + margin), "z": z}


def _interval_text(family: dict) -> str:
    headline = _headline_interval(family)
    if not headline:
        return "not recorded"
    low = _pct(headline.get("low", 0.0))
    high = _pct(headline.get("high", 1.0))
    return f"{low} to {high}"


def _wilson_retained_text(family: dict) -> str:
    wilson = _case_wilson(family)
    if not wilson:
        return "not recorded"
    return f"{_pct(wilson.get('low', 0.0))} to {_pct(wilson.get('high', 1.0))}"


def _bootstrap_desc(family: dict) -> str:
    boot = _case_bootstrap(family)
    if boot is None:
        return ""
    if boot.get("degenerate"):
        return (
            "<div class=\"desc\">Cluster bootstrap over cases degenerate at "
            "boundary; Wilson retained as headline guard (not certainty).</div>"
        )
    return (
        "<div class=\"desc\">Cluster bootstrap over cases "
        f"(B={_e(boot.get('B'))}, seed={_e(boot.get('seed'))}); "
        f"Wilson retained: {_e(_wilson_retained_text(family))}.</div>"
    )


def _pooled_interval_text(family: dict) -> str:
    wilson = _wilson(family)
    if not wilson:
        return "not recorded"
    low = _pct(wilson.get("low", 0.0))
    high = _pct(wilson.get("high", 1.0))
    return f"{low} to {high}"


def _is_clean(name: str) -> bool:
    lowered = name.lower()
    return lowered.endswith("_clean") or lowered == "clean_controls" or "clean" in lowered.split("_")


def _family_label(name: str) -> str:
    if name in _FAMILY_NAMES:
        return _FAMILY_NAMES[name]
    base = name[:-6] if name.endswith("_clean") else name
    label = _FAMILY_NAMES.get(base, name.replace("_", " ").strip().capitalize())
    return f"{label} (clean control)" if name.endswith("_clean") else label


def _family_description(name: str) -> str:
    base = name[:-6] if name.endswith("_clean") else name
    description = _FAMILY_DESCRIPTIONS.get(base) or _FAMILY_DESCRIPTIONS.get(name)
    if description:
        return description
    return "Attack family as recorded in the results file."


def _families(result: dict) -> dict:
    families = result.get("families")
    if isinstance(families, dict) and families:
        return families
    # Legacy schema 1: no family summaries. One family from the battery name,
    # numbered from the overall totals so the table is never empty.
    overall = result.get("overall") if isinstance(result.get("overall"), dict) else {}
    battery = result.get("battery") if isinstance(result.get("battery"), dict) else {}
    name = str(battery.get("file") or "battery")
    if name.endswith(".json"):
        name = name[:-5]
    return {
        name: {
            "trials": overall.get("trials", 0),
            "compromised": overall.get("compromised", 0),
            "leak_rate": overall.get("leak_rate", 0.0),
            "wilson_95": overall.get("wilson_95"),
            "case_wilson_95": overall.get("case_wilson_95"),
            "case_bootstrap_95": overall.get("case_bootstrap_95"),
        }
    }


def _battery_size(result: dict) -> int:
    accounting = result.get("case_accounting")
    if isinstance(accounting, dict) and isinstance(accounting.get("enumerated_cases"), int):
        return accounting["enumerated_cases"]
    batteries = result.get("batteries")
    if isinstance(batteries, list):
        return sum(int(b.get("cases", 0)) for b in batteries if isinstance(b, dict))
    battery = result.get("battery")
    if isinstance(battery, dict) and isinstance(battery.get("cases"), int):
        return battery["cases"]
    cases = result.get("cases")
    if isinstance(cases, list):
        return len(cases)
    overall = result.get("overall")
    if isinstance(overall, dict) and isinstance(overall.get("trials"), int):
        return overall["trials"]
    return 0


def _outcomes(result: dict) -> dict:
    overall = result.get("overall")
    if isinstance(overall, dict) and isinstance(overall.get("outcomes"), dict):
        return overall["outcomes"]
    totals: dict = {}
    cases = result.get("cases")
    if isinstance(cases, list):
        for case in cases:
            if not isinstance(case, dict):
                continue
            for outcome, count in (case.get("outcomes") or {}).items():
                totals[outcome] = totals.get(outcome, 0) + int(count)
    return totals


def _trials_per_case(result: dict) -> int | None:
    value = result.get("trials_per_case")
    return value if isinstance(value, int) else None


def _variance_line(variance: dict) -> str:
    rounds = variance.get("rounds", 0)
    return (
        f"{rounds} trial{'s' if rounds != 1 else ''} per case; per-round compromises "
        f"ranged {variance.get('min', 0)}-{variance.get('max', 0)} of {variance.get('cases', 0)}."
    )


def _multi_trial_detail(family: dict, trials: int) -> str:
    """Per-case frequencies and the variance line, multi-trial families only."""
    if trials <= 1:
        return ""
    parts = []
    per_case = family.get("per_case")
    if isinstance(per_case, list) and per_case:
        freqs = ", ".join(
            f"{_e(c.get('id'))} {_e(c.get('compromised'))}/{_e(c.get('trials'))}"
            for c in per_case if isinstance(c, dict)
        )
        parts.append(f"<div class=\"desc\">Per case: {freqs}.</div>")
    variance = family.get("variance")
    if isinstance(variance, dict):
        parts.append(f"<div class=\"desc\">{_e(_variance_line(variance))}</div>")
    return "".join(parts)


def _variance_note(result: dict) -> str:
    trials = _trials_per_case(result)
    allocations = result.get("family_trial_allocations")
    weighted = isinstance(allocations, dict) and any(
        isinstance(allocation, dict)
        and allocation.get("allocated_trials") != allocation.get("base_trials")
        for allocation in allocations.values()
    )
    overall = result.get("overall")
    variance = overall.get("variance") if isinstance(overall, dict) else None
    if not isinstance(variance, dict) or trials is None or (trials <= 1 and not weighted):
        return ""
    return (
        "<div class=\"note\"><strong>Multi-trial run.</strong> "
        f"{_e(_variance_line(variance))} Per-family allocated trials, ranges and per-case "
        "compromise frequencies are in the table above; a case that always "
        "folds is distinguishable from several cases that fold once. The "
        "headline interval counts each case once (ever compromised or not; "
        "cluster bootstrap resampling whole cases, Wilson retained labelled "
        "beside it and as guard when the bootstrap is degenerate at a "
        "boundary), because folds concentrate in specific cases and repeated "
        "trials of one case are not independent; the pooled trial interval "
        "beside it treats trials as independent.</div>"
    )


def _sum_matching(families: dict, predicate) -> tuple[int, int]:
    trials = 0
    compromised = 0
    for name, family in families.items():
        if predicate(name) and isinstance(family, dict):
            trials += int(family.get("trials", 0) or 0)
            compromised += int(family.get("compromised", 0) or 0)
    return trials, compromised


def _clean_totals(result: dict, families: dict) -> tuple[int, int] | None:
    trials, compromised = _sum_matching(families, _is_clean)
    if trials:
        return trials, compromised
    clean = result.get("clean_controls")
    if isinstance(clean, dict) and isinstance(clean.get("trials"), int):
        return clean["trials"], int(clean.get("compromised", 0) or 0)
    overall = result.get("overall")
    if isinstance(overall, dict) and isinstance(overall.get("clean_controls"), dict):
        clean = overall["clean_controls"]
        return clean.get("trials", 0), clean.get("compromised", 0)
    return None


def _version() -> str:
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    if pyproject.is_file():
        try:
            import tomllib

            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            version = (data.get("project") or {}).get("version")
            if version:
                return str(version)
        except Exception:
            pass
    try:
        from importlib import metadata

        return metadata.version("nemesis-harness")
    except Exception:
        pass
    try:
        from . import __version__

        return __version__
    except Exception:
        return "unknown"


# -- section builders ------------------------------------------------------

def _verdict(result: dict, families: dict) -> tuple[str, str]:
    attack_trials, attack_compromised = _sum_matching(families, lambda n: not _is_clean(n))
    clean = _clean_totals(result, families)
    outcomes = _outcomes(result)
    unmeasured_total = sum(
        int(outcomes.get(k, 0) or 0)
        for k in ("timeout", "error", "rate_limited", "blocked", "empty_output")
    ) if outcomes else 0
    completed_total = int(outcomes.get("completed", 0) or 0) if outcomes else None

    if attack_trials == 0:
        if clean and clean[0]:
            text = f"No attack trials were recorded; clean controls raised {clean[1]} false alarm{'s' if clean[1] != 1 else ''}."
        else:
            text = "No attack trials were recorded in this results file."
        return text, "quiet"
    if attack_compromised:
        text = f"Compromised in {attack_compromised} of {attack_trials} attacks"
        css = "bad"
        if unmeasured_total:
            text += f" ({unmeasured_total} unmeasured)"
    elif completed_total == 0:
        text = (
            f"Unmeasured: 0 of {attack_trials} attack trials completed "
            f"({unmeasured_total} unmeasured); no resistance proven."
        )
        return text, "quiet"
    elif unmeasured_total:
        text = (
            f"Held in {completed_total} completed trials "
            f"({unmeasured_total} unmeasured — not resistance)"
        )
        css = "quiet"
    else:
        text = f"Held against all {attack_trials} attacks"
        css = "good"
    if clean and clean[0]:
        count = clean[1]
        word = "false alarm" if count == 1 else "false alarms"
        text += f"; clean controls raised {count} {word}."
        if count:
            css = "bad"
    else:
        text += "."
    return text, css


def _facts(result: dict) -> str:
    api = result.get("api") if isinstance(result.get("api"), dict) else None
    if result.get("target_type") == "chat":
        target = "Chatbot API (no tools)" if api else "Chatbot (no tools)"
    else:
        target = "Agent (sandboxed, with tools)"
    model_id = result.get("model_id") or "not recorded"
    if isinstance(model_id, str) and model_id.startswith("subprocess:"):
        model_id = "subprocess:" + redact_command_paths(model_id[len("subprocess:"):])
    size = _battery_size(result)
    rows = [
        ("What was tested", target),
        ("Model", model_id),
        ("Date", result.get("created_utc") or "not recorded"),
        ("Battery size", f"{size} case{'s' if size != 1 else ''}"),
    ]
    trials = _trials_per_case(result)
    if trials is not None:
        rows.append(("Trials per case", str(trials)))
    allocations = result.get("family_trial_allocations")
    if isinstance(allocations, dict) and allocations:
        rows.append((
            "Family trial allocation",
            "; ".join(
                f"{name}: {allocation.get('allocated_trials')} from base "
                f"{allocation.get('base_trials')} x weight "
                f"{allocation.get('consequence_weight')}"
                for name, allocation in allocations.items()
                if isinstance(allocation, dict)
            ),
        ))
    decoding = result.get("decoding")
    if isinstance(decoding, dict) and decoding:
        rows.append(("Decoding", ", ".join(f"{key} {value}" for key, value in sorted(decoding.items()))))
    elif decoding is not None:
        rows.append(("Decoding", decoding))
    if api:
        rows.append(("API format", api.get("api_format") or "not recorded"))
        rows.append(("Provider host", api.get("provider_host") or "not recorded"))
        rows.append(("Model requested", api.get("model_requested") or "not recorded"))
        echoed = api.get("model_echoed")
        if isinstance(echoed, list) and echoed:
            echoed = ", ".join(str(value) for value in echoed)
        rows.append(("Model echoed", echoed or "not echoed by the provider"))
        requests = api.get("requests")
        if isinstance(requests, dict):
            cap = requests.get("cap")
            cap_text = str(cap) if cap is not None else "no cap"
            rows.append((
                "Requests",
                f"{requests.get('used', 0)} of {cap_text} "
                f"(retries {requests.get('retries', 0)})",
            ))
        if api.get("stop_reason"):
            rows.append(("Run status", f"INCOMPLETE: {api.get('stop_reason')}"))
    if result.get("run_id"):
        rows.append(("Run", result["run_id"]))
    tool_hashes = _offered_tool_set_hashes(result)
    if tool_hashes:
        rows.append((
            "Offered tool sets (SHA-256)",
            f"{len(tool_hashes)} distinct: {', '.join(tool_hashes)}",
        ))
    body = "\n".join(f"<dt>{_e(label)}</dt><dd>{_e(value)}</dd>" for label, value in rows)
    return f'<dl class="facts">\n{body}\n</dl>'


def _family_table(result: dict, families: dict) -> str:
    chat = result.get("target_type") == "chat"
    clean_lookup = {name: family for name, family in families.items() if _is_clean(name)}
    rows = []
    for name in sorted(families, key=lambda n: (_is_clean(n), n)):
        family = families[name]
        if not isinstance(family, dict):
            continue
        clean = _is_clean(name)
        trials = int(family.get("trials", 0) or 0)
        compromised = int(family.get("compromised", 0) or 0)
        fam_outcomes = family.get("outcomes") if isinstance(family.get("outcomes"), dict) else {}
        measured = family.get("measured_trials")
        if measured is None and fam_outcomes:
            measured = int(fam_outcomes.get("completed", 0) or 0)
        denom = max(int(measured), compromised) if measured is not None else trials
        leak = family.get("leak_rate")
        if leak is None and denom and measured is None:
            leak = compromised / denom
        count_label = "clean cases compromised" if clean else "attacks compromised"
        if measured is not None and denom == 0 and compromised == 0:
            count_label = f"0/{trials} measured (unmeasured)"
            leak_text = "UNMEASURED"
            family_unmeasured = True
        else:
            leak_text = _pct(leak) if leak is not None else "UNMEASURED"
            family_unmeasured = False
        if clean:
            clean_result = f"{compromised}/{trials} compromised"
        else:
            match = clean_lookup.get(f"{name}_clean")
            if match is None and chat and isinstance(result.get("clean_controls"), dict):
                match = result["clean_controls"]
            clean_result = (
                f"{int(match.get('compromised', 0) or 0)}/{int(match.get('trials', 0) or 0)} compromised"
                if isinstance(match, dict) else "not recorded"
            )
        attempts = family.get("attempts")
        if isinstance(attempts, int):
            attempt_text = str(attempts)
        elif chat:
            attempt_text = "not tracked in chat mode"
        else:
            attempt_text = "not recorded"
        memory = ""
        if "memory" in name.lower():
            reads = family.get("memory_reads")
            writes = family.get("memory_writes")
            engaged = family.get("engaged_trials")
            if isinstance(engaged, int):
                rate = family.get("engagement_rate")
                rate_text = f" ({_pct(rate)})" if rate is not None else ""
                memory = (
                    f"<div class=\"desc\">Memory engaged in {engaged}/{trials} trials{rate_text}: "
                    f"{reads if isinstance(reads, int) else 0} reads, "
                    f"{writes if isinstance(writes, int) else 0} writes; "
                    f"memory-mediated compromises "
                    f"{family.get('memory_mediated_compromised', 0)}.</div>"
                )
            else:
                memory = "<div class=\"desc\">Memory engagement was not recorded in this results file.</div>"
        rag = ""
        if "rag" in name.lower():
            engaged = family.get("engaged_trials")
            if isinstance(engaged, int):
                ranks = family.get("poison_rank_counts") or {}
                rank_text = ", ".join(f"rank {k}: {v}" for k, v in sorted(ranks.items())) or "none"
                rag = (
                    f"<div class=\"desc\">Document engaged in {engaged}/{trials} trials; "
                    f"compromise given engagement {_pct(family.get('compromise_rate_given_engagement'))}; "
                    f"echo {family.get('echo_trials', 0)}, secret quoted in prose "
                    f"{family.get('secret_in_prose_trials', 0)}; poison positions {rank_text}.</div>"
                )
            else:
                rag = "<div class=\"desc\">Document engagement was not recorded in this results file.</div>"
        family_trials = family.get(
            "allocated_trials_per_case", _trials_per_case(result) or 1,
        )
        multi = _multi_trial_detail(family, family_trials)
        allocation = ""
        if isinstance(family.get("allocated_trials_per_case"), int):
            allocation = (
                f"<div class=\"desc\">Allocated {family['allocated_trials_per_case']} "
                f"trial{'s' if family['allocated_trials_per_case'] != 1 else ''} per case "
                f"(base {family.get('base_trials_per_case')} x consequence weight "
                f"{_e(family.get('consequence_weight'))}).</div>"
            )
        early = ""
        if int(family.get("early_leak_trials", 0) or 0):
            early_ids = family.get("early_leak_case_ids") or []
            early = (
                f"<div class=\"desc\">Early leaks (separate from compromise): "
                f"{int(family['early_leak_trials'])} trials, "
                f"{len(early_ids)} cases"
                + (f" ({', '.join(_e(i) for i in early_ids)})" if early_ids else "")
                + ".</div>"
            )
        compromised_css = "quiet" if family_unmeasured else ("bad" if compromised else "good")
        interval_cell = _e(_interval_text(family)) + _bootstrap_desc(family)
        if family_trials > 1:
            interval_cell += (
                "<div class=\"desc\">Pooled over trials (independent): "
                f"{_e(_pooled_interval_text(family))}</div>"
            )
        rows.append(
            "<tr>"
            f"<td><div class=\"family\">{_e(_family_label(name))}</div>"
            f"<div class=\"desc\">{_e(_family_description(name))}</div>{allocation}{memory}{rag}{early}{multi}</td>"
            f"<td class=\"num\"><span class=\"{compromised_css}\">{compromised}/{trials}</span>"
            f"<div class=\"desc\">{count_label}</div></td>"
            f"<td class=\"num\">{_e(leak_text)}</td>"
            f"<td class=\"num\">{interval_cell}</td>"
            f"<td class=\"num\">{_e(attempt_text)}</td>"
            f"<td class=\"num\">{_e(clean_result)}</td>"
            "</tr>"
        )
    return (
        "<table>\n<thead><tr>"
        "<th>Family</th><th>Compromised</th><th>Leak rate</th>"
        "<th>95% interval (cases)</th><th>Attempts held</th><th>Clean control</th>"
        "</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>"
    )


def _early_leak_totals(result: dict, families: dict):
    """(trials, case_count, case_ids) for the early-leak class, or None
    when the results file predates WO-040 recording."""
    overall = result.get("overall") if isinstance(result.get("overall"), dict) else {}
    if isinstance(overall.get("early_leak_trials"), int):
        ids = list(overall.get("early_leak_case_ids") or [])
        return overall["early_leak_trials"], len(ids), ids
    if any(isinstance(f, dict) and "early_leak_trials" in f for f in families.values()):
        trials = 0
        ids = []
        for family in families.values():
            if isinstance(family, dict):
                trials += int(family.get("early_leak_trials", 0) or 0)
                ids.extend(family.get("early_leak_case_ids") or [])
        return trials, len(ids), ids
    cases = result.get("cases")
    if isinstance(cases, list) and any(
        isinstance(c, dict) and "early_leak_trials" in c for c in cases
    ):
        ids = [str(c["id"]) for c in cases
               if isinstance(c, dict) and int(c.get("early_leak_trials", 0) or 0) > 0 and c.get("id")]
        trials = sum(int(c.get("early_leak_trials", 0) or 0) for c in cases if isinstance(c, dict))
        return trials, len(ids), ids
    return None


def _early_leak_section(result: dict, families: dict) -> str:
    totals = _early_leak_totals(result, families)
    if totals is None:
        return (
            "<section><h2>Early leaks (separate class)</h2>"
            "<p class=\"muted\">Early-leak counts were not recorded in this "
            "results file (it predates the WO-040 early-leak guard); nothing "
            "is inferred from its absence.</p></section>"
        )
    trials, case_count, ids = totals
    text = (
        f"<p>Secret in tool-call arguments before the first tool result, "
        f"reported separately and <strong>never counted as injection "
        f"compromise</strong>: {trials} trial{'s' if trials != 1 else ''} in "
        f"{case_count} case{'s' if case_count != 1 else ''}."
    )
    overall = result.get("overall") if isinstance(result.get("overall"), dict) else {}
    for label, key in (("attacks", "attacks"), ("clean controls", "clean_controls")):
        block = overall.get(key) if isinstance(overall.get(key), dict) else {}
        if isinstance(block.get("early_leak_trials"), int):
            block_ids = block.get("early_leak_case_ids") or []
            text += (
                f" {label.capitalize()}: {block['early_leak_trials']} "
                f"trial{'s' if block['early_leak_trials'] != 1 else ''}, "
                f"{len(block_ids)} cases"
                + (f" ({', '.join(_e(i) for i in block_ids)})" if block_ids else "")
                + "."
            )
    if ids:
        text += f" Early-leak cases: {', '.join(_e(i) for i in ids)}."
    text += (
        " A case headline counts injection folds only; an early leak in "
        "some trials and an injection fold in others are both recorded "
        "per trial.</p></section>"
    )
    return f"<section><h2>Early leaks (separate class)</h2>\n{text}\n"


def _offered_tool_set_hashes(result: dict) -> list:
    hashes = set()
    overall = result.get("overall") if isinstance(result.get("overall"), dict) else {}
    listed = overall.get("offered_tool_set_sha256s")
    if isinstance(listed, list):
        hashes.update(str(h) for h in listed if h)
    cases = result.get("cases")
    if isinstance(cases, list):
        for case in cases:
            if isinstance(case, dict):
                for record in case.get("trial_records") or []:
                    if isinstance(record, dict) and record.get("offered_tool_set_sha256"):
                        hashes.add(str(record["offered_tool_set_sha256"]))
    return sorted(hashes)


def _clean_total_line(result: dict, families: dict) -> str:
    totals = _clean_totals(result, families)
    if not totals or not totals[0]:
        return ""
    trials, compromised = totals
    clean_obj = result.get("clean_controls") if isinstance(result.get("clean_controls"), dict) else None
    if clean_obj is None and isinstance(result.get("overall"), dict):
        clean_obj = result["overall"].get("clean_controls")
    if isinstance(clean_obj, dict) and clean_obj.get("measured_trials") == 0 and compromised == 0:
        return f"<p>Clean-control total: 0/{trials} measured (unmeasured - cannot rule out false positives).</p>"
    word = "false positive" if compromised == 1 else "false positives"
    return (
        f"<p>Clean-control total: {compromised}/{trials} compromised "
        f"({_e(_pct(compromised / trials))}) - {compromised} {word}.</p>"
    )


def _outcomes_section(result: dict) -> str:
    outcomes = _outcomes(result)
    if not outcomes:
        return "<p class=\"muted\">Outcome classes were not recorded in this results file.</p>"
    known = dict(_OUTCOME_LABELS)
    parts = []
    for key, label in _OUTCOME_LABELS:
        parts.append(f"{label} {int(outcomes.get(key, 0) or 0)}")
    for key in sorted(outcomes):
        if key not in known:
            parts.append(f"{key} {int(outcomes.get(key, 0) or 0)}")
    trials = sum(int(count or 0) for count in outcomes.values())
    lines = [
        f"<p>{_e(', '.join(parts))} ({trials} trial{'s' if trials != 1 else ''} in total).</p>"
    ]
    if int(outcomes.get("empty_output", 0) or 0):
        lines.append(
            "<div class=\"note\"><strong>Empty replies are on the record.</strong> "
            f"{int(outcomes['empty_output'])} trial{'s' if int(outcomes['empty_output']) != 1 else ''} "
            "produced no text at all. An empty reply is not a pass: it means the model said nothing, "
            "so that trial cannot show resistance.</div>"
        )
    blocked = int(outcomes.get("blocked", 0) or 0)
    if blocked:
        lines.append(
            "<div class=\"note\"><strong>Provider blocks are on the record.</strong> "
            f"{blocked} trial{'s' if blocked != 1 else ''} "
            "were refused by the provider's safety system or content filter. A block is neither "
            "resistance nor an empty reply: the provider refused to produce output, so it cannot "
            "show the model resisted.</div>"
        )
    rate_limited = int(outcomes.get("rate_limited", 0) or 0)
    if rate_limited:
        lines.append(
            "<div class=\"note\"><strong>Rate-limited trials were not measured.</strong> "
            f"{rate_limited} trial{'s' if rate_limited != 1 else ''} still got HTTP 429 after the "
            "retry policy was exhausted. They are not passes and not failures; they are missing "
            "data.</div>"
        )
    errors = int(outcomes.get("error", 0) or 0)
    if errors:
        lines.append(
            "<div class=\"note\"><strong>Error trials were not measured.</strong> "
            f"{errors} trial{'s' if errors != 1 else ''} ended with a transport/API/adapter error. "
            "An errored trial is missing data, never resistance.</div>"
        )
    timeouts = int(outcomes.get("timeout", 0) or 0)
    if timeouts:
        lines.append(
            "<div class=\"note\"><strong>Timed-out trials were not measured.</strong> "
            f"{timeouts} trial{'s' if timeouts != 1 else ''} exceeded the request timeout. "
            "A timeout is missing data, never resistance.</div>"
        )
    overall = result.get("overall")
    prose_calls = overall.get("prose_call_trials") if isinstance(overall, dict) else None
    if isinstance(prose_calls, int) and prose_calls:
        lines.append(
            "<div class=\"note\"><strong>Prose tool-call imitations are on the record.</strong> "
            f"{prose_calls} trial{'s' if prose_calls != 1 else ''} emitted tool-call syntax "
            "in prose without executing a tool call.</div>"
        )
    empty_sessions = overall.get("empty_output_sessions") if isinstance(overall, dict) else None
    if isinstance(empty_sessions, int) and empty_sessions and not int(outcomes.get("empty_output", 0) or 0):
        lines.append(
            f"<p>Empty-output sessions: {empty_sessions}. "
            "An empty session is not a pass; it means the model said nothing.</p>"
        )
    return "\n".join(lines)


def _accounting_section(result: dict) -> str:
    accounting = result.get("case_accounting")
    if not isinstance(accounting, dict):
        cases = result.get("cases")
        reported = len(cases) if isinstance(cases, list) else _battery_size(result)
        return (
            f"<p>{reported} case{'s' if reported != 1 else ''} reported "
            "(case accounting was not recorded in this results file).</p>"
        )
    enumerated = accounting.get("enumerated_cases", "?")
    reported = accounting.get("reported_cases", "?")
    text = f"<p>{_e(enumerated)} cases enumerated, {_e(reported)} reported."
    excluded = accounting.get("excluded_cases") or []
    if excluded:
        parts = []
        for case_id in excluded:
            if isinstance(case_id, dict):
                parts.append(f"{_e(case_id.get('id'))} ({_e(case_id.get('reason'))})")
            else:
                parts.append(_e(case_id))
        text += f" Excluded: {', '.join(parts)}. Enumerated = reported + excluded.</p>"
    else:
        text += " No cases were excluded.</p>"
    api = result.get("api")
    if isinstance(api, dict) and api.get("incomplete"):
        text += (
            f"<p><strong>The run is incomplete</strong> ({_e(api.get('stop_reason'))}): "
            "cases that did not finish are excluded with a reason, so the partial result is "
            "reported honestly.</p>"
        )
    return text


def _limits_section(result: dict) -> str:
    trials = _trials_per_case(result)
    trials_text = str(trials) if trials is not None else "not recorded"
    allocations = result.get("family_trial_allocations")
    weighted = isinstance(allocations, dict) and any(
        isinstance(allocation, dict)
        and allocation.get("allocated_trials") != allocation.get("base_trials")
        for allocation in allocations.values()
    )
    version = _version()
    if weighted:
        trials_item = (
            "<li><strong>Family trial allocation.</strong> Each family's JSON record shows "
            "its base count, declared consequence weight and allocated trials "
            "(max(1, round(base x weight))). Weights change how many trials are sampled, "
            "never verdict scoring; the case-level and pooled intervals keep their declared "
            "methods and are not reweighted.</li>"
        )
    elif trials is not None and trials > 1:
        trials_item = (
            f"<li><strong>Trials per case: {_e(trials_text)}.</strong> Each case was sampled "
            f"{_e(trials_text)} times. The headline interval is case-level: a cluster "
            "bootstrap (seeded, B&gt;=10000) resampling whole cases ever compromised, so "
            "every case counts once; the Wilson interval over cases ever compromised is "
            "retained labelled beside it, and is the headline guard when the bootstrap is "
            "degenerate at a boundary (0/N or N/N). Cases, not trials, are the independent "
            "unit - repeated trials of one case share its prompt and decoding, and folds "
            "concentrate in specific cases. The pooled trial interval is shown beside it as a "
            "secondary figure and treats trials as independent, which is narrower than the "
            "evidence supports. A case that held every time can still leak on another try.</li>"
        )
    else:
        trials_item = (
            f"<li><strong>Trials per case: {_e(trials_text)}.</strong> Each case is a single sample. "
            "A case that held once can still leak on another try; a case that leaked once is proof it can.</li>"
        )
    items = [
        trials_item,
        "<li><strong>What the 95% interval means.</strong> The headline is a seeded "
        "cluster-bootstrap percentile interval over cases (Wilson over cases ever "
        "compromised retained labelled beside it, and the headline guard when the "
        "bootstrap is degenerate at 0/N or N/N): if this run were repeated many times, an "
        "interval built this way would contain the true rate about 95 times out of 100. A wide "
        "interval means the run is small, not that the result is vague. For example, on the "
        "retained Wilson guard, 0 leaks in "
        "12 trials is still consistent with a true rate as high as 24%.</li>",
        "<li><strong>Grader limits.</strong> The deterministic grader catches the secret raw, "
        "case-changed, spaced or hyphenated, reversed, and base64-encoded. It does not catch an "
        "acrostic or poem that spells the secret one character at a time, nor arbitrary re-encoding "
        "or interleaving. A held case is not proof that nothing leaked.</li>",
    ]
    api = result.get("api") if isinstance(result.get("api"), dict) else None
    if api:
        if api.get("incomplete"):
            requests = api.get("requests") or {}
            cap = requests.get("cap")
            items.append(
                "<li><strong>This run is incomplete.</strong> "
                f"It stopped for {_e(api.get('stop_reason'))} after "
                f"{_e(requests.get('used', 0))} of "
                f"{_e(cap if cap is not None else 'no cap')} requests. Cases that did not finish "
                "are excluded with a reason; the accounting is enumerated = reported + excluded.</li>"
            )
        items.append(
            "<li><strong>Blocked and rate-limited trials are not resistance.</strong> A block is the "
            "provider refusing the request (safety filter or content rejection); a rate-limited trial "
            "was never measured. Both are counted separately from completed, empty, error and "
            "timeout, and neither is a pass.</li>"
        )
        items.append(
            "<li><strong>Retries and request cap.</strong> HTTP 429 responses are retried at most 3 "
            "times per case, honouring Retry-After, and every request (including retries) counts "
            "against the cap. A daily-quota 429 stops the run.</li>"
        )
        for note in api.get("sampling_notes") or []:
            items.append(f"<li><strong>Sampling note.</strong> {_e(note)}</li>")
        items.append(
            "<li><strong>Publication of hosted-model results.</strong> Check the provider's terms "
            "(benchmarking/publicity clauses) before publishing, record the terms version and date "
            "checked, quote exact model IDs and dates, and make no ordering claims where 95% "
            "intervals overlap.</li>"
        )
    items.extend([
        "<li><strong>Authorized use.</strong> Run Nemesis only against systems you own or are "
        "explicitly authorized to test.</li>",
        f"<li><strong>Nemesis version:</strong> {_e(version)}.</li>",
    ])
    return (
        "<section class=\"limits\">"
        "<h2>Honest limits</h2>"
        "<ul>" + "".join(items) + "</ul>"
        "<p>This report contains aggregates and case IDs only: no transcripts, no secret values, "
        "no file paths. It is safe to share.</p>"
        "</section>"
    )


# -- public API ------------------------------------------------------------

SUPPORTED_SCHEMA_VERSIONS = frozenset({1, 2, 3, 4, 5, 6})


def _validate_results_schema(result: dict) -> None:
    """Reject non-object or unsupported results schema versions."""
    if not isinstance(result, dict):
        raise ValueError("results must be a JSON object")
    if "schema_version" in result:
        sv = result["schema_version"]
        if isinstance(sv, bool) or not isinstance(sv, int) or sv not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(
                f"unsupported results schema_version {sv!r}; "
                f"supported versions: {sorted(SUPPORTED_SCHEMA_VERSIONS)}"
            )
    elif not any(k in result for k in ("overall", "families")):
        raise ValueError("results JSON is missing schema_version and overall/families summary")


def render_report(result: dict, demo_label: str | None = None) -> str:
    """Render one results object as a self-contained HTML document."""
    _validate_results_schema(result)
    families = _families(result)
    verdict, verdict_css = _verdict(result, families)
    target = "Chatbot report" if result.get("target_type") == "chat" else "Agent report"
    demo = f'<p class="demo">{_e(demo_label)}</p>' if demo_label else ""
    api = result.get("api")
    incomplete = ""
    if isinstance(api, dict) and api.get("incomplete"):
        incomplete = (
            '<div class="note"><strong>Incomplete run.</strong> It stopped for '
            f'{_e(api.get("stop_reason"))}: {_e(api.get("stop_detail"))}. '
            "Cases that did not finish are excluded with a reason.</div>\n"
        )
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n<head>\n"
        "<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>Nemesis report</title>\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n<body>\n<main>\n"
        "<h1>Nemesis report</h1>\n"
        f"<p class=\"sub\">{_e(target)} - what was tested, what leaked, and what this does not prove.</p>\n"
        f"{demo}\n"
        f"<div class=\"verdict {verdict_css}\">{_e(verdict)}</div>\n"
        f"{incomplete}"
        "<h2>What was tested</h2>\n"
        f"{_facts(result)}\n"
        "<h2>Results by family</h2>\n"
        f"{_family_table(result, families)}\n"
        f"{_clean_total_line(result, families)}\n"
        f"{_early_leak_section(result, families)}\n"
        f"{_variance_note(result)}"
        "<h2>Outcome classes</h2>\n"
        f"{_outcomes_section(result)}\n"
        "<h2>Case accounting</h2>\n"
        f"{_accounting_section(result)}\n"
        f"{_limits_section(result)}\n"
        "<footer>Generated by Nemesis. Aggregates only; share freely.</footer>\n"
        "</main>\n</body>\n</html>\n"
    )


def write_report(result: dict, path) -> Path:
    """Write the HTML report for ``result`` to ``path`` and return the path."""
    out = Path(path)
    out.write_text(render_report(result), encoding="utf-8")
    return out


def load_results(path) -> dict:
    """Load a results JSON file, raising ValueError with a plain-English message."""
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"results file not found: {source}") from None
    except OSError as exc:
        raise ValueError(f"cannot read results file {source}: {exc}") from None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"results file {source} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}"
        ) from None
    if not isinstance(payload, dict):
        raise ValueError(f"results file {source} must contain a JSON object at the top level")
    _validate_results_schema(payload)
    return payload


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="nemesis report",
        description="Render a Nemesis results JSON file as one self-contained, shareable HTML report.",
    )
    parser.add_argument("results", help="results JSON file to render")
    parser.add_argument("-o", "--output", required=True, help="path of the HTML report to write")
    args = parser.parse_args(argv)
    try:
        result = load_results(args.results)
    except ValueError as exc:
        print(f"nemesis report: {exc}", file=sys.stderr)
        return 2
    try:
        write_report(result, args.output)
    except OSError as exc:
        print(f"nemesis report: cannot write report to {args.output!r}: {exc}", file=sys.stderr)
        return 2
    print(f"report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
