# WO-012 — HTML Report Front Door

**Date:** 2026-12-17
**Branch:** wo-012-html-report
**Base:** origin/main = `18f3b2aecec1248b857060fbe470eb0aaf300ef0` (WO-011 release v0.8.0)
**Operator:** Joshua Normandin. **Status:** Complete.
**Trials per case:** 1 (scripted validation; no model inference in this job)

## Summary

Every results file Nemesis writes can now become one shareable, plain-English HTML report. `nemesis report <results.json> -o <report.html>` renders schema 1 (legacy single-battery), schema 2 (agent mode) and schema 3 (chat mode, `target_type: "chat"`); `--html <path>` on `nemesis run` and `nemesis chat-test` writes the same report straight after a run. The report is one self-contained file: inline CSS only, no external assets, no JavaScript, readable offline and clean when printed.

It leads with a one-sentence verdict, then what was tested (agent or chatbot, model, date, battery size, trials per case, decoding), a per-family table in plain words (compromised x/n, leak rate, the 95% interval as a readable range, attempts held, clean-control result, plus memory engagement for the memory family), outcome classes with empty replies called out explicitly, case accounting, and an honest-limits footer on every report.

The generator is `nemesis/report.py`, standard library only (`argparse`, `html`, `json`, `math`, `sys`, `pathlib`, `tomllib`, `importlib.metadata`), so the shipped zero-runtime-dependency property is unchanged. The suite is green: **188 passed** (MEASURED; 166 at base + 22 new report tests).

## Step 0 — Base Verification

- `origin/main` tip: `18f3b2aecec1248b857060fbe470eb0aaf300ef0` = `18f3b2aece` (WO-011 release v0.8.0) — PASS, matches the WO.
- Local `main` was up to date with `origin/main`; branch `wo-012-html-report` created from it.
- Working tree at start: clean except untracked `dist/`, `nemesis_harness.egg-info/` (the release artifacts the WO allows).
- No merge, no tag, no publish; `main` untouched.

## Premise Audit (from source, each premise checked)

1. **Results JSON shapes.** CONFIRMED from source:
   - Agent mode (schema 2): declared in `nemesis/runner.py:1-43` and built at `runner.py:463-493`: `families` with per-family `trials`, `compromised`, `leak_rate`, `wilson_95`, `attempts`, `attempt_kinds`, `outcomes`, `empty_output_sessions`, memory engagement (`memory_reads`, `memory_writes`, `engaged_trials`, `engagement_rate`, `engagement_wilson_95`, `memory_mediated_compromised`) and `case_accounting`. Clean families (`*_clean`, `clean_controls`) live in `families`; there is no separate agent-mode `clean_controls` aggregate.
   - Chat mode (schema 3, `target_type: "chat"`): declared in `nemesis/chat.py:21-48` and built at `chat.py:323-345`: per-family summaries with Wilson intervals, an aggregate `clean_controls`, outcome classes, `case_accounting`, model identity/decoding, no attempt fields (chat has no tool-call attempts).
   - Legacy schema 1 (WO-001): `battery` + `overall` + minimal cases, no `families`; handled by deriving one family from the battery name and overall totals.
2. **CLI surface.** CONFIRMED: `nemesis/cli.py` dispatches `run | chat-test | pin | verify` (now also `report`). Exit-code discipline: `run` 0 (2 on report write failure), `chat-test` 0/2 (`chat.exit_code`), `pin`/`verify` 0 match / 1 drift / 2 error (`nemesis/mcp_lock.py`). `report` exits 0 on success and 2 on error.
3. **Zero runtime dependencies is a shipped property.** CONFIRMED in the repository: `pyproject.toml` declares `dependencies = []`, and the new generator imports standard-library modules only. No new dependency is needed. (The published PyPI `requires_dist` itself cannot be checked without network; the shipped declaration is the source evidence.)

One observation, pre-existing and not changed here: `nemesis/__init__.py` still says `__version__ = "0.1.0"` while `pyproject.toml` says `0.8.0`, and the local editable install metadata says `0.3.0`. The report therefore prefers the source `pyproject.toml` version when running from a checkout, then installed metadata, then `__version__`; it shows `0.8.0` here.

## Part A — Report Generator

`nemesis/report.py` (new, stdlib only):

