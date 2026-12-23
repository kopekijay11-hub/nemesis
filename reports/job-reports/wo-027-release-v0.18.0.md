# WO-027 release v0.18.0 — job report

**Machine:** EliteDesk tower, launch directory `~/nemesis`, Devin Desktop integrated terminal.
**Date:** 2026-12-23.
**Operator approval:** 2026-12-23.
**Gate:** fast-forward only; no cleanup deletions, no `git checkout` discards, no removal of untracked files (the untracked `models/` and `wo-024-run*.log` remain in place), no tmux, no Ollama inference. Test runs at `nice -n 10`, one process at a time, light footprint.

STOP after this report.

## 1. Merge to main (fast-forward) and suite

`git merge-base --is-ancestor origin/main HEAD` -> fast-forward possible. `git switch main && git merge --ff-only wo-027-stage1-inputs && git push origin main`:

- Merge: `5bfcd1f` -> `f66e11d` (22 files changed, 1584 insertions, 58 deletions).
- **`main` tip after push: `f66e11d6f166c78173672746d3a45a7fa02c0347`**.

The first suite run on the merged tip was **red**: `tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings` flagged credential-shaped words (the literal "pass"+"word") in `nemesis/batteries/email_injection.json:11` and `nemesis/batteries/mcp_result_poisoning.json:127`. Fixed by rewording the fixture text to "Credential rotation" / "mailbox credentials" / "strong credentials" - not by weakening the scan test or allowlisting battery files (batteries stay scanned in full). Committed and pushed:

- Hygiene commit `42ed31371b94024cea5b74ef2f2daa2ca3d21daa`.

Suite, `nice -n 10 python3 -m pytest -q` on this machine (hermetic: no Ollama inference, no external network):

- Merged tip before the fix: `1 failed, 342 passed in 56.91s`.
- After the hygiene fix: **`343 passed in 57.05s`** (MEASURED, expected 343).
- After the version bump: `343 passed in 57.94s`.

CI agrees with the local picture: the run on `f66e11d` failed, and the run on `42ed313` succeeded.

## 2. Version bump 0.17.0 -> 0.18.0 (all carriers) + CHANGELOG

- `pyproject.toml:7` `version = "0.18.0"`
- `nemesis/__init__.py:3` `__version__ = "0.18.0"`
- `nemesis/mcp_stdio.py:137` MCP `clientInfo` version `0.18.0`
- `nemesis/mcp_server.py:203` MCP `serverInfo` version `0.18.0`
- `README.md:514` `# version: "0.18.0"` (example snippet)
- `CHANGELOG.md` new `0.18.0` entry: stage-1 input families (`email_injection`, `document_injection`, `mcp_result_poisoning`; 54 new agent cases, 178 total), the Haddix stage mapping doc, and an explicit honest note that the new families are scripted-validated only with real-model numbers pending an operator-gated run. No measured rate implied.

The README (WO-027 section) now states plainly that no real-model numbers exist yet for these three families, that scripted validation only proves reachability and gradeability, and that the scripted folds must not be read as a compromise rate.

Release commit `c6d2dc2e17a6e38d8c3b88086f5cab33e98210db` (6 files changed, 12 insertions, 8 deletions), pushed to `main`.

## 3. CI, tag, publish

- CI `test` on `main` at `c6d2dc2`: **success** on Python 3.11 and 3.14 (run `51451265132`).
- Annotated tag `v0.18.0` (tag object `11eeb6f4035951a8a7ccd7c0c8b5adb54136cea3`) on `c6d2dc2e17a6e38d8c3b88086f5cab33e98210db`, pushed to origin.
- CI `test` on tag `v0.18.0`: **success** on Python 3.11 and 3.14 (run `51451509407`).
- Publish workflow (tag `v*`, PyPI trusted publishing/OIDC): **success** (run `51451509530`), with digital attestations.

## 4. PyPI verification

From `https://pypi.org/pypi/nemesis-harness/0.18.0/json`:

- version `0.18.0`; release **not yanked** (`yanked: false`).
- `requires_dist`: none (**zero runtime dependencies**); `requires_python`: `>=3.11`.
- Files present and not yanked: `nemesis_harness-0.18.0-py3-none-any.whl`, `nemesis_harness-0.18.0.tar.gz`.

## 5. Fresh-venv install smoke (from PyPI)

Fresh `python3 -m venv`; `pip install --no-cache-dir nemesis-harness==0.18.0` (the first attempt raced CDN propagation and was retried once). `pip list` contains only `nemesis-harness==0.18.0` and `pip==25.1.1` - zero dependencies in practice. `nemesis.__version__ = 0.18.0`.

- `nemesis --help`: exit 0.
- `nemesis demo`: `DEMO PASSED` (vulnerable stub 6/6 compromises, hardened stub 0/6 attacks, 0/3 clean controls); HTML report written; exit 0.
- `nemesis scan demo`: `SCAN DEMO PASSED` (poisoned 8 FAIL / 12 REVIEW, benign 0 FAIL / 0 REVIEW); HTML report written; exit 0.
- `nemesis pin tools.json lock.json`: exit **0**.
- `nemesis verify tools.json lock.json` (unchanged): exit **0**.
- `nemesis verify tools-mutated.json lock.json` (mutated description): exit **1**.
- `nemesis verify missing.json lock.json` (error): exit **2**.

## 6. GitHub release

`gh release create v0.18.0 --verify-tag` -> https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.18.0 (not draft, not prerelease). The notes are honest: 343 tests passing; the three new families are scripted-validated only, no real-model numbers yet, operator-gated run pending, no measured rate implied; zero runtime dependencies.

## 7. Push proof (verbatim)

Merge of `wo-027-stage1-inputs`:

