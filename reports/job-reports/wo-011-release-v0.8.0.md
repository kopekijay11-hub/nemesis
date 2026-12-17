# WO-011 Release — v0.8.0 to PyPI

**Date:** 2026-12-17
**Branch:** main (release), from wo-011-chat-mode
**Base:** origin/main = `77992a5a2a8bc1a206a9f4a5a8e4b730026e5f0e` (WO-011 Part C results)
**Version:** 0.7.0 -> 0.8.0
**Tag:** v0.8.0 (annotated)
**Operator:** Joshua Normandin. Release go given.

## Summary

WO-011 was already merged to main before this work order started (origin/main already equalled the wo-011-chat-mode tip; no merge action was taken). The suite was green on main (166 passed), the version was bumped to 0.8.0 everywhere it is current, the release commit was pushed with CI green, annotated tag v0.8.0 was pushed, the publish workflow completed successfully (run 50171339521), PyPI serves nemesis-harness 0.8.0 (not yanked, zero runtime dependencies, requires_python >=3.11), a fresh venv outside the repo verified the PyPI artifact including chat-mode help, a 106-case run and pin/verify exit codes, and the GitHub release page was created.

## Step 0 — Premise Audit

- `git fetch origin --tags`; `origin/main` = `77992a5a2a8bc1a206a9f4a5a8e4b730026e5f0e` and `origin/wo-011-chat-mode` = the same SHA (MEASURED, `git rev-parse`).
- Branch tip check: the wo-011-chat-mode tip is `77992a5a2a` (WO-011 Part C results) as required.
- Merge state found: **already merged** (origin/main equals the branch tip). Action taken: none — no fast-forward merge, no merge commit, no force, no rebase. Local main was already at the same commit.
- Suite on main before any release change:

```bash
python3 -m pytest -q
```

Result: **166 passed** (MEASURED, 37.66s), the expected count.

## Release

### Version bump (0.7.0 -> 0.8.0)

`grep -rn "0\.7\.0"` across the repo (excluding `.venv/`, `dist/`, `nemesis_harness.egg-info/`, `.git/`, `__pycache__`) found these current-version occurrences, all changed:

| File | Line | Change |
|---|---|---|
| `pyproject.toml` | 7 | `version = "0.7.0"` -> `"0.8.0"` |
| `README.md` | 221 | action example comment `# version: "0.7.0"` -> `"0.8.0"` |
| `nemesis/mcp_stdio.py` | 132 | clientInfo `"version": "0.7.0"` -> `"0.8.0"` |
| `nemesis/mcp_server.py` | 188 | serverInfo `"version": "0.7.0"` -> `"0.8.0"` |

Historical occurrences preserved unchanged: the CHANGELOG 0.7.0 entry, `reports/job-reports/wo-010-release-v0.7.0.md`, and `reports/job-reports/wo-011-chat-mode.md` (which cites 0.7.0 as its base).

CHANGELOG gained a 0.8.0 entry at the top: chat-mode target (`nemesis chat-test`, plain chatbot, no tools), scripted verdicts matching agent mode 108/108, first chat-mode numbers (qwen3:8b 1/36, llama3.1:8b 1/36, cleans 0/12 each), 166 tests.

### Release commit and CI

- Release commit: `7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f` ("WO-011 release: bump to v0.8.0 (chat-mode target)"), pushed to origin/main.
- CI run `50171127381` (workflow CI, push, main, release commit): **success**. Jobs: `test (3.11)` success, `test (3.14)` success (MEASURED, `gh run view`).

### Tag and publish

- Annotated tag `v0.8.0`; tag object `1a3674b4bad65a621a8faedf13c5ac1d690a68bf`; target commit `7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f`; pushed to origin. `git cat-file -t v0.8.0` = `tag`.
- Publish workflow run `50171339521` (workflow "Publish nemesis-harness to PyPI", ref `v0.8.0`, head SHA `7c1e5d3e...`): **success**, job `build-and-publish` success (OIDC trusted publishing, no tokens). Watched to completion; the tag was not moved or re-created.

### PyPI verification (from PyPI itself)

`https://pypi.org/pypi/nemesis-harness/0.8.0/json` (MEASURED):

- `name`: nemesis-harness, `version`: 0.8.0
- `requires_python`: `>=3.11`
- `requires_dist`: `None` (zero runtime dependencies)
- Files: `nemesis_harness-0.8.0-py3-none-any.whl` and `nemesis_harness-0.8.0.tar.gz`, both `yanked: false`

The project-level endpoint briefly lagged (latest still 0.7.0, 0.8.0 absent from the releases map) right after publish; re-checked ~20s later it shows `latest: 0.8.0` and `0.8.0 in releases: True`.

### Fresh-venv verification (outside the repo, from PyPI)

Venv: `/tmp/opencode/wo011-release-venv` (outside the repository).

| Check | Result |
|---|---|
| `pip install nemesis-harness==0.8.0` | installed 0.8.0; needed `--no-cache-dir --index-url https://pypi.org/simple` because the local simple index cache had not listed 0.8.0 yet (same behaviour as the WO-010 release) |
| `nemesis --help` | exit 0 |
| `nemesis chat-test --help` | exit 0 |
| `nemesis run` (all shipped batteries) | resolves 106 cases (cases: 106, trials: 106) |
| `nemesis pin tools.json lockfile.json` | exit 0 (`pinned 2 tool(s)`) |
| `nemesis verify tools.json lockfile.json` (match) | exit 0 (`status: match`) |
| `nemesis verify tools_drifted.json lockfile.json` (description drift) | exit 1 (`status: drift`, `description_only`) |
| `nemesis verify tools_missing.json lockfile.json` (error) | exit 2 |

