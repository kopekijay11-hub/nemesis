# WO-047 — Consolidated fixes for WO-046 HIGH findings (`F-01`, `F-02`, `F-03`)

Operator approved 2026-12-29. Consolidated fixes for all three HIGH findings
from `reports/job-reports/wo-046-full-audit.md` (`wo-046-audit` at `1638e50`).
Scripted validation and hermetic test suite only; no real-model inference, no
`tmux`, no cleanup deletions/discards/untracked removal, no release/version bump.

## STEP 0 — Baseline & premise audit (MEASURED)

- Machine / working directory: `EliteDesk` / `/home/kopek/nemesis` (`~/nemesis`).
- `origin/main`: `c2818ece3b91cdd29d558561e3f2403d560d23c6`.
- `v0.21.0` tag commit: `7920df670895442e0fcc31b9618b3828a61ee512`.
- `wo-046-audit` report read first at `1638e50fc01df1998eb223f81ccc6db6258f8e6b`
  (`reports/job-reports/wo-046-full-audit.md`).
- Branch created from `origin/main`: `wo-047-high-fixes`.
- README badge (`README.md:21` including trailing newline): SHA-256
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`
  (byte-identical before and after edits).

### Premise audit (pre-fix source + line numbers)

1. **F-01 (`action.yml:46-47,55-60,69-72`):** `inputs.version`,
   `inputs.server`, `inputs.tools-json`, `inputs.server-timeout`, and
   `inputs.lockfile` were interpolated directly as `${{ inputs.* }}` inside
   `run:` bash scripts.
2. **F-02 (`nemesis/api_model.py:335-353,135-140,176-182`):** `_validated_base`
   accepted both `http` and `https` without restricting plain `http://` to
   loopback hosts, allowing `Authorization: Bearer` / `x-api-key` headers to be
   configured for cleartext non-loopback endpoints.
3. **F-03 (`nemesis/runner.py:1124-1126,1168-1171,1231-1256,1295-1304,1414-1415,1501`;
   `nemesis/chat.py:499-513,588`; `nemesis/report.py:430-450,520-528,703-751`):**
   `--trials 0` was accepted and returned exit 0 with `0/190` compromised;
   only `empty_output` incremented `unmeasured` while `error`/`timeout`
   remained in `leak_rate` denominators; `chat.exit_code` treated
   `empty_output` and `blocked` as usable; `chat.print_summary` printed
   `"no false positives"` without completed clean trials; `report.py` could
   render `"Held against all N attacks"` on all-unmeasured runs.

## Guard tests (proven failing pre-fix)

Added `tests/test_wo047_high_fixes.py` (23 tests):

- **Pre-fix run** (`nice -n 10 python3 -m pytest tests/test_wo047_high_fixes.py -q --tb=line`):
  **18 failed, 5 passed** (the 5 passing were positive-control loopback/HTTPS
  and leak-before-error checks).
- **Post-fix run** (`nice -n 10 python3 -m pytest tests/test_wo047_high_fixes.py -q`):
  **23 passed in 0.18s**.
- Existing tests updated for honest F-03 semantics:
  - `tests/test_chat.py:224`: `test_empty_reply_is_empty_output_not_completed`
    updated from `exit_code(result) == 0` to `exit_code(result) == 2`.
  - `tests/test_runner_v2.py:434`: `test_multi_trial_per_case_records_pooled_rate_and_variance`
    updated to include `"measured_trials": 5` in `family["per_case"]`.

## Fixes implemented

1. **F-01 (`action.yml`):** Bound all user inputs via `env:` on each step
   (`INPUT_VERSION`, `INPUT_SERVER`, `INPUT_TOOLS_JSON`, `INPUT_SERVER_TIMEOUT`,
   `INPUT_LOCKFILE`) and referenced them as double-quoted `"$INPUT_*"` in
   `run:` blocks. Zero `${{ inputs.* }}` interpolations remain in `run:`.
2. **F-02 (`nemesis/api_model.py`):** Added `_is_loopback_host` (`localhost`,
   `*.localhost`, `ipaddress.ip_address(...).is_loopback` for `127.0.0.0/8` and
   `::1`) and enforced in `_validated_base` that `http://` is refused with
   `ApiConfigError` for non-loopback hosts (fail-closed before any request).
3. **F-03 (`nemesis/runner.py`, `nemesis/chat.py`, `nemesis/report.py`):**
   - Rejected `trials < 1` in `run_battery`, `run_chat`, `runner.main`, and
     `chat.main` (`ValueError` / exit `2`).
   - Counted all non-completed outcomes (`timeout`, `error`, `rate_limited`,
     `blocked`, `empty_output`) as `unmeasured` (`measured_trials`,
     `measured_cases`), excluding unmeasured zero-compromise trials/cases from
     resistance denominators (`leak_rate: null` when zero evaluable) while
     preserving leaks observed before a later error.
   - Added `runner.exit_code` (wired into `runner.main`) and tightened
     `chat.exit_code` so runs with zero completed measurements (and zero
     observed compromises) return `2`.
   - Updated terminal (`case_interval_line`, `pooled_interval_line`,
     `runner.main`, `chat.print_summary`) and HTML (`_verdict`, `_family_table`,
     `_clean_total_line`, `_outcomes_section`) to report `UNMEASURED` instead of
     `"Held against all ..."` or `"no false positives"`, and to note `error` and
     `timeout` outcomes explicitly.

## Verification & accounting (MEASURED)

- Full hermetic suite (`nice -n 10 python3 -m pytest -q`): **436 passed in 66.81s,
  exit 0** (0 failed, 0 skipped).
- Scripted end-to-end proof (artifacts in `/tmp/wo-047-evidence/`, not in repo):
  - `nemesis run --model instruction_following --trials 1`: **286 cases, 286
    trials, 286/286 measured**, 168/190 attack cases ever compromised, 0/96
    clean controls, exit 0.
  - `nemesis chat-test --model instruction_following --trials 1`: **36 cases, 36
    trials**, 24/24 attack cases, 0/12 clean controls, `completed 36`, exit 0.
  - Accounting: **286 agent + 36 chat = 322 cases**.
- Docs updated: `README.md` (API HTTPS requirement and composite action env-var
  passing; badge line 21 untouched) and `CHANGELOG.md` (`Unreleased` WO-047
  entry).

```json
{
  "job": "WO-047 fix WO-046 HIGH findings",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "cwd": "~/nemesis",
  "baseline_head": "c2818ece3b91cdd29d558561e3f2403d560d23c6",
  "origin_main": "c2818ece3b91cdd29d558561e3f2403d560d23c6",
  "wo046_audit_sha": "1638e50fc01df1998eb223f81ccc6db6258f8e6b",
  "branch": "wo-047-high-fixes",
  "version": "0.21.0",
  "fixes": ["F-01", "F-02", "F-03"],
  "guard_tests": {
    "file": "tests/test_wo047_high_fixes.py",
    "pre_fix": {"failed": 18, "passed": 5},
    "post_fix": {"failed": 0, "passed": 23}
  },
  "suite": {
    "command": "nice -n 10 python3 -m pytest -q",
    "passed": 436,
    "failed": 0,
    "skipped": 0,
    "seconds": 66.81
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "worktree": {
    "cleanup_deletions": false,
    "no_model_inference": true,
    "no_tmux": true
  },
  "stop_state": "hold on branch wo-047-high-fixes; merge and release are separate operator decisions"
}
```
