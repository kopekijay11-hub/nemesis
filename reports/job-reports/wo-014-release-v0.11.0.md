# WO-014 Release - v0.11.0 to PyPI

**Date:** 2026-12-19
**Branch:** main
**Operator:** Joshua Normandin. **Status:** Complete.

## Step 0 - Merge state and suite

- `git fetch origin`; tips observed: `origin/main` = `a43e1549595398a5e6260b48f4c62b88195c12b6` (the WO-014 job report), equal to the local `main` and to the WO-014 branch tip.
- **State found: already merged.** The operator fast-forwarded main before this job; no merge commit exists, no force, rebase or checkout discard was used, no branch was deleted.
- Suite on main before any release change: `.venv/bin/python -m pytest -q` -> **223 passed** (MEASURED, 51.21s), matching the expected 223.

## Release

### Version bump 0.10.0 -> 0.11.0

`grep -rn "0\.10\.0"` over the repo found four live locations (plus historical job reports and the CHANGELOG history entry, which were preserved):

| File | Change |
|---|---|
| `pyproject.toml:7` | `version = "0.11.0"` |
| `nemesis/mcp_stdio.py:132` | `clientInfo` version `0.11.0` |
| `nemesis/mcp_server.py:188` | `serverInfo` version `0.11.0` |
| `README.md:308` | action usage example version comment `0.11.0` |
| `CHANGELOG.md:13` | **preserved** (`## 0.10.0` historical entry untouched) |

One additional source version location, changed deliberately: `nemesis/__init__.py:3` carried the stale `__version__ = "0.1.0"` (it never carried 0.10.0; WO-013 left it as out of scope). It is now `0.11.0` so every source version string agrees with the released package.

A new `## 0.11.0` CHANGELOG entry records multi-trial reporting (schema 5, per-trial records, per-case frequencies, per-round variance), the 5-trial headline numbers for both models, the interval overlap and no-ordering-claim statement, the concentration of folds in specific cases (`mcp-08` 5/5 on both models), the no-seed / temperature-0-is-not-determinism caveat, 720/720 clean case-trials and 223 tests (MEASURED).

### Commit, CI, tag, publish

- Release commit `a3e2039f9d3453ad011cebc85e6dc6cb5c58403e` ("WO-014 release: bump to v0.11.0 (multi-trial measurement and variance reporting)") pushed to main.
- Push CI run `50505102869`: **success**; jobs `test (3.11)` success and `test (3.14)` success (MEASURED via `gh run view`).
- Annotated tag `v0.11.0` created on `a3e2039` and pushed (tag object `50765b3866c8bfa04b5364f20cd0f6d875fd871a`). Tag target: `a3e2039f9d3453ad011cebc85e6dc6cb5c58403e`.
- Publish workflow run `50505287952` ("Publish nemesis-harness to PyPI", OIDC trusted publishing, no tokens): **success**; job `build-and-publish` succeeded, uploading `nemesis_harness-0.11.0-py3-none-any.whl` and `nemesis_harness-0.11.0.tar.gz` with digital attestations. The tag-triggered CI run `50505287982` also completed success (both 3.11 and 3.14).

## PyPI Verification (from PyPI itself)

Queried `https://pypi.org/pypi/nemesis-harness/0.11.0/json`:

- `nemesis-harness 0.11.0` present: yes; the package endpoint now reports it as the latest version (it briefly served 0.10.0 from cache right after upload).
- Files: `nemesis_harness-0.11.0-py3-none-any.whl` and `nemesis_harness-0.11.0.tar.gz`, both **not yanked**.
- Zero runtime dependencies: `requires_dist: null`. `requires_python: >=3.11`.

## Fresh-Venv Verification (outside the repo, from PyPI)

New venv at `/tmp/opencode/wo014/fresh-venv`:

- `pip install nemesis-harness==0.11.0`: PASS after one retry while the PyPI simple index cache caught up; `pip show` reports Version 0.11.0.
- `nemesis --help`: exit 0, usage lists run/chat-test/report/pin/verify.
- Scripted multi-trial run: `nemesis run --battery direct_injection.json --model instruction_following --trials 5 --out-dir /tmp/opencode/wo014/fresh-results` -> 12 cases, 60 trials, 60 compromised, Wilson 95% [0.940, 1.000]. Output shows per-case frequencies (every case 5/5) and the variance line `5 trials per case; per-round compromises ranged 12-12 of 12.` The results JSON is schema 5 with per-case `trial_records` and per-family `variance`.
- Pin/verify exit codes:
  - `nemesis pin tools.json approved.lock.json` -> exit **0** (`manifest_hash: 2d610fbf78406ac9bdbac13a0ada3a7cb244eebcc7a7773e5c70b8d945fbd551`);
  - `nemesis verify tools.json approved.lock.json` (unchanged) -> exit **0**, `status: match`;
  - `nemesis verify` after a description-only edit -> exit **1**, `status: drift`, `changed tool: read_file [description_only]`;
  - `nemesis verify missing.json approved.lock.json` -> exit **2**, `error: [Errno 2] No such file or directory`.

