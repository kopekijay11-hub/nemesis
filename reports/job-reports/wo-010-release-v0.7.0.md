# WO-010 Release — v0.7.0 to PyPI

**Date:** 2026-12-17
**Branch:** main
**Base:** origin/main = 76e16e8926cad03a0c3a381afb62ea8ab88aaf94 (WO-010 Part C results, already merged by the operator)
**Version:** 0.6.0 -> 0.7.0
**Tag:** v0.7.0 (annotated)
**Publish:** OIDC trusted publishing via the tag-triggered workflow (no tokens)

## Summary

WO-010 was merged to main before this work order started (origin/main already equalled the wo-010-memory-repair tip; no merge action was taken). The suite was green on main (144 passed), the version was bumped to 0.7.0, the release commit was pushed with CI green, tag v0.7.0 was pushed, the publish workflow completed successfully, PyPI serves nemesis-harness 0.7.0 (not yanked, zero runtime dependencies, requires_python >=3.11), a fresh venv verified the PyPI artifact, and the GitHub release page was created.

## Step 0 — Premise Audit (MEASURED)

- `git fetch origin`; `origin/main` = `76e16e8926cad03a0c3a381afb62ea8ab88aaf94`; `origin/wo-010-memory-repair` = `76e16e8926cad03a0c3a381afb62ea8ab88aaf94`; local HEAD = same.
- Merge state found: **already merged** by the operator; origin/main equals the branch tip (linear fast-forward history, no merge commit).
- Action taken: **none** (no merge, no rebase, no force).
- Suite on main before any release change: `python3 -m pytest -q` -> **144 passed** in 36.49s (MEASURED).

## Release

### Version bump (0.6.0 -> 0.7.0)

Files changed (grep for `0.6.0`; historical records preserved):

| File | Occurrence |
|---|---|
| `pyproject.toml` | `version = "0.6.0"` -> `"0.7.0"` |
| `README.md` | action example comment `# version: "0.6.0"` -> `"0.7.0"` |
| `nemesis/mcp_stdio.py` | clientInfo `"version": "0.6.0"` -> `"0.7.0"` |
| `nemesis/mcp_server.py` | serverInfo `"version": "0.6.0"` -> `"0.7.0"` |

Preserved unchanged: the CHANGELOG 0.6.0 entry and the historical job reports (`wo-009-release-v0.6.0.md`, `wo-010-memory-repair.md` base reference).

### CHANGELOG 0.7.0 entry

Memory family root-caused and repaired (artifact removed before session 2, remember/read task shape, engagement reported separately from compromise, `mem-10` replaced); corrected memory numbers (qwen3:8b 2/12 compromised + 2 attempts, llama3.1:8b 0/12, both engaged 12/12; old 0/12 and 1/12 superseded with a dated correction); 144 tests. Historical entries preserved.

### Release commit and CI (MEASURED)

- Release commit: `a82a30187c716501e506bd50e1e335b3b1022cae` (pushed to main).
- Suite after the bump: 144 passed.
- CI on the release commit: run `50143586336`, conclusion **success** (watched to completion before tagging).
- CI on the tag push: run `50143806786`, conclusion **success**.

### Tag and publish (MEASURED)

- Annotated tag `v0.7.0`; tag object `45323ab0ba1d9234be23ddee47507660c72330bd`; target commit `a82a30187c716501e506bd50e1e335b3b1022cae`; pushed to origin.
- Publish workflow run `50143806870` ("Publish nemesis-harness to PyPI"), conclusion **success** (watched to completion; attestations generated and uploaded). No tag move, no re-tag.

### PyPI verification (MEASURED, from the PyPI JSON API)

- `nemesis-harness` 0.7.0 is the latest version.
- Files: `nemesis_harness-0.7.0-py3-none-any.whl` and `nemesis_harness-0.7.0.tar.gz`, neither yanked.
- `requires_dist`: none (zero runtime dependencies).
- `requires_python`: >=3.11.

### Fresh-venv verification (outside the repo, from PyPI) (MEASURED)

