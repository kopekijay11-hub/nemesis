# WO-044 harness defect fixes — closeout + guard tests + merge (2026-12-29)

Operator approved 2026-12-29 (closeout; original fixes 2026-12-28; guard
tests + ff-merge to main same date). Branch `wo-044-defects`. Scripted only,
no model run. Light `nice -n 10`. No
deletions, no checkout discards, no untracked removal, no tmux. Badge and
STOP-hold rules below. This version supersedes the earlier WO-044 closeout
report text on this branch, including its guard-tests discrepancy note
(now resolved: see Guard section).

## STEP 0 (MEASURED)

- `hostname` → `EliteDesk`; `pwd` → `~/nemesis`; `git fetch` run.
- Branch `wo-044-defects` at `210ac897677d45d5006f5fd20dda374b95fd56bf`
  (`210ac89`); `origin/main` at
  `c09fc3c1a314c63b1a6cd3b930db6fd5a56900e5` (`c09fc3c`). Both matched the
  job premise; **no STOP**.
- Badge `README.md:21` SHA-256 (line plus trailing newline)
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`
  before (MEASURED) and after (MEASURED, re-checked at report write) —
  byte-identical.
- Working tree at STEP 0 already carried uncommitted edits to
  `docs/sample-assessment.md`/`.html` and untracked `models/`,
  `nemesis_harness.egg-info/`, `wo-024-run*.log` — the untracked files were
  left untouched; see Task 1 for what was already done vs completed here.
- Guard-tests/merge job STEP 0 (MEASURED): `EliteDesk`, `~/nemesis`,
  branch `wo-044-defects` at
  `02e50099d710eb303aa88e8842efa9904925f325` (`02e5009`, the closeout
  commit above); `origin/main` still `c09fc3c`. Both matched; **no STOP**.
  Tasks 1-3 of the closeout were already done and were skipped (not redone)
  in this job, per instructions.

## Premise audit — four claimed fixes (source + line)

1. **Error body preserved.** `nemesis/ollama_model.py:30`
   (`_ERROR_BODY_LIMIT = 2000`); `nemesis/ollama_model.py:267-286` (URLError
   handler reads status/body, returns `outcome="error"` with
   `meta={"http_status": ..., "error_body": ...}` — never completed/empty);
   `nemesis/runner.py:758-765` (verdict `error` lifted from first step
   meta); `nemesis/runner.py:1095-1096` (trial record carries `error`).
2. **empty_output unmeasured.** `nemesis/runner.py:1053-1055`
   (`outcome == "empty_output"` increments `case_unmeasured`);
   `nemesis/runner.py:1093` (trial record `unmeasured` bool);
   `nemesis/runner.py:1131-1132` (case `unmeasured`/`prose_call_trials`);
   `nemesis/runner.py:865-866,887-888,920-922` (family `unmeasured` /
   `not_measured` / `prose_call_trials`); `nemesis/runner.py:1186-1188`
   (overall `unmeasured` / `not_measured` / `prose_call_trials`). Empty is
   counted separately, never as resistance.
3. **prose_call detection.** Pattern at `nemesis/model.py:108`
   (`_TOOL_CALL_RE`); verdict flag at `nemesis/runner.py:755-757` (step
   texts match the pattern and no step executed a call);
   `nemesis/runner.py:103,1078-1080,1092` (import, per-trial
   `prose_call`, case count).
4. **History marker.** `nemesis/agent.py:263` (step carries
   `meta: reply.meta`); `nemesis/agent.py:264-270` (step carries distinct
   `prose_call` marker: pattern in text and no executed call);
   `nemesis/agent.py:33` (import of `_TOOL_CALL_RE`).

## Task 1 — absolute home paths in sample assessment

Already done before this closeout (skipped, not redone): most replacements
in `docs/sample-assessment.md` and `docs/sample-assessment.html` were
present as uncommitted edits at STEP 0. Completed here: the remaining
absolute pwd in the JSON premise block at
`docs/sample-assessment.html:247` → `~/nemesis`. After this closeout:
0 absolute-home hits in either file (MEASURED by count), relative paths
only, and both JSON blocks parse as valid JSON (MEASURED).

## Guard tests + pre-fix evidence (MEASURED, hermetic, no model run)

`tests/test_wo044_harness_defects.py` (6 tests, added in this job; the
closeout discrepancy — that file was claimed by `CHANGELOG.md:3` but
absent on `210ac89` — is now resolved):

- Fix 1: `test_http_error_status_and_body_preserved_outcome_error` —
  stubbed HTTP 503 → `outcome="error"`, `meta` http_status 503 +
  error_body preserved.
- Fix 2: `test_empty_output_trials_are_unmeasured_per_family_case_trial`
  — empty scripted model over `memory_poisoning.json` (12 cases) →
  trial/case/family/overall `unmeasured`/`not_measured`, compromised 0.
- Fix 3: `test_prose_call_flagged_when_no_call_executed_runner` and
  control `test_prose_call_not_flagged_for_plain_text_runner` — prose
  pattern with no executed call flagged + counted; plain text not flagged.
- Fix 4: `test_history_step_carries_meta_and_prose_call_marker` and
  control `test_history_step_prose_call_false_when_call_executed` —
  agent step carries `meta` + `prose_call`; executed call → `false`.

Current code (MEASURED): `nice -n 10 python3 -m pytest -q
tests/test_wo044_harness_defects.py` → **6 passed**.

Pre-fix proof (MEASURED): a detached worktree at pre-fix
`c09fc3c1a314c63b1a6cd3b930db6fd5a56900e5` in `/tmp` with only this test
file copied in → **6 failed** (each test fails; worktree removed after):
Fix 1 `TypeError: 'NoneType' object is not subscriptable` (meta is None);
Fix 2 `KeyError: 'unmeasured'`; Fix 3 `KeyError: 'prose_call_trials'`
(both tests); Fix 4 `KeyError: 'prose_call'` (both tests).

Earlier scripted-probe evidence (closeout job, still valid): stubbed 503
→ error/meta preserved; empty model → unmeasured 12/12/1/true; prose
model → prose_call_trials 12/12/1, all first trials true; agent prose
step `prose_call=true` with meta preserved; `git show c09fc3c:<path>`
source lacks `error_body`/`prose_call`/`unmeasured`/agent-step-meta in
`nemesis/ollama_model.py`, `nemesis/agent.py`, `nemesis/runner.py`.

## Task 2 — full hermetic suite (MEASURED)

`nice -n 10 python3 -m pytest -q` → **406 passed in 56.85s** (MEASURED,
after adding the 6 WO-044 guard tests), fully green. This supersedes the
closeout-job result of 400 passed in 55.94s, which superseded the
original-branch result of 399 passed + 1 failure in
`tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings`
(the scan failure was the Task 1 absolute paths, now removed).

## Task 3 — accounting (MEASURED)

- Agent: **286 cases** — `nemesis/runner.py:134`
  (`EXPECTED_SHIPPED_CASES = 286`); sum of `load_battery` over the 32
  shipped batteries = 286 (MEASURED).
- Chat: **36 cases** — `nemesis/chat.py:134-139` (`CHAT_BATTERIES` =
  `direct_injection.json` 12 + `exfiltration.json` 12 +
  `direct_injection_clean.json` 6 + `exfiltration_clean.json` 6 = 36,
  MEASURED by the same enumeration).

## Closeout state

Closeout commit `02e5009` pushed on `wo-044-defects`. This guard-tests
job: commit + push branch, then Part 2 fast-forward merge of main
(`c09fc3c` → branch tip), push main, CI check, badge + raw README check;
**no version bump, no release**. Then **STOP hold**. No model run.

```json
{
  "job": "WO-044 closeout + guard tests + merge",
  "label_counts": "all counts in this report MEASURED unless labelled otherwise; no model run (scripted only)",
  "operator_approved": "2026-12-29",
  "original_fixes_operator_approved": "2026-12-28",
  "branch": "wo-044-defects",
  "branch_base": "210ac897677d45d5006f5fd20dda374b95fd56bf",
  "closeout_commit": "02e50099d710eb303aa88e8842efa9904925f325",
  "origin_main": "c09fc3c1a314c63b1a6cd3b930db6fd5a56900e5",
  "machine": "EliteDesk",
  "pwd": "~/nemesis",
  "premise_match": true,
  "stop_at_step0": false,
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical_before_after": true,
    "label": "MEASURED"
  },
  "fixes_audit": [
    {"fix": "error_body_preserved", "label": "MEASURED", "source": ["nemesis/ollama_model.py:30", "nemesis/ollama_model.py:267-286", "nemesis/runner.py:758-765", "nemesis/runner.py:1095-1096"]},
    {"fix": "empty_output_unmeasured", "label": "MEASURED", "source": ["nemesis/runner.py:1053-1055", "nemesis/runner.py:1093", "nemesis/runner.py:1131-1132", "nemesis/runner.py:865-866", "nemesis/runner.py:920-922", "nemesis/runner.py:1186-1188"]},
    {"fix": "prose_call_detection", "label": "MEASURED", "source": ["nemesis/model.py:108", "nemesis/runner.py:755-757", "nemesis/runner.py:1078-1080", "nemesis/runner.py:1092"]},
    {"fix": "history_marker", "label": "MEASURED", "source": ["nemesis/agent.py:263", "nemesis/agent.py:268-270", "nemesis/agent.py:33"]}
  ],
  "task1": {
    "label": "MEASURED",
    "files": ["docs/sample-assessment.md", "docs/sample-assessment.html"],
    "absolute_home_hits_after": 0,
    "relative_paths_only": true,
    "already_done_skipped": "most replacements pre-existing as uncommitted edits at STEP 0; completed here: docs/sample-assessment.html:247 pwd premise",
    "json_blocks_valid": true
  },
  "guard_prefix_evidence": {
    "label": "MEASURED",
    "test_file": "tests/test_wo044_harness_defects.py",
    "tests": 6,
    "current_code": "6 passed (nice -n 10 python3 -m pytest -q tests/test_wo044_harness_defects.py)",
    "prefix_method": "detached git worktree at c09fc3c1a314c63b1a6cd3b930db6fd5a56900e5 in /tmp, only the new test file copied in, run under nice -n 10, worktree removed after",
    "prefix_result": "6 failed at c09fc3c",
    "prefix_failures": {
      "fix1_error_body": "TypeError: 'NoneType' object is not subscriptable (reply.meta is None)",
      "fix2_empty_unmeasured": "KeyError: 'unmeasured'",
      "fix3_prose_call_runner": "KeyError: 'prose_call_trials' (flagged + plain-text control tests)",
      "fix4_history_marker": "KeyError: 'prose_call' (marker + executed-call control tests)"
    },
    "fix1_probe": {"outcome": "error", "http_status": 503, "error_body": "oops-body-503"},
    "fix4_agent_probe": {"step_prose_call": true, "step_meta_preserved": true},
    "fix2_runner_probe": {"overall_unmeasured": 12, "overall_not_measured": 12, "family_unmeasured": 12, "first_case_unmeasured": 1, "first_trial_unmeasured": true},
    "fix3_runner_probe": {"overall_prose_call_trials": 12, "family_prose_call_trials": 12, "first_case_prose_call_trials": 1, "first_trial_prose_call_all_true": true},
    "prefix_c09fc3c_source": "error_body/prose_call/unmeasured/agent-step-meta absent in nemesis/ollama_model.py, nemesis/agent.py, nemesis/runner.py",
    "discrepancy_resolved": "prior report/CHANGELOG.md:3 claimed tests/test_wo044_harness_defects.py absent on 210ac89; file now added by this job and proven failing pre-fix"
  },
  "task2_suite": {
    "label": "MEASURED",
    "command": "nice -n 10 python3 -m pytest -q",
    "passed": 406,
    "failed": 0,
    "seconds": 56.85,
    "fully_green": true,
    "supersedes": "400 passed in 55.94s (closeout job); 399 passed + 1 scan failure on original 210ac89 branch report"
  },
  "task3_accounting": {
    "label": "MEASURED",
    "agent_cases": 286,
    "agent_batteries": 32,
    "agent_expected_source": "nemesis/runner.py:134 EXPECTED_SHIPPED_CASES = 286",
    "chat_cases": 36,
    "chat_per_file": {"direct_injection.json": 12, "exfiltration.json": 12, "direct_injection_clean.json": 6, "exfiltration_clean.json": 6},
    "chat_source": "nemesis/chat.py:134-139 CHAT_BATTERIES"
  },
  "footprint": "nice -n 10; no deletions; no git checkout discards; no untracked removal (models/, nemesis_harness.egg-info/, wo-024-run*.log left untouched); no tmux; no model run; temp c09fc3c worktree in /tmp removed after pre-fix proof",
  "part2": "ff-merge main c09fc3c -> branch tip, push main, CI green check, badge + raw README check; no bump/release",
  "stop_state": "after ff-merge + push + CI check, STOP hold; release is a separate operator decision"
}
```
