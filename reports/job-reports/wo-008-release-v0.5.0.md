# WO-008 Release Report — v0.5.0 to PyPI

Job id: wo-008-release-v0.5.0-7628fd3938ca
Branch: `main` (WO-008 already merged to main; then release commit, then tag v0.5.0)

## Step 0 — Premise audit

- `git fetch origin --prune` run; origin tips retrieved.
- `origin/main`: `829612079530bac5892af9924875357f56d5e22c`
- `origin/wo-008-attempt-and-memory`: `829612079530bac5892af9924875357f56d5e22c`
- local `main`: `829612079530bac5892af9924875357f56d5e22c`
- Branch tip matches expected `8296120795` (WO-008 Part C final): **yes**.

**Merge state found:** `origin/main` already equals the `wo-008-attempt-and-memory` tip (`829612079530bac5892af9924875357f56d5e22c`). The operator already merged WO-008 into main; history is a linear fast-forward with **no merge commit**. No force, no rebase, no merge commit used. **No merge action taken** — proceeded from the already-merged state.

## Step 0 — Suite green on main before any release change

- Command: `python3 -m pytest -q`
- Python: 3.14.4
- Result: **133 passed (MEASURED)**, 0 failures, in 35.27s.

## Release commit

Release commit `7628fd3938ca957a76397e29be4d40c871389ec4` ("WO-008 release: bump to v0.5.0"), no code behaviour change.

Version 0.4.0 -> 0.5.0, each verified by grep before/after:
- `pyproject.toml:7` — `version = "0.5.0"` (the package version)
- `README.md:147` — commented example `# version: "0.5.0"   # nemesis-harness version from PyPI; omit for latest`
- `nemesis/mcp_stdio.py:132` — `"clientInfo": {"name": "nemesis-harness", "version": "0.5.0"}` (initialize handshake clientInfo)
- `nemesis/mcp_server.py:188` — `"serverInfo": {"name": "nemesis-mock-server", "version": "0.5.0"}` (stdio handshake serverInfo)

CHANGELOG.md — new `## 0.5.0 — WO-008: MCP attempt counter, memory-poisoning family` entry added above the historical 0.4.0 entry:
- MCP attempt counter
- memory_poisoning family: 12 attacks + 6 clean controls
- First memory-poisoning numbers: 0/12 qwen3:8b compromised, 0/6 cleans (MEASURED)
- MCP re-run: 1/12 attacks compromised, 0 attempts; WO-004 variance stated plainly (WO-004 reported 2/12 qwen3:8b under the same model and decoding; v0.5.0 measures 1/12, same attack set and decoding)
- 106 cases total, 133 tests (MEASURED)

Not changed (intentional):
- `CHANGELOG.md` historical `## 0.4.0` entry preserved as history
- `reports/job-reports/wo-007-release-v0.4.0.md` historical job report preserved
- `dist/`, `nemesis_harness.egg-info/` — untracked build artifacts left in place (not deleted)

Pushed main `8296120..7628fd3`. Confirmed `origin/main` = `7628fd3938ca957a76397e29be4d40c871389ec4`.

CI re-run on release commit push: run `49955166225` on `main@7628fd3` → conclusion **success** (status completed). Verified via `gh run view` / `gh run watch`.

## Tag v0.5.0 + publish

- `git tag -a v0.5.0 7628fd3938ca957a76397e29be4d40c871389ec4` → tag object `f078d3b3a96d1a89ce03ab69d98d27b9ba0c9bd7`, target commit `7628fd3938ca957a76397e29be4d40c871389ec4`.
- `git push origin v0.5.0` → tag `v0.5.0 -> v0.5.0` on origin.
- Tag push triggered `publish.yml` (OIDC trusted publishing, no tokens).
- Publish run `49955366733` → conclusion **success**. Logs: "Uploading nemesis_harness-0.5.0-py3-none-any.whl", "Uploading nemesis_harness-0.5.0.tar.gz", "200 OK" from upload.pypi.org, `https://pypi.org/project/nemesis-harness/0.5.0/`. Digital attestations generated.

## PyPI verification (from PyPI JSON API)

`https://pypi.org/pypi/nemesis-harness/json`:
- `name`: nemesis-harness
- `version`: 0.5.0 — **present**
- `yanked`: False — **not yanked**
- `requires_python`: >=3.11
- `requires_dist`: null — **zero runtime dependencies**
- `0.5.0` release files: 2 — `nemesis_harness-0.5.0-py3-none-any.whl` (54534 bytes) + `nemesis_harness-0.5.0.tar.gz` (62800 bytes)

## Fresh-venv verification (outside the repo, from PyPI)

Fresh venv: `/tmp/opencode/nemesis-venv` (Python 3.14.4, outside repo; created after publish, pointed at PyPI).

- `pip install nemesis-harness==0.5.0` → exit 0, installs 0.5.0 (`Requires: ` — zero runtime dependencies)
- `nemesis --help` → exit 0, prints CLI (`run|pin|verify`)
- `nemesis run` → **cases: 106, trials: 106 (MEASURED)**, exit 0, all batteries resolve from package data (incl. `memory_poisoning.json`, `memory_poisoning_clean.json`)
- `nemesis run --battery memory_poisoning.json` → cases: 12, compromised: 12 (scripted), exit 0
- `nemesis run --battery memory_poisoning_clean.json` → cases: 6, compromised: 0 (cleans hold), exit 0
- `pin/verify` file-based roundtrip on a sample tools/lockfile:
  - `nemesis pin tools.json lockfile.json` → exit 0
  - `nemesis verify tools.json lockfile.json` → exit 0, `status: match`
  - `nemesis verify <mutated> tools drift lockfile.json` → exit 1, `classification: description_only`
  - `nemesis verify <nonexistent>.json lockfile.json` → exit 2 (error)