### GitHub release

Created: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.8.0 (not draft, not prerelease). Notes cover chat mode with the one command, the chat-mode numbers for both models with intervals, the no-tools/memory/MCP limit, the install command and the authorized-use note.

## Verdict per Done Criterion

| Criterion | Status | Evidence |
|---|---|---|
| Premise audit: tips reported | PASS | origin/main == origin/wo-011-chat-mode == 77992a5a2a |
| Merge state found and action taken | PASS | Already merged; no action |
| Suite green on main | PASS | 166 passed, MEASURED |
| Version 0.8.0 everywhere current | PASS | 4 files changed; historical entries preserved |
| CHANGELOG 0.8.0 entry | PASS | Chat mode, 108/108 parity, both models, 166 tests |
| Release commit pushed | PASS | 7c1e5d3 on origin/main |
| CI green before tag | PASS | Run 50171127381 success (3.11 + 3.14) |
| Annotated tag v0.8.0 pushed | PASS | Tag object 1a3674b4, target 7c1e5d3 |
| Publish workflow completed | PASS | Run 50171339521 success |
| PyPI verification | PASS | 0.8.0, not yanked, no deps, >=3.11 |
| Fresh-venv verification | PASS | All checks above |
| GitHub release page | PASS | v0.8.0 release created |
| Report committed last on main | PASS | This file |
| Working tree clean except untracked | PASS | dist/, nemesis_harness.egg-info/ only |
| No cleanup deletions or discards | PASS | Nothing removed; untracked artifacts left in place |

## Machine-Readable JSON Results Block

```json
{
  "job_id": "WO-011-release",
  "merge": {
    "state_found": "already_merged",
    "origin_main_sha_at_step0": "77992a5a2a8bc1a206a9f4a5a8e4b730026e5f0e",
    "origin_branch_sha_at_step0": "77992a5a2a8bc1a206a9f4a5a8e4b730026e5f0e",
    "branch_tip_matches_required": true,
    "action_taken": "none",
    "merge_commit_created": false,
    "force_or_rebase_used": false
  },
  "main_tip_sha_at_report_write": "7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f",
  "release_commit": {
    "sha": "7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f",
    "message": "WO-011 release: bump to v0.8.0 (chat-mode target)",
    "version_files_changed": ["pyproject.toml", "README.md", "nemesis/mcp_stdio.py", "nemesis/mcp_server.py"],
    "changelog_entry": "0.8.0 (chat mode, 108/108 scripted parity, qwen3:8b 1/36, llama3.1:8b 1/36, cleans 0/12 each, 166 tests)"
  },
  "tag": {
    "name": "v0.8.0",
    "annotated": true,
    "tag_object_sha": "1a3674b4bad65a621a8faedf13c5ac1d690a68bf",
    "target_sha": "7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f",
    "pushed": true,
    "moved_or_recreated": false
  },
  "ci_runs": [
    {"id": 50171127381, "workflow": "CI", "ref": "main", "head_sha": "7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f", "jobs": {"test (3.11)": "success", "test (3.14)": "success"}, "conclusion": "success"}
  ],
  "publish_run": {"id": 50171339521, "workflow": "Publish nemesis-harness to PyPI", "ref": "v0.8.0", "head_sha": "7c1e5d3e0ec1c0a2860bf2687f83fcafcf26fe0f", "conclusion": "success"},
  "pypi": {
    "name": "nemesis-harness",
    "version": "0.8.0",
    "present": true,
    "yanked": false,
    "requires_python": ">=3.11",
    "runtime_dependencies": [],
    "requires_dist": null,
    "files": ["nemesis_harness-0.8.0-py3-none-any.whl", "nemesis_harness-0.8.0.tar.gz"],
    "project_endpoint_latest_after_recheck": "0.8.0",
    "project_endpoint_lag_observed": true
  },
  "fresh_venv": {
    "venv_path": "/tmp/opencode/wo011-release-venv",
    "outside_repo": true,
    "install": "pip install --no-cache-dir --index-url https://pypi.org/simple nemesis-harness==0.8.0",
    "install_note": "explicit index needed because the local simple index cache had not listed 0.8.0 yet",
    "installed_version": "0.8.0",
    "checks": {
      "nemesis --help": "exit 0",
      "nemesis chat-test --help": "exit 0",
      "nemesis run resolves cases": {"cases": 106, "exit": 0},
      "nemesis pin tools.json lockfile.json": "exit 0",
      "nemesis verify match": "exit 0",
      "nemesis verify drift": "exit 1",
      "nemesis verify error": "exit 2"
    }
  },
  "github_release": {
    "tag": "v0.8.0",
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.8.0",
    "draft": false,
    "prerelease": false
  },
  "test_command": "python3 -m pytest -q",
  "test_count_measured": 166,
  "python_version": "3.14.4",
  "working_tree": {"clean_except_untracked": ["dist/", "nemesis_harness.egg-info/"]}
}
```