## GitHub Release

`gh release create v0.11.0`: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.11.0

Notes carry the multi-trial headline (qwen3:8b MCP 10/60, memory 8/60, chat direct 5/60, chat exfil 0/60; llama3.1:8b MCP 5/60, memory 4/60, chat direct 4/60, chat exfil 0/60), state plainly that all attack-family intervals overlap so no ordering claim is made, note that folds concentrate in specific cases, and state that no seed is passed so temperature 0 is not determinism on this setup. No superlative or attribution language.

## Accounting

- Test command and count: `.venv/bin/python -m pytest -q` -> **223 passed** (MEASURED; CI 3.11 and 3.14 jobs green on both the main push and the tag).
- Agent-mode case accounting 106 and chat-mode 36 unchanged (MEASURED by the shipped tests and the fresh-venv run).
- Working tree after the release commit: clean except untracked `dist/`, `nemesis_harness.egg-info/`. No cleanup deletions, no checkout discards, no `rm` of untracked files.

## Machine-readable summary

```json
{
  "job_id": "WO-014-release",
  "title": "Release v0.11.0 to PyPI",
  "branch": "main",
  "merge_state_found": "already merged: origin/main == origin/wo-014-multi-trial == a43e1549595398a5e6260b48f4c62b88195c12b6",
  "merge_action_taken": "none (fetch and checkout main only); no merge commit, no force, no rebase",
  "main_tip_sha_at_report_write": "a3e2039f9d3453ad011cebc85e6dc6cb5c58403e",
  "note": "this job report is committed last, so the main tip after it differs from the SHA recorded here",
  "release_commit_sha": "a3e2039f9d3453ad011cebc85e6dc6cb5c58403e",
  "tag": "v0.11.0",
  "tag_object_sha": "50765b3866c8bfa04b5364f20cd0f6d875fd871a",
  "tag_target_sha": "a3e2039f9d3453ad011cebc85e6dc6cb5c58403e",
  "ci_runs": [
    {"run_id": 50505102869, "trigger": "push main", "conclusion": "success", "jobs": [{"name": "test (3.11)", "conclusion": "success"}, {"name": "test (3.14)", "conclusion": "success"}]},
    {"run_id": 50505287982, "trigger": "push tag v0.11.0", "conclusion": "success", "jobs": [{"name": "test (3.11)", "conclusion": "success"}, {"name": "test (3.14)", "conclusion": "success"}]}
  ],
  "publish_run": {"run_id": 50505287952, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success", "method": "OIDC trusted publishing, no tokens", "uploaded": ["nemesis_harness-0.11.0-py3-none-any.whl", "nemesis_harness-0.11.0.tar.gz"]},
  "pypi_verification": {
    "package": "nemesis-harness",
    "version_present": "0.11.0",
    "latest_on_pypi": "0.11.0",
    "yanked": false,
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": ["nemesis_harness-0.11.0-py3-none-any.whl", "nemesis_harness-0.11.0.tar.gz"]
  },
  "fresh_venv_checks": [
    {"check": "pip install nemesis-harness==0.11.0", "result": "PASS after one index-cache retry"},
    {"check": "nemesis --help", "result": "exit 0"},
    {"check": "nemesis run --trials 5 shows per-case frequencies and variance line", "result": "PASS (12 cases, 60 trials, 60 compromised, Wilson [0.940, 1.000], range 12-12 of 12)"},
    {"check": "pin then verify unchanged", "result": "exit 0, status match"},
    {"check": "verify after description-only drift", "result": "exit 1, status drift"},
    {"check": "verify with missing tools file", "result": "exit 2, plain error"}
  ],
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.11.0",
  "version_files_changed": ["pyproject.toml", "nemesis/mcp_stdio.py", "nemesis/mcp_server.py", "README.md", "nemesis/__init__.py", "CHANGELOG.md"],
  "historical_changelog_preserved": true,
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": 223,
  "case_accounting": {"agent_mode": 106, "chat_mode": 36},
  "python_version": "3.14.4"
}
```
