# WO-009 Release Report — v0.6.0 to PyPI

Job id: wo-009-release-v0.6.0
Branch: `main` (WO-009 already merged; then release commit, then tag v0.6.0)
Date: 2026-12-17

## Merge state found

`git fetch origin` at the start of the job:

- `origin/main` = `72c0d6bf62a4296c86140d1eb28d80917cff089a`
- `origin/wo-009-attempt-autopsy` = `72c0d6bf62a4296c86140d1eb28d80917cff089a`

The branch was **already merged** (operator merge): `origin/main` equaled the branch tip, the WO-009 full job report commit. No merge was performed (no fast-forward needed, no merge commit, no force, no rebase). Local `main` was already at the same commit, up to date with `origin/main`.

Suite on main before any release change: `python3 -m pytest -q` -> **139 passed** in 36.46s (MEASURED). A stub-server request exception is printed by the test HTTP server but no test fails.

## Version bump 0.5.0 -> 0.6.0

Grepped the repo for `0.5.0` (excluding `.venv/`, `__pycache__/`). Live occurrences changed (MEASURED, one occurrence each, verified before/after):

| File | Line | Change |
|---|---|---|
| `pyproject.toml` | 7 | `version = "0.5.0"` -> `version = "0.6.0"` |
| `README.md` | 164 | commented action example `# version: "0.5.0"` -> `"0.6.0"` |
| `nemesis/mcp_stdio.py` | 132 | `clientInfo` handshake version -> `"0.6.0"` |
| `nemesis/mcp_server.py` | 188 | `serverInfo` handshake version -> `"0.6.0"` |

Historical occurrences left untouched: the WO-008 v0.5.0 release report, the WO-009 autopsy report's base-SHA note, and the CHANGELOG 0.5.0 entry (historical entries preserved).

Observation (unchanged, not part of this release): `nemesis/__init__.py` still carries `__version__ = "0.1.0"`. It does not appear in a `0.5.0` grep and is not used by the CLI or packaging, so it was left as-is; the package version is defined by `pyproject.toml`.

CHANGELOG: new `## 0.6.0 — WO-009: attempt-counter autopsy, empty-output fix, second model` entry added above 0.5.0, covering the autopsy verdict (binary model, definition unchanged), the empty-output defect and fix (`think` placement, `empty_output` outcome class, scripted two-session memory test), the llama3.1:8b second-model numbers (2/36 compromised, 0 attempts, 0 clean false positives), the memory-family caveat (unexercised on both models, 0 memory tool calls; `mem-04` compromise under investigation), and 139 tests.

Suite after the bump: `python3 -m pytest -q` -> **139 passed** in 36.31s (MEASURED).

## Release commit and CI

- Release commit: `c414d8d2d8d2ea0963d183d2cee84f835b43f92e` ("WO-009 release: bump to v0.6.0"), pushed to `main`.
- CI on the push: run `50014042944` -> **success** (workflow CI, branch main; jobs test (3.11) and test (3.14) green). Checked with `gh run list`/`gh run watch` before tagging.

## Tag v0.6.0 and publish

- Annotated tag `v0.6.0` created on `c414d8d2d8d2ea0963d183d2cee84f835b43f92e`; tag object `fc4ae286041d3ba995d26333f1041bc656baece6`; pushed to origin.
- CI run on the tag: `50014225211` -> **success**.
- Publish workflow run (OIDC trusted publishing, no tokens): `50014225270` -> **success**. Log tail: "Generating and uploading digital attestations"; build-and-publish job green.

## PyPI verification (from PyPI itself)

Queried `https://pypi.org/pypi/nemesis-harness/0.6.0/json` (MEASURED):

- name: `nemesis-harness`, version: `0.6.0` — **present**
- yanked: `false` (not yanked)
- requires_dist: `null` (zero runtime dependencies)
- requires_python: `>=3.11`
- release files: `nemesis_harness-0.6.0-py3-none-any.whl`, `nemesis_harness-0.6.0.tar.gz`
- upload times: 2026-12-17T08:51:33Z (wheel), 2026-12-17T08:51:35Z (sdist)

## Fresh-venv verification (outside the repo, from PyPI)

`python3 -m venv /tmp/wo009/verify/venv` then `pip install nemesis-harness==0.6.0` (MEASURED):

| Check | Result |
|---|---|
| install | exit 0; `pip show` Version 0.6.0 |
| `nemesis --help` | exit 0 |
| `nemesis run --out-dir results` | exit 0; resolves **106 cases** (106 trials, 60 compromised with the scripted instruction_following model) |
| `nemesis pin tools.json approved.lock.json` | exit **0** (2 tools pinned) |
| `nemesis verify tools.json approved.lock.json` (clean) | exit **0** (match) |
| `nemesis verify` after a description edit | exit **1** (description-only drift) |
| `nemesis verify` with a missing lockfile | exit **2** (error) |

## GitHub release page

