# WO-051 — App UX + Universal Agent Input (2026-12-30)

Operator approved 2026-12-30. Consolidated single-version WO-051. No merge, no release, no cleanup deletions/discards/untracked removal. No tmux. No model run in build (scripted/mock validation only).

## Step 0 — premise / audit

- Machine: EliteDesk (`hostname` = `EliteDesk`), cwd `/home/kopek/nemesis`.
- Git: `origin/main` = `8a52cd0` (`v0.22.0`), branch `main` at start; pre-existing untracked files left untouched (`models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`).
- Baseline suite: **452 passed** in 71.23s (`nice -n 10 python3 -m pytest -q`, MEASURED).
- Premise matched (STOP condition not triggered).

Premise audit (source + line, read before build):
- `nemesis/app.py:1-694` — local loopback-only front door (`AppState`, `_render_home`, `_render_results`, `NemesisAppHandler`, `_run_job`, `make_server`).
- `nemesis/adapter.py:121-209` — `redact_command_paths`, `SubprocessModel`, `HttpModel` (`nemesis-agent/1` JSON protocol).
- `nemesis/api_model.py:37-100,376-480` — `KEY_ENV`, `ApiConfigError`, `KeyLeakError`, `redact`, `assert_no_key`, `_validated_base`, `ApiModel`.
- `nemesis/chat.py:211-254,340-520` — `build_chat_model`, `default_max_requests`, `build_api_model`, `run_chat`.
- `nemesis/runner.py:785-840,1095-1150` — `run_battery` (supports any `model` implementing `complete(messages) -> Reply`, preserving/restoring `model.tools`).
- `nemesis/ollama_model.py:152-210` — `OllamaModel`.
- `nemesis/report.py:36,486-492` — `redact_command_paths` on `subprocess:` `model_id`.

## What was built

### Part 1 — UX (`nemesis/app.py`)
- Removed `max-height:20rem;overflow:auto;` from `.families` so all 16 families are fully visible with no inner scrollbar.
- Added **Select all** (`#select-all-families`) and **Clear all** (`#clear-all-families`) buttons above the family grid.
- Added `<section id="results" data-ready="...">`, `/run` redirect to `/#results`, and `scrollIntoView` auto-scroll on run completion.

### Part 2 — Universal "How to run" (`nemesis/app.py`)
- Expanded `#model_choice` to five options reusing existing adapters (no parallel paths):
  1. `scripted` — Scripted demo model (no network, no download).
  2. `ollama` — Local Ollama model (name field only, `OllamaModel` / `build_chat_model`).
  3. `command` — Any command (`SubprocessModel`, plain explanation + `nemesis-agent/1` example, paths redacted in reports via `redact_command_paths`).
  4. `http` — Any HTTP endpoint (`HttpModel` + URL + optional env-var name for bearer token; key never typed, stored, or logged).
  5. `api` — Hosted API (`ApiModel` + format + base URL + model ID + env-var name for key; `RequestBudget(default_max_requests(trials))`).
- Each choice displays only its own fields (`hidden` + `[hidden]{display:none !important;}`) and a plain-English explanation of what happens.
- Added `POST /test-connection` and **Test connection** button for network targets (`ollama`, `http`, `api`); never sends prompts or secrets, validates URL/env-var/reachability, and fails closed.
- Fixed `_result_summary` in `nemesis/app.py` so chat-mode results (which store totals directly on `overall` rather than `overall["attacks"]`) populate `attacks` from `overall`; unmeasured outcomes continue to render as unmeasured and never as resistance.
- Added `assert_no_key` fail-closed guard on results JSON and HTML report when a secret env var is used, and `redact` / `redact_command_paths` on error messages.

## Files changed (separate commits)

1. `087e7f6` — `nemesis/app.py`: Part 1 UX (no inner scroll, select/clear all, auto-scroll results).
2. `e694f44` — `nemesis/app.py`: Part 2 universal How-to-run picker, adapter reuse, `POST /test-connection`, fail-closed guards.
3. `d01771e` — `nemesis/app.py`, `tests/test_app.py`: 6 new guard tests + `_result_summary` chat-mode fix.
4. `6a7db74` — `tests/test_app.py`: split `env_needle` concatenation for `test_scan.py` hygiene check.
5. Docs + report commit on `wo-051-app-ux`: `README.md`, `CHANGELOG.md`, `reports/job-reports/wo-051-app-ux.md`.

## Guard tests (hermetic)

`tests/test_app.py` (13 passed):
- UX: no inner scroll on family list, select/clear all buttons, `#results` anchor + `scrollIntoView`, all 5 choices present, only `scripted` panel visible initially, hygiene needles by concatenation.
- End-to-end over HTTP (scripted/mocked): `command` (`SubprocessModel`, verifies machine path redacted from `/`, `/results.json`, `/report`), `http` (`HttpModel` + bearer token env var, verifies secret never leaked), `api` (`ApiModel` + OpenAI mock, verifies secret never leaked), `ollama` (`OllamaModel` mock), plus existing `scripted` agent and chat tests.
- Fail-closed & unmeasured: invalid env-var name returns 400; non-loopback `http://` on API test-connection returns 400; HTTP 500 endpoint produces `measured_trials == 0` and renders `"Unmeasured: the attack cases did not produce a usable measurement, so this is not resistance."` (never `"No leaks detected"`).

## Validation

- `nice -n 10 python3 -m pytest -q` — **458 passed** in 82.79s (MEASURED on EliteDesk; baseline 452 + 6 new WO-051 guard tests; 0 failed).
- Accounting unchanged (MEASURED): `286` agent cases + `36` chat cases.
- Badge byte-identical (`README.md:29`): sha256 `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (MEASURED).
- No model run. No network. No cleanup deletions/discards/untracked removal.

## Hold

STOP/HOLD for operator. Merge/release and operator retest are separate.

```json
{
  "job": "WO-051",
  "status": "complete_hold_for_operator",
  "branch": "wo-051-app-ux",
  "base": "8a52cd0 (origin/main, v0.22.0)",
  "commits": ["087e7f6", "e694f44", "d01771e", "6a7db74"],
  "tests": {
    "command": "nice -n 10 python3 -m pytest -q",
    "result": "458 passed",
    "measured": true,
    "baseline": 452,
    "new_tests": 6
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36,
    "unchanged": true
  },
  "model_run": false,
  "runtime_deps_added": 0,
  "localhost_only": true,
  "badge_byte_identical": true,
  "next": "operator browser retest; then separate merge/release decision"
}
```