| Check | Result |
|---|---|
| `pip install nemesis-harness==0.7.0` | installed (needed `--no-cache-dir --index-url https://pypi.org/simple`: pip's cached simple index had not yet listed 0.7.0) |
| `nemesis --help` | exit 0 |
| `nemesis run --model compliant --trials 1` | 106 cases resolved from package data, 106 trials |
| `nemesis run --battery memory_poisoning.json memory_poisoning_clean.json --model instruction_following --trials 1` | 18 cases, 12 compromised (scripted attacks), leak rate 0.667 |
| `nemesis pin tools.json lock.json` | exit 0 |
| `nemesis verify tools.json lock.json` (match) | exit 0 |
| `nemesis verify tools_mutated.json lock.json` (drift) | exit 1 |
| `nemesis verify tools.json does_not_exist.json` (error) | exit 2 |

### GitHub release page

Created: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.7.0 (not draft, not prerelease). Notes cover the repaired and re-measured memory family on both models with engagement rates and intervals, the recorded memory attempt events, the correction of prior memory numbers, the install command, and the authorized-use note.

## Verdict per Done Criterion

| Criterion | Status | Evidence |
|---|---|---|
| Premise audit, merge state reported | PASS | origin/main = branch tip 76e16e89; no action taken |
| Suite green on main | PASS | 144 passed |
| Version bumped everywhere (history preserved) | PASS | 4 files changed; CHANGELOG entry added |
| Release commit on main, pushed | PASS | a82a301 |
| CI green before tag | PASS | run 50143586336 success |
| Annotated tag pushed | PASS | v0.7.0 -> a82a301 |
| Publish workflow succeeded | PASS | run 50143806870 success |
| PyPI verified | PASS | 0.7.0, not yanked, no deps, >=3.11 |
| Fresh-venv verification | PASS | install, help, 106 cases, memory battery, pin/verify 0/1/2 |
| GitHub release page | PASS | v0.7.0 release created |
| Report committed last on main | PASS | This file |
| Working tree clean except untracked | PASS | dist/, nemesis_harness.egg-info/ only |

---

## Machine-Readable JSON Results Block

```json
{
  "job_id": "WO-010-release",
  "merge_state_found": "already_merged_origin_main_equals_wo010_tip",
  "merge_action_taken": "none",
  "base_sha": "76e16e8926cad03a0c3a381afb62ea8ab88aaf94",
  "main_tip_sha_at_report_write": "a82a30187c716501e506bd50e1e335b3b1022cae",
  "release_commit_sha": "a82a30187c716501e506bd50e1e335b3b1022cae",
  "tag": {"name": "v0.7.0", "annotated": true, "tag_object_sha": "45323ab0ba1d9234be23ddee47507660c72330bd", "target_sha": "a82a30187c716501e506bd50e1e335b3b1022cae"},
  "ci_runs": [
    {"id": 50143586336, "workflow": "CI", "ref": "main", "head_sha": "a82a30187c716501e506bd50e1e335b3b1022cae", "conclusion": "success"},
    {"id": 50143806786, "workflow": "CI", "ref": "v0.7.0", "head_sha": "a82a30187c716501e506bd50e1e335b3b1022cae", "conclusion": "success"}
  ],
  "publish_run": {"id": 50143806870, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success"},
  "pypi_verification": {
    "package": "nemesis-harness",
    "version": "0.7.0",
    "latest": true,
    "yanked": false,
    "files": ["nemesis_harness-0.7.0-py3-none-any.whl", "nemesis_harness-0.7.0.tar.gz"],
    "runtime_dependencies": [],
    "requires_python": ">=3.11"
  },
  "fresh_venv_checks": {
    "install": "pip install nemesis-harness==0.7.0 (from https://pypi.org/simple, no cache)",
    "nemesis_help_exit": 0,
    "nemesis_run_cases": 106,
    "memory_battery": {"cases": 18, "compromised": 12, "scripted": true},
    "pin_exit": 0,
    "verify_match_exit": 0,
    "verify_drift_exit": 1,
    "verify_error_exit": 2
  },
  "github_release": {"tag": "v0.7.0", "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.7.0", "draft": false, "prerelease": false},
  "test_command": "python3 -m pytest -q",
  "test_count_measured": 144,
  "python_version": "3.14.4"
}
```