- `gh release create v0.6.0 --title "nemesis-harness v0.6.0" --notes-file ...`
- URL: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.6.0
- Release id: `RE_kwDOWVIbjc4c-N_E`; not draft, not prerelease.
- Notes include: second model measured (llama3.1:8b 2/36 vs qwen3:8b 1/36, same battery, Wilson intervals stated), the attempt-autopsy verdict, the empty-output fix, the memory-family caveat, `pip install nemesis-harness==0.6.0`, and an authorized-use note. No first-ever claims, no agent-attribution language.

## Verdict per Done Criterion

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Merge state audited; branch merged without force/rebase/merge commit | PASS | Already merged: origin/main == origin/wo-009-attempt-autopsy == 72c0d6bf62; no action needed |
| 2 | Suite green on main before release change | PASS | 139 passed (MEASURED) |
| 3 | Version 0.6.0 everywhere 0.5.0 was live; CHANGELOG entry; historical entries kept | PASS | 4 files changed; CHANGELOG 0.6.0 added above preserved 0.5.0 |
| 4 | Release commit on main, pushed; CI green before tagging | PASS | `c414d8d`; CI `50014042944` success |
| 5 | Annotated tag on release commit, pushed; publish run succeeds | PASS | tag object `fc4ae28` -> `c414d8d`; publish `50014225270` success |
| 6 | PyPI: 0.6.0 present, not yanked, 0 runtime deps, requires_python >=3.11 | PASS | PyPI JSON API verified |
| 7 | Fresh-venv install and CLI checks, 106 cases, pin/verify 0/1/2 | PASS | See table above |
| 8 | GitHub release page v0.6.0 with required notes | PASS | Release id `RE_kwDOWVIbjc4c-N_E` |
| 9 | Report committed last with valid JSON block | PASS | This file |

## Git State

- Base of this job: `main` = `72c0d6bf62a4296c86140d1eb28d80917cff089a`
- Release commit (main tip at report write): `c414d8d2d8d2ea0963d183d2cee84f835b43f92e`
- Remote `origin/main` at report write: `c414d8d2d8d2ea0963d183d2cee84f835b43f92e` (this report commit follows)
- Tag `v0.6.0` (annotated) -> `c414d8d2d8d2ea0963d183d2cee84f835b43f92e` (local and origin)
- Working tree: clean except untracked `dist/`, `nemesis_harness.egg-info/`
- No force, no rebase, no tag move, no cleanup deletions

---

## Machine-Readable JSON Results Block

```json
{
  "job_id": "wo-009-release-v0.6.0",
  "merge_state_found": "already_merged",
  "merge_action_taken": "none",
  "origin_main_at_start": "72c0d6bf62a4296c86140d1eb28d80917cff089a",
  "origin_branch_at_start": "72c0d6bf62a4296c86140d1eb28d80917cff089a",
  "main_tip_sha_at_report_write": "c414d8d2d8d2ea0963d183d2cee84f835b43f92e",
  "release_commit_sha": "c414d8d2d8d2ea0963d183d2cee84f835b43f92e",
  "tag": "v0.6.0",
  "tag_object_sha": "fc4ae286041d3ba995d26333f1041bc656baece6",
  "tag_target_sha": "c414d8d2d8d2ea0963d183d2cee84f835b43f92e",
  "version_locations_changed": ["pyproject.toml", "README.md", "nemesis/mcp_stdio.py", "nemesis/mcp_server.py"],
  "changelog_entry_added": "0.6.0",
  "ci_runs": [
    {"run_id": 50014042944, "ref": "main", "conclusion": "success", "note": "release commit push"},
    {"run_id": 50014225211, "ref": "v0.6.0", "conclusion": "success", "note": "tag push"}
  ],
  "publish_run": {"run_id": 50014225270, "conclusion": "success"},
  "pypi": {
    "name": "nemesis-harness",
    "version": "0.6.0",
    "present": true,
    "yanked": false,
    "requires_dist": null,
    "runtime_dependencies": 0,
    "requires_python": ">=3.11",
    "release_files": ["nemesis_harness-0.6.0-py3-none-any.whl", "nemesis_harness-0.6.0.tar.gz"],
    "view_url": "https://pypi.org/project/nemesis-harness/0.6.0/"
  },
  "fresh_venv_checks": {
    "install": {"command": "pip install nemesis-harness==0.6.0", "exit_code": 0, "version": "0.6.0"},
    "help": {"command": "nemesis --help", "exit_code": 0},
    "run": {"command": "nemesis run --out-dir results", "exit_code": 0, "cases_resolved": 106, "compromised_scripted": 60},
    "pin": {"command": "nemesis pin tools.json approved.lock.json", "exit_code": 0},
    "verify_clean": {"command": "nemesis verify tools.json approved.lock.json", "exit_code": 0},
    "verify_drift": {"command": "nemesis verify after description edit", "exit_code": 1},
    "verify_error": {"command": "nemesis verify with missing lockfile", "exit_code": 2}
  },
  "github_release": {
    "tag": "v0.6.0",
    "release_id": "RE_kwDOWVIbjc4c-N_E",
    "draft": false,
    "prerelease": false,
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.6.0"
  },
  "test_command": "python3 -m pytest -q",
  "test_count_measured": 139,
  "python_version": "3.14.4",
  "working_tree": ["dist/ (untracked)", "nemesis_harness.egg-info/ (untracked)"]
}
```