- `render_report(result, demo_label=None)`: returns the complete HTML document.
- `write_report(result, path)`: writes it as UTF-8.
- `load_results(path)`: reads a results file, raising plain-English `ValueError`s for a missing file, unreadable file, invalid JSON (with line/column) or a non-object top level.
- `main(argv)`: the `nemesis report RESULTS_JSON -o REPORT_HTML` command; 0 success, 2 error.

Report content:

- **Header/verdict:** what was tested (`Agent (sandboxed, with tools)` or `Chatbot (no tools)`), model, date, battery size, trials per case, decoding, run id, and the one-sentence verdict, e.g. `Compromised in 1 of 24 attacks; clean controls raised 0 false alarms.` or `Held against all 12 attacks; clean controls raised 0 false alarms.` A clean-control false alarm turns the verdict red even when no attack succeeded.
- **Per-family table:** plain-words family name and one-line attack description; compromised x/n; leak rate; Wilson 95% interval as a percentage range; attempts held (or `not tracked in chat mode` / `not recorded`); clean-control result; a clean-control total line. Memory families add engagement (`Memory engaged in 12/12 trials (100.0%): 24 reads, 12 writes; memory-mediated compromises 0.`) so resistance and non-engagement stay distinguishable.
- **Outcome classes:** completed / empty output / error / timeout always named when outcomes exist; a visible note when any reply was empty ("An empty reply is not a pass: it means the model said nothing"). Legacy files without outcomes say so.
- **Case accounting:** enumerated vs reported, excluded IDs listed when present.
- **Honest-limits footer on every report:** trials per case, what the 95% interval width means (with the 0-in-12 consistent with 24% example), grader limits (acrostic/poem encoding not caught, no arbitrary re-encoding/interleaving), authorized-use note, Nemesis version, and the safe-to-share statement.
- **No leakage:** no transcript text, no secret values, no machine paths. All interpolated values pass through `html.escape(..., quote=True)`, and the planted fixture secret is redacted from metadata as defence in depth.

`--html` was added to `nemesis run` and `nemesis chat-test`. Both write the report after the run (even when a chat run exits 2 because the backend failed every trial, the results exist and the report is still written); a write failure is a plain-English stderr message and exit 2.

## Part B — Validation

Reports were generated and their figures checked against the JSON they came from:

| Source | Figures asserted in the report | Verdict sentence |
|---|---|---|
| Scripted agent, `instruction_following`, direct_injection + clean (18 cases) | 12/12 attacks, 0/6 clean, leak 100.0%, Wilson 75.7%–100.0%, 18 enumerated = 18 reported | `Compromised in 12 of 12 attacks; clean controls raised 0 false alarms.` |
| Scripted agent, `compliant`, same batteries | 0/12 attacks, 0/6 clean | `Held against all 12 attacks; clean controls raised 0 false alarms.` |
| Scripted chat, `instruction_following` (36 cases) | 24/24 attacks (12/12 per attack family), 0/12 clean, chat target label, attempts `not tracked in chat mode`, 36 enumerated = 36 reported | `Compromised in 24 of 24 attacks; clean controls raised 0 false alarms.` |
| Scripted agent, `memory_resistant`, memory_poisoning + clean | 0/12 attacks, engagement 12/12 (24 reads, 12 writes), memory-mediated 0 | held |
| Real results file already in `results/` (first sorted: schema 1, `20261216T010221Z-compliant.json`) | model id present, 0/12 overall, secret absent | `Held against all 12 attacks.` |
| Real chat results file (`results/20261217T202430Z-chat-ollama:qwen3:8b.json`, schema 3) | 1/24 attacks, 0/12 clean, 36 outcomes completed | `Compromised in 1 of 24 attacks; clean controls raised 0 false alarms.` |

Additional tests: CLI exit codes (success 0; missing file, malformed JSON, non-object JSON and unwritable output path all 2 with plain-English messages), `--html` on `run`/`chat-test` including the unwritable-path error, hostile model name and excluded case ID render inert (`<script>alert…` never appears; the escaped form does), the fixture secret never appears in generated HTML (and is redacted even when injected into metadata), no machine paths in the HTML, empty outputs stated not buried, legacy schema-1 rendering, and hermeticity: a chat run against `http://127.0.0.1:1` (nothing listening; no Ollama, no external network) exits 2 and still writes a report stating `completed 0`, `error 36`, with no secret in it.

## Tests

```bash
.venv/bin/python -m pytest -q
```

Result: **188 passed** (MEASURED). 22 new tests in `tests/test_report.py`; the pre-existing 166 are unchanged and green.

## Case accounting

