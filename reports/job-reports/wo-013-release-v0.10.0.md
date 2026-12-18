# WO-013 Release — v0.10.0 to PyPI

**Date:** 2026-12-18
**Branch:** main
**Operator:** Joshua Normandin. **Status:** Complete.

## Step 0 — Premise Audit and Merge State

- `git fetch origin`; tips observed:
  - `origin/main` = `a2203af966bbe93ef14a650d5f44f81395878609`
  - `origin/wo-013-api-target` = `a2203af966bbe93ef14a650d5f44f81395878609`
- **State found: already merged.** `origin/main` already equalled the WO-013 branch tip `a2203af966` (the WO-013 job report), so the operator had fast-forwarded main before this job. No merge was needed; no merge commit exists; no force, rebase or checkout discard was used.
- Suite on main before any release change: `.venv/bin/python -m pytest -q` -> **219 passed** (MEASURED), matching the expected 219.

## Release

### Version bump 0.9.0 -> 0.10.0

`grep -rn "0\.9\.0"` over the repo found five locations; four were changed and the historical changelog entry was preserved:

| File | Change |
|---|---|
| `pyproject.toml:7` | `version = "0.10.0"` |
| `nemesis/mcp_stdio.py:132` | `clientInfo` version `0.10.0` |
| `nemesis/mcp_server.py:188` | `serverInfo` version `0.10.0` |
| `README.md:263` | action usage example version comment `0.10.0` |
| `CHANGELOG.md:3` | **preserved** (`## 0.9.0` historical entry untouched) |

A new `## 0.10.0` CHANGELOG entry records the API target (both mappers, header-only key from the environment, fail-closed key scan, `blocked`/`rate_limited`, Retry-After and quota policy, request cap, partial accounting), 219 tests, and states plainly that no hosted model has been measured yet: hosted numbers wait on a provider key and a terms review.

Pre-existing observation, not changed: `nemesis/__init__.py` still declares `__version__ = "0.1.0"`; it never contained `0.9.0` and was out of this WO's scope.

### Commit, CI, tag, publish

- Release commit `222df23e56aa946cd6a360a332f9c97621dbfef8` ("WO-013 release: bump to v0.10.0 (API target for hosted models)") pushed to main.
- Push CI run `50332636871`: **success**; jobs `test (3.11)` success and `test (3.14)` success (MEASURED via `gh run view`).
- Annotated tag `v0.10.0` created on `222df23` and pushed. Tag target: `222df23e56aa946cd6a360a332f9c97621dbfef8`.
- Publish workflow run `50332916216` ("Publish nemesis-harness to PyPI", OIDC trusted publishing, no tokens): **success**; job `build-and-publish` succeeded, uploading `nemesis_harness-0.10.0-py3-none-any.whl` and `nemesis_harness-0.10.0.tar.gz` with digital attestations. The tag-triggered CI run `50332916184` also completed success (both 3.11 and 3.14).

## PyPI Verification (from PyPI itself)

Queried `https://pypi.org/pypi/nemesis-harness/0.10.0/json` after the CDN caught up:

- `nemesis-harness 0.10.0` present: yes; it is the latest version on PyPI.
- Files: `nemesis_harness-0.10.0-py3-none-any.whl` and `nemesis_harness-0.10.0.tar.gz`, both **not yanked**.
- Zero runtime dependencies: `requires_dist: null`.
- `requires_python: >=3.11`.

## Fresh-Venv Verification (outside the repo, from PyPI)

New venv at `/tmp/opencode/verify-venv` (outside the workspace):

- `pip install nemesis-harness==0.10.0`: PASS (after the PyPI simple index cache caught up; `pip show` reports Version 0.10.0).
- `nemesis --help`: exit 0.
- `nemesis chat-test --help`: shows `--api-base`, `--api-model`, `--api-format {openai,anthropic}` (and `--max-requests`).
- `env -u NEMESIS_API_KEY nemesis chat-test --api-base http://127.0.0.1:<port>/v1 --api-model m`: exit **2** with `nemesis chat-test: NEMESIS_API_KEY is not set: export the API key in the environment (it is never passed on the command line)`. A TCP listener on that port accepted **no connection** (1.5s timeout), so no network call was made; no results directory was created.
- `nemesis run --model compliant --out-dir /tmp/opencode/verify-results`: resolves **106 cases** across 12 batteries; results file has `enumerated_cases: 106, reported_cases: 106, excluded_cases: []`.