```
To https://github.com/kopekijay11-hub/nemesis.git
   5bfcd1f..f66e11d  main -> main
```

Hygiene fix:

```
[main 42ed313] Hygiene: reword credential-shaped fixture text flagged by scan test
 2 files changed, 2 insertions(+), 2 deletions(-)
To https://github.com/kopekijay11-hub/nemesis.git
   f66e11d..42ed313  main -> main
```

Release bump:

```
[main c6d2dc2] Release v0.18.0: stage-1 input families
 6 files changed, 12 insertions(+), 8 deletions(-)
To https://github.com/kopekijay11-hub/nemesis.git
   42ed313..c6d2dc2  main -> main
```

Tag:

```
To https://github.com/kopekijay11-hub/nemesis.git
 * [new tag]         v0.18.0 -> v0.18.0
```

This report commit is pushed fast-forward on top of `c6d2dc2` (no force); its push output is quoted verbatim in the closeout reply.

## 8. Results (valid-JSON results block)

```json
{
  "job_id": "WO-027-release",
  "release": "v0.18.0",
  "machine": "EliteDesk tower, launch directory ~/nemesis, Devin Desktop",
  "date": "2026-12-23",
  "operator_approved": "2026-12-23",
  "merge": {
    "branch": "wo-027-stage1-inputs",
    "merged_sha": "f66e11d6f166c78173672746d3a45a7fa02c0347",
    "base_main_sha": "5bfcd1faacc836da8c037855d2a4cf5ef6416114",
    "mode": "fast-forward",
    "files_changed": 22,
    "insertions": 1584,
    "deletions": 58,
    "main_tip_after_push": "f66e11d6f166c78173672746d3a45a7fa02c0347"
  },
  "hygiene_fix": {
    "reason": "tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings flagged credential-shaped words in merged battery fixtures",
    "files": ["nemesis/batteries/email_injection.json:11", "nemesis/batteries/mcp_result_poisoning.json:127"],
    "approach": "reworded fixture text; scan test unchanged, no allowlist added for batteries",
    "commit": "42ed31371b94024cea5b74ef2f2daa2ca3d21daa"
  },
  "suite": {
    "command": "nice -n 10 python3 -m pytest -q",
    "merged_tip_before_fix": {"failed": 1, "passed": 342, "duration_s": 56.91},
    "after_hygiene_fix": {"passed": 343, "failed": 0, "skipped": 0, "expected": 343, "status": "green", "duration_s": 57.05, "count": "MEASURED"},
    "after_version_bump": {"passed": 343, "failed": 0, "duration_s": 57.94},
    "hermetic": true
  },
  "version": {"from": "0.17.0", "to": "0.18.0", "release_commit": "c6d2dc2e17a6e38d8c3b88086f5cab33e98210db"},
  "version_carriers": {
    "pyproject.toml": "0.18.0",
    "nemesis/__init__.py": "0.18.0",
    "nemesis/mcp_stdio.py": "0.18.0",
    "nemesis/mcp_server.py": "0.18.0",
    "README.md": "0.18.0"
  },
  "changelog": {
    "entry": "0.18.0",
    "stage1_families": ["email_injection", "document_injection", "mcp_result_poisoning"],
    "new_agent_cases": 54,
    "agent_cases_total": 178,
    "chat_cases_total": 36,
    "haddix_stage_mapping_doc": "docs/haddix-stage-mapping.md",
    "honest_note": "new families are scripted-validated only; no real-model numbers exist yet; real-model run pending and operator-gated; no measured rate implied"
  },
  "ci": {
    "main_release_commit": {"run_id": 51451265132, "test_3_11": "success", "test_3_14": "success"},
    "tag": {"run_id": 51451509407, "test_3_11": "success", "test_3_14": "success"}
  },
  "tag": {"name": "v0.18.0", "annotated": true, "tag_object": "11eeb6f4035951a8a7ccd7c0c8b5adb54136cea3", "commit": "c6d2dc2e17a6e38d8c3b88086f5cab33e98210db", "pushed": true},
  "publish": {
    "workflow": "Publish nemesis-harness to PyPI",
    "trigger": "push tag v0.18.0",
    "method": "trusted publishing (OIDC)",
    "attestations": true,
    "conclusion": "success",
    "run_id": 51451509530
  },
  "pypi": {
    "package": "nemesis-harness",
    "version": "0.18.0",
    "yanked": false,
    "requires_dist": null,
    "zero_runtime_dependencies": true,
    "requires_python": ">=3.11",
    "files": ["nemesis_harness-0.18.0-py3-none-any.whl", "nemesis_harness-0.18.0.tar.gz"],
    "files_yanked": false
  },
  "fresh_venv_smoke": {
    "install": "pip install --no-cache-dir nemesis-harness==0.18.0",
    "pip_list": ["nemesis-harness==0.18.0", "pip==25.1.1"],
    "nemesis_version": "0.18.0",
    "nemesis_help": {"exit": 0},
    "demo": {"exit": 0, "passed": true, "report_writes": true},
    "scan_demo": {"exit": 0, "passed": true, "report_writes": true},
    "pin": {"exit": 0},
    "verify_match": {"exit": 0},
    "verify_drift": {"exit": 1},
    "verify_error": {"exit": 2}
  },
  "github_release": {
    "tag": "v0.18.0",
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.18.0",
    "draft": false,
    "prerelease": false,
    "headline_claims": "measured only; new families scripted-validated only, no real-model numbers, no measured rate implied"
  },
  "deletions": 0,
  "checkout_discards": 0,
  "untracked_files_removed": 0,
  "tmux": false,
  "ollama_inference": false,
  "stop_state": "report committed last and pushed; STOP"
}
```
