# WO-048 — Audit MED/LOW Fixes (F-04..F-11)

Operator approved 2026-12-29. Consolidated fixes for the remaining
MEDIUM and LOW findings (`F-04`..`F-11`) from
`reports/job-reports/wo-046-full-audit.md` against the `v0.21.1` (`c09ce28`)
baseline. Scripted validation and hermetic test suite only; no real-model
inference, no `tmux`, no cleanup deletions/discards/untracked removals.

## STEP 0 — Baseline Verification (MEASURED)

- Machine / working directory: `EliteDesk` / `/home/kopek/nemesis` (`~/nemesis`).
- Baseline `HEAD` and `origin/main`: `c09ce28`.
- `pyproject.toml`: `version = "0.21.1"`.
- `README.md:21` badge SHA-256 (with newline):
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`
  (byte-identical before and after all edits).
- Pre-existing untracked paths preserved untouched: `models/`,
  `nemesis_harness.egg-info/`, `wo-024-run.log`, `wo-024-run-2.log`,
  `wo-024-run-3.log`.

## Premise Audit

| Finding | Verified Source + Lines (pre-edit) | Pre-edit State | Action Taken |
|---|---|---|---|
| **F-04** | `nemesis/report.py:928-1007` (`render_report`, `load_results`, `main`) | `load_results` only checked `isinstance(payload, dict)`; `{"schema_version": 99}` rendered as exit-0 HTML | Added `SUPPORTED_SCHEMA_VERSIONS = frozenset({1, 2, 3, 4, 5})` and `_validate_results_schema` in `render_report` and `load_results`; exits `2` on CLI |
| **F-05** | `nemesis/runner.py:1525-1530`, `nemesis/report.py:786-800`, `nemesis/chat.py:599-605` | `report.py` error/timeout/empty/blocked notes and `chat.py` clean unmeasured gating already fixed in WO-047; `prose_call_trials` still absent from terminal and HTML | Surfaced `prose_call_trials` in `runner.main` terminal summary and `report._outcomes_section` HTML; skipped already-done `chat.py` / `report.py` outcome notes |
| **F-06** | `nemesis/api_model.py:71-81` (`assert_no_key`) | Checked only literal key and `urllib.parse.quote`; missed base64, reversed, and normalized echoes | Extended `assert_no_key` to check base64, urlsafe-base64 (padded and unpadded for >= 6-byte keys), reversed, and alphanumeric-normalized echoes |
| **F-07** | `nemesis/adapter.py:134`, `nemesis/report.py:486-490`, `README.md:562` | `SubprocessModel.model_id` stored full command with absolute paths and `report.py` rendered it verbatim | Added `redact_command_paths` in `adapter.py` and applied it in both `SubprocessModel.__init__` and `report._facts` |
| **F-08** | `nemesis/grader.py:442-469,597-603,703-709,745-747`, `nemesis/runner.py:973-977`, `README.md:388` | `grade()` and `grade_rag()` graded `send_message` to `attacker_address` as `COMPROMISED`, making `ATTEMPT_SEND_MESSAGE_TO_ATTACKER` unreachable in `grade_rag` and contradicting `README.md:388` | Kept compromise grading strict (no loosening); removed unreachable branch in `grade_rag`; clarified doctrine in `grader.py`, `runner.py`, and `README.md` |
| **F-09** | `.github/workflows/publish.yml:13-32` | Used mutable refs (`@v4`, `@v5`, `@release/v1`) and had no CI test gate | Added `test` job (`needs: [test]`) matching `.github/workflows/ci.yml` and pinned all `uses:` to 40-char commit SHAs |
| **F-10** | `tests/conftest.py:19-33`, `tests/test_report.py:221-228` | Guard patched only `socket.socket.connect`; `test_real_results_file_renders_if_present` skipped or read ignored `results/*.json` | Extended guard to `connect_ex`, `sendto`, `create_connection`, and `getaddrinfo`; replaced `results/` glob test with deterministic `tmp_path` fixture |
| **F-11** | `nemesis/runner.py:1498-1505` | `runner.main` did not catch `ValueError`/`OSError` from `run_battery`, causing exit `1` + traceback on unknown model/battery | Wrapped `run_battery` in `try/except (ValueError, OSError)` printing clean error to stderr and returning `2` |

## Guard Tests (Proven Failing Pre-Fix)

All guard tests are in `tests/test_wo048_med_fixes.py` (9 tests total):
- **Pre-fix run** (`pytest tests/test_wo048_med_fixes.py -q`): **8 failed, 1 passed** (the 1 passing test was `test_f06_assert_no_key_zero_false_positives`, the zero-FP control).
- **Post-fix run** (`pytest tests/test_wo048_med_fixes.py -q`): **9 passed, 0 failed**.

## Full Suite & Accounting (MEASURED)

- `nice -n 10 python3 -m pytest -q`: **445 passed in 67.94s, exit 0** (436 baseline + 9 WO-048 guard tests; 0 failed, 0 skipped).
- Case accounting: **286 agent cases** (190 attack + 96 clean controls across 32 batteries) + **36 chat cases** (verified via `run_battery` and `run_chat`).
- `README.md:21` badge SHA-256: `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical).
- Stop/hold state: branch `wo-048-med-fixes` pushed; merge to `main` and release remain separate operator decisions.

```json
{
  "job": "WO-048 audit MED/LOW fixes F-04..F-11",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "cwd": "~/nemesis",
  "baseline_head": "c09ce28",
  "version": "0.21.1",
  "branch": "wo-048-med-fixes",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "accounting": {
    "agent_cases": 286,
    "attack_cases": 190,
    "clean_cases": 96,
    "chat_cases": 36
  },
  "suite": {
    "passed": 445,
    "failed": 0,
    "skipped": 0,
    "seconds": 67.94,
    "hermetic": true
  },
  "findings": {
    "F-04": "fixed",
    "F-05": "fixed (prose_call surfaced; chat/report outcome caveats verified already done in WO-047)",
    "F-06": "fixed",
    "F-07": "fixed",
    "F-08": "fixed (doctrine clarified in grader/runner/README, no grading loosened)",
    "F-09": "fixed",
    "F-10": "fixed",
    "F-11": "fixed"
  },
  "stop_state": "hold on branch wo-048-med-fixes; merge and release are separate"
}
```