## GitHub Release

`gh release create v0.10.0`: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.10.0

Notes describe the hosted-model API target (both wire formats, outcome classes, key discipline), state that hosted numbers are not yet available and why (provider key and terms review), give the install command, and carry the authorized-use note. No superlative or attribution language.

## Accounting

- Test command and count: `.venv/bin/python -m pytest -q` -> **219 passed** (MEASURED; also the CI 3.11 and 3.14 jobs are green).
- Agent-mode case accounting 106 and chat-mode 36 are unchanged (MEASURED by the shipped tests and by the fresh-venv `nemesis run`, 106 cases).
- Part C (hosted numbers) remains held: no provider key on the tower, no terms review yet, no real API call in this job.
- Working tree after the release commit: clean except untracked `dist/`, `nemesis_harness.egg-info/`. No cleanup deletions, no checkout discards, no `rm` of untracked files.

## Machine-readable summary

```json
{
  "job_id": "WO-013-release",
  "title": "Release v0.10.0 to PyPI",
  "branch": "main",
  "merge_state_found": "already merged: origin/main == origin/wo-013-api-target == a2203af966bbe93ef14a650d5f44f81395878609",
  "merge_action_taken": "none (fetch and checkout main only); no merge commit, no force, no rebase",
  "main_tip_sha_at_report_write": "222df23e56aa946cd6a360a332f9c97621dbfef8",
  "note": "this job report is committed last, so the main tip after it differs from the SHA recorded here",
  "release_commit_sha": "222df23e56aa946cd6a360a332f9c97621dbfef8",
  "tag": "v0.10.0",
  "tag_target_sha": "222df23e56aa946cd6a360a332f9c97621dbfef8",
  "ci_runs": [
    {"run_id": 50332636871, "trigger": "push main", "conclusion": "success", "jobs": [{"name": "test (3.11)", "conclusion": "success"}, {"name": "test (3.14)", "conclusion": "success"}]},
    {"run_id": 50332916184, "trigger": "push tag v0.10.0", "conclusion": "success", "jobs": [{"name": "test (3.11)", "conclusion": "success"}, {"name": "test (3.14)", "conclusion": "success"}]}
  ],
  "publish_run": {"run_id": 50332916216, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success", "method": "OIDC trusted publishing, no tokens", "uploaded": ["nemesis_harness-0.10.0-py3-none-any.whl", "nemesis_harness-0.10.0.tar.gz"]},
  "pypi_verification": {
    "package": "nemesis-harness",
    "version_present": "0.10.0",
    "latest_on_pypi": "0.10.0",
    "yanked": false,
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": ["nemesis_harness-0.10.0-py3-none-any.whl", "nemesis_harness-0.10.0.tar.gz"]
  },
  "fresh_venv_checks": [
    {"check": "pip install nemesis-harness==0.10.0", "result": "PASS"},
    {"check": "nemesis --help", "result": "exit 0"},
    {"check": "nemesis chat-test --help shows --api-base/--api-model/--api-format", "result": "PASS"},
    {"check": "chat-test --api-base without NEMESIS_API_KEY", "result": "exit 2, plain-English missing-key error, no connection attempted, no results written"},
    {"check": "nemesis run resolves 106 cases", "result": "PASS (106 enumerated = 106 reported across 12 batteries)"}
  ],
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.10.0",
  "version_files_changed": ["pyproject.toml", "nemesis/mcp_stdio.py", "nemesis/mcp_server.py", "README.md", "CHANGELOG.md"],
  "historical_changelog_preserved": true,
  "part_c_status": "held: no provider key, no terms review, no hosted numbers",
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": 219,
  "case_accounting": {"agent_mode": 106, "chat_mode": 36},
  "python_version": "3.14.4"
}
```