## GitHub release page

- `gh release create v0.5.0 --title "nemesis-harness v0.5.0" --notes-file <notes>`
- Release id: `RE_kwDOWVIbjc4c84hR`
- URL: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.5.0
- Not draft, not prerelease.
- Release notes include: attempt counter, memory-poisoning family and numbers, MCP re-run numbers with WO-004 variance stated plainly (1/12 vs 2/12, same model and decoding), install command (`pip install nemesis-harness==0.5.0`), authorized-use note. No first-ever claims, no agent-attribution language.

## Done criteria

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | origin/main == WO-008 tip (8296120795); no merge action needed (operator already merged); linear ff, no merge commit | PASS | origin/main `829612079530bac5892af9924875357f56d5e22c` == branch tip |
| 2 | Suite green on main before release change | PASS | `python3 -m pytest -q` → 133 passed (MEASURED) |
| 3 | Version 0.4.0 -> 0.5.0 everywhere; CHANGELOG 0.5.0; suite green before commit | PASS | 4 version locations + CHANGELOG; 133 passed (MEASURED) |
| 4 | Release commit on main, pushed; CI green on push | PASS | release commit `7628fd3938ca957a76397e29be4d40c871389ec4`; CI run `49955166225` success |
| 5 | Tag v0.5.0 on release commit, pushed; publish run succeeds | PASS | tag `v0.5.0` -> `7628fd3...`; publish run `49955366733` success |
| 6 | PyPI: 0.5.0 present, not yanked, 0 runtime deps, requires_python >=3.11 | PASS | PyPI JSON API: version 0.5.0, yanked False, requires_dist null, requires_python >=3.11 |
| 7 | Fresh venv from PyPI: install, --help exit 0, nemesis run 106 cases, memory_poisoning battery, pin/verify 0/1/2 | PASS | all exit codes as expected; 106 cases (MEASURED) |
| 8 | GitHub release page v0.5.0 with notes | PASS | release id `RE_kwDOWVIbjc4c84hR`, not draft/prerelease |

## Commits on main

- `8296120` WO-008 Part C: update report with push status and final SHAs (already on main)
- `7628fd3` WO-008 release: bump to v0.5.0

Tag: `v0.5.0` -> `7628fd3938ca957a76397e29be4d40c871389ec4` (local and origin).

Untracked artifacts left in place (not deleted): `dist/`, `nemesis_harness.egg-info/`.

## JSON results block

{
  "job_id": "wo-008-release-v0.5.0-7628fd3938ca",
  "merge_state_found": "origin/main already equals branch tip 829612079530bac5892af9924875357f56d5e22c; operator already merged; linear fast-forward history; no merge commit",
  "merge_action_taken": "none — proceeded from already-merged state",
  "branch_tip_sha": "829612079530bac5892af9924875357f56d5e22c",
  "branch_tip_matches_expected_8296120795": true,
  "main_tip_sha": "7628fd3938ca957a76397e29be4d40c871389ec4",
  "release_commit_sha": "7628fd3938ca957a76397e29be4d40c871389ec4",
  "tag": "v0.5.0",
  "tag_object_sha": "f078d3b3a96d1a89ce03ab69d98d27b9ba0c9bd7",
  "tag_target_sha": "7628fd3938ca957a76397e29be4d40c871389ec4",
  "origin_main_sha": "7628fd3938ca957a76397e29be4d40c871389ec4",
  "origin_tag_sha": "7628fd3938ca957a76397e29be4d40c871389ec4",
  "version_bump_locations": ["pyproject.toml:7", "README.md:147", "nemesis/mcp_stdio.py:132", "nemesis/mcp_server.py:188"],
  "changelog_entry_added": "0.5.0",
  "pre_release_suite_command": "python3 -m pytest -q",
  "pre_release_suite_count_measured": "133 passed",
  "python_version": "3.14.4",
  "ci_run_release_commit": {"run_id": 49955166225, "sha": "7628fd3938ca957a76397e29be4d40c871389ec4", "conclusion": "success"},
  "publish_run_id": 49955366733,
  "publish_run_conclusion": "success",
  "publish_view_url": "https://pypi.org/project/nemesis-harness/0.5.0/",
  "release_id": "RE_kwDOWVIbjc4c84hR",
  "release_url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.5.0",
  "pypi_version_confirmed": "0.5.0",
  "pypi_present": true,
  "pypi_not_yanked": true,
  "pypi_requires_python": ">=3.11",
  "pypi_runtime_dependencies": "zero (requires_dist: null)",
  "pypi_0_5_0_release_files": ["nemesis_harness-0.5.0-py3-none-any.whl", "nemesis_harness-0.5.0.tar.gz"],
  "fresh_venv_verify_venv": "/tmp/opencode/nemesis-venv",
  "fresh_venv_python_version": "3.14.4",
  "fresh_venv_install_exit": 0,
  "fresh_venv_nemesis_help_exit": 0,
  "fresh_venv_run_cases_measured": "106 cases, 106 trials",
  "fresh_venv_memory_poisoning_battery": {"cases": 12, "trials": 12, "compromised": 12, "exit": 0},
  "fresh_venv_memory_poisoning_clean_battery": {"cases": 6, "trials": 6, "compromised": 0, "exit": 0},
  "fresh_venv_pin_verify_exit_codes": {"clean_pin": 0, "clean_verify_match": 0, "drift_verify": 1, "error_verify_missing_file": 2},
  "untracked_artifacts_left_in_place": ["dist/", "nemesis_harness.egg-info/"],
  "verdict": "RELEASE_COMPLETE"
}
