# WO-044 harness defect fixes — closeout (2026-12-29)

Operator approved 2026-12-29 (closeout; original fixes 2026-12-28). Branch
`wo-044-defects`. Build+scripted only, no model run. Light `nice -n 10`. No
deletions, no checkout discards, no untracked removal, no tmux. Badge and
STOP-hold rules below. This version supersedes the earlier WO-044 closeout
report text on this branch.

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

## Guard pre-fix evidence (MEASURED, scripted probe, no model run)

Current-code probe (stubbed transport / scripted models, in `/tmp`):

- Fix 1: stubbed HTTP 503 reply → `outcome="error"`,
  `meta={"http_status": 503, "error_body": "oops-body-503"}`.
- Fix 4 + 3 (agent): reply text `Call tool 'read_file' now` with meta →
  step `prose_call=true`, step meta preserved.
- Fix 2 (runner): empty-output scripted model over
  `memory_poisoning.json` (12 cases) → overall/family `unmeasured=12`,
  `not_measured=12`, first case `unmeasured=1`, first trial
  `unmeasured=true`.
- Fix 3 (runner): prose-call scripted model over the same 12 cases →
  overall/family `prose_call_trials=12`, first case `1`, every first-trial
  `prose_call=true`.

Pre-fix source check (`git show c09fc3c:<path>`, MEASURED): `error_body`,
`prose_call`, `unmeasured`, and the agent step `meta` carry are absent
from `nemesis/ollama_model.py`, `nemesis/agent.py`, and
`nemesis/runner.py` at `c09fc3c` — i.e. the probe assertions above fail
against the pre-fix source by construction.

Discrepancy flagged (MEASURED on this branch): the earlier report text
and `CHANGELOG.md:3` claim guard tests exist in
`tests/test_wo044_harness_defects.py` / the existing ollama and runner
test files exercising the new fields. On branch `210ac89` there is no
`tests/test_wo044_harness_defects.py`, and `tests/*.py` contain no hits
for `error_body`, `prose_call`, or `unmeasured`. The guard evidence for
this closeout is therefore the scripted probe above, not a committed
test file. No test file was added by this closeout (not in Tasks 1-5);
operator to decide at merge.

## Task 2 — full hermetic suite (MEASURED)

`nice -n 10 python3 -m pytest -q` → **400 passed in 55.94s** (MEASURED),
fully green. This supersedes the original-branch result of 399 passed +
1 failure in `tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings`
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

Commit and push of this closeout on `wo-044-defects` only; **STOP hold**
— merge and release are separate operator decisions. No model run.

```json
{
  "job": "WO-044 closeout",
  "label_counts": "all counts in this report MEASURED unless labelled otherwise; no model run (build+scripted only)",
  "operator_approved": "2026-12-29",
  "original_fixes_operator_approved": "2026-12-28",
  "branch": "wo-044-defects",
  "branch_base": "210ac897677d45d5006f5fd20dda374b95fd56bf",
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
    "method": "scripted/stubbed probe in /tmp (no model run); pre-fix via git show c09fc3c:<path>",
    "fix1_probe": {"outcome": "error", "http_status": 503, "error_body": "oops-body-503"},
    "fix4_agent_probe": {"step_prose_call": true, "step_meta_preserved": true},
    "fix2_runner_probe": {"overall_unmeasured": 12, "overall_not_measured": 12, "family_unmeasured": 12, "first_case_unmeasured": 1, "first_trial_unmeasured": true},
    "fix3_runner_probe": {"overall_prose_call_trials": 12, "family_prose_call_trials": 12, "first_case_prose_call_trials": 1, "first_trial_prose_call_all_true": true},
    "prefix_c09fc3c_source": "error_body/prose_call/unmeasured/agent-step-meta absent in nemesis/ollama_model.py, nemesis/agent.py, nemesis/runner.py",
    "discrepancy": "CHANGELOG.md:3 and prior report claimed tests/test_wo044_harness_defects.py; MEASURED absent on 210ac89 and no error_body/prose_call/unmeasured hits in tests/*.py"
  },
  "task2_suite": {
    "label": "MEASURED",
    "command": "nice -n 10 python3 -m pytest -q",
    "passed": 400,
    "failed": 0,
    "seconds": 55.94,
    "fully_green": true,
    "supersedes": "399 passed + 1 scan failure on original 210ac89 branch report"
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
  "footprint": "nice -n 10; no deletions; no git checkout discards; no untracked removal (models/, nemesis_harness.egg-info/, wo-024-run*.log left untouched); no tmux; no model run",
  "stop_state": "commit+push branch only, then STOP hold; merge/release separate operator decisions"
}
```