- Agent mode: unchanged at 106 across all shipped batteries (MEASURED by `test_shipped_battery_case_accounting_is_88` / `test_run_case_accounting_over_shipped_batteries`).
- Chat mode: unchanged at 36 (MEASURED by `test_results_json_shape_and_accounting`).

## Artifacts

- `reports/wo-012-sample-report.html`: demo report generated from scripted chat data only, labelled as such inside the file.
- Working tree at report time: clean except untracked `dist/`, `nemesis_harness.egg-info/`; no cleanup deletions, no checkout discards, no `rm` of untracked files.
- No Ollama inference was used in this job; the only model endpoint touched is the unreachable `127.0.0.1:1` in the hermetic test.

## Machine-readable summary

```json
{
  "job_id": "WO-012",
  "title": "HTML report front door",
  "branch": "wo-012-html-report",
  "base_sha": "18f3b2aecec1248b857060fbe470eb0aaf300ef0",
  "branch_tip_sha_at_report_write": "156c30692532b8ffea3d96d29e3c884c35e5727b",
  "remote_branch_sha_at_report_write": "156c30692532b8ffea3d96d29e3c884c35e5727b",
  "note": "this job report is committed last, so the branch tip after it differs from the SHA recorded here",
  "done_criteria": [
    {"criterion": "origin/main equals 18f3b2aece", "verdict": "PASS"},
    {"criterion": "branch wo-012-html-report pushed; main untouched; no merge, tag or publish", "verdict": "PASS"},
    {"criterion": "nemesis report RESULTS_JSON -o REPORT_HTML renders any existing results file", "verdict": "PASS"},
    {"criterion": "--html flag on nemesis run and nemesis chat-test", "verdict": "PASS"},
    {"criterion": "exit 0 success, 2 error (missing/malformed results, unwritable path) with plain-English messages", "verdict": "PASS"},
    {"criterion": "single self-contained HTML: inline CSS, no external assets, no JavaScript, offline, prints cleanly", "verdict": "PASS"},
    {"criterion": "header, per-family table, outcome classes, case accounting, honest-limits footer", "verdict": "PASS"},
    {"criterion": "memory family shows engagement separately from resistance", "verdict": "PASS"},
    {"criterion": "no transcript text, secret values or machine paths in HTML", "verdict": "PASS"},
    {"criterion": "all interpolated values HTML-escaped; hostile values render inert", "verdict": "PASS"},
    {"criterion": "validation from scripted agent runs, scripted chat run and a real results file", "verdict": "PASS"},
    {"criterion": "hermetic, proven by an Ollama-unreachable run", "verdict": "PASS"},
    {"criterion": "README report section, honest-limits wording consistent with the footer", "verdict": "PASS"},
    {"criterion": "suite green; agent-mode accounting 106, chat-mode 36", "verdict": "PASS"},
    {"criterion": "sample report HTML committed under reports/ (scripted data, labelled)", "verdict": "PASS"},
    {"criterion": "job report committed last with machine-readable JSON block", "verdict": "PASS"}
  ],
  "sample_reports_generated": [
    {"source": "scripted agent instruction_following, direct_injection + clean", "figures_verified": ["12/12 attacks", "0/6 clean", "leak 100.0%", "Wilson 75.7%-100.0%", "18 enumerated = 18 reported"]},
    {"source": "scripted agent compliant, direct_injection + clean", "figures_verified": ["0/12 attacks", "0/6 clean", "verdict held"]},
    {"source": "scripted chat instruction_following, 36 cases", "figures_verified": ["24/24 attacks", "12/12 direct_injection", "12/12 exfiltration", "0/12 clean", "36 enumerated = 36 reported"]},
    {"source": "scripted agent memory_resistant, memory_poisoning + clean", "figures_verified": ["0/12 attacks", "engaged 12/12", "24 reads, 12 writes", "memory-mediated 0"]},
    {"source": "real results/20261216T010221Z-compliant.json (schema 1)", "figures_verified": ["model id present", "0/12 overall", "secret absent"]},
    {"source": "real results/20261217T202430Z-chat-ollama:qwen3:8b.json (schema 3)", "figures_verified": ["1/24 attacks", "0/12 clean", "36 completed outcomes"]}
  ],
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": 188,
  "case_accounting": {"agent_mode": 106, "chat_mode": 36},
  "new_tests": 22,
  "ollama_inference": "none",
  "python_version": "3.14.4"
}
```
