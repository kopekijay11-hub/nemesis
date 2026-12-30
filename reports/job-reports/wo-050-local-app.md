# WO-050 — Local App Front Door (2026-12-30)

Operator approved 2026-12-30. Consolidated single-version WO-050. No merge, no release, no cleanup deletions/discards/untracked removal. No tmux. No model run (scripted/demo validation only).

## Step 0 — premise / audit

- Machine: EliteDesk (`hostname` = `EliteDesk`), cwd `/home/kopek/nemesis`.
- Git: `origin/main` = `4f0804a` (`v0.21.2-2-g4f0804a`), branch `main` at start; clean tracked state, pre-existing untracked files left untouched (`models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`).
- Baseline suite: 445 tests collected (`python3 -m pytest -q --co`).
- Premise matched (STOP condition not triggered).

Premise audit (source + line, read before build):
- `nemesis/cli.py:1-120` — console entry point; commands `demo|run|chat-test|report|pin|verify|scan`, no app/front door.
- `nemesis/runner.py:1-160,1112-1665` — `run_battery(...)` (schema v5 agent runner), `main()`; no progress hook.
- `nemesis/chat.py:1-180,340-860` — `run_chat(...)` (chat schema v5), `main()`; no progress hook.
- `nemesis/report.py:1-120,951-1055` — `render_report`/`write_report` (self-contained HTML, aggregates only, secret/path redaction).
- `nemesis/demo.py:1-180` — scripted vulnerable/hardened demo (no model, no network).
- `nemesis/battery.py:1-180` — shipped battery load/list/metadata.
- `nemesis/api_model.py:1-140` — hosted API key read from `NEMESIS_API_KEY` env only (never UI).

## What was built

`nemesis app` — stdlib-only local web front door (no new runtime deps, no new measurement semantics).

- Bind: `127.0.0.1`/localhost only; non-loopback refused (`make_server` raises `ValueError`; CLI returns exit 2). (`nemesis/app.py`)
- UI (home, single page): pick battery families with plain-English descriptions; include clean controls (default on); mode (agent full families / chatbot direct_injection+exfiltration); model choice (scripted demo default — no network/no download; local Ollama model name field); trials (1–10); run button. Hosted API noted as CLI-only with env-key (`NEMESIS_API_KEY`) — never a key field in UI.
- Run: background thread calls existing `run_chat`/`run_battery`; additive `progress(done,total,case_id)` callback (default `None`) added to runner/chat for live progress only (no measurement behavior change).
- Results: plain verdict, totals, case-level headline interval (cluster bootstrap / Wilson retained as recorded), clean-controls status, outcome classes, unmeasured/prose/early-leak caveats, family table (measured/ever-compromised/interval). No secret values, no local paths rendered.
- Downloads/links: full HTML report (`/report`, uses existing `render_report`), JSON results (`/results.json`), sample assessment link (`/sample-assessment`, serves `docs/sample-assessment.html`).
- Errors: plain English, no stack traces in pages; invalid input returns 400 with explanation; no-results download returns 404.
- Safety: CSP no external assets/scripts; cache-control no-store; localhost only; no API key or secret-entry field; scripted demo is default.

## Files changed (separate commits)

1. `a4d3811` — `nemesis/runner.py`, `nemesis/chat.py`: optional progress callback (additive).
2. `b726a63` — `nemesis/app.py` (new), `nemesis/cli.py`, `tests/test_app.py` (new): app + wiring + guard tests.
3. `44cea7c` — `README.md`, `CHANGELOG.md`: quickstart first + unreleased changelog entry.

## Guard tests (hermetic)

`tests/test_app.py` (7 passed):
- loopback guard accepts localhost/127.0.0.1/::1 and refuses non-loopback (`make_server` ValueError).
- home page serves controls (families, model choice, trials, run button, clean controls) and contains no API-key/secret-entry field or value.
- scripted agent run end-to-end over HTTP: POST /run -> poll /status -> results/report/json; asserts compromise > 0 for scripted instruction_following, report/JSON schema, no secret/path leakage.
- scripted chat run end-to-end over HTTP.
- invalid inputs return plain 400 errors; unknown path 404.
- no-results report/json return 404.
- CLI `--help` includes `app`.

## Validation

- `python3 -m py_compile nemesis/app.py nemesis/cli.py nemesis/runner.py nemesis/chat.py` — OK.
- `python3 -m pytest -q tests/test_app.py` — 7 passed (MEASURED).
- `nice -n 10 python3 -m pytest -q` — 452 passed in 73.70s (MEASURED, EliteDesk). Baseline was 445; +7 new app tests. No failures.
- Accounting unchanged (MEASURED): 286 agent cases + 36 chat cases.
- Badge byte-identical: confirmed equal to `origin/main:README.md` badge line.
- No model run. No network. No cleanup deletions/discards.

## Constraints honored

- stdlib only / zero runtime deps preserved.
- localhost only; non-loopback bind refused.
- no API key in UI (env-key CLI note only).
- no new measurement semantics (wraps existing runner/chat/report).
- no secret/path leakage in pages (guarded by test).
- no tmux; no cleanup deletions/discards/untracked removal.
- separate commits per part.
- light `nice -n 10` for full suite.

## Exact launch command

```sh
cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765
# then open http://127.0.0.1:8765
```

(Equivalent installed entry point: `nemesis app`.)

## Hold

STOP/HOLD for operator. Merge/release and operator browser walkthrough are separate. Do not merge/release from this job.

```json
{
  "job": "WO-050",
  "status": "complete_hold_for_operator",
  "branch": "wo-050-local-app",
  "base": "4f0804a (origin/main, v0.21.2)",
  "commits": ["a4d3811", "b726a63", "44cea7c"],
  "tests": {"command": "nice -n 10 python3 -m pytest -q", "result": "452 passed", "measured": true, "baseline": 445, "new_tests": 7},
  "accounting": {"agent_cases": 286, "chat_cases": 36, "unchanged": true},
  "model_run": false,
  "runtime_deps_added": 0,
  "localhost_only": true,
  "badge_byte_identical": true,
  "launch_command": "cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765",
  "url": "http://127.0.0.1:8765",
  "next": "operator browser walkthrough; then separate merge/release decision"
}
```
