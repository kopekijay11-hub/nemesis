# WO-007 Release Report — v0.4.0 to PyPI

Job id: wo-007-release-v0.4.0-bf6d1ac3ba02
Branch: `main` (WO-007 merged, then release commit, then tag v0.4.0)

## Step 1 — Merge WO-007 to main

- `git checkout main` (already on main), `git pull --ff-only` (up to date), `git merge --ff-only origin/wo-007-lockfile-live` (already up to date — origin/main already held the WO-007 tip), `git push origin main` (fast-forward).
- WO-007 merge tip (merge SHA): `14933856387c26d55fb8885e2394cce51189f520` (commits dbc4018 Part A, 0d2af50 Part B, b0b4027 Part C, 1493385 final report).
- Confirmed `origin/main` tip equals `14933856387c26d55fb8885e2394cce51189f520` after merge. main untouched except for the fast-forward.

## Step 2 — CI on main push

- CI run `49879232677` on `main@14933856387c26d55fb8885e2394cce51189f520` (event: push) → conclusion **success**, status completed.
- Verified via `gh run list --repo kopekijay11-hub/nemesis --branch main`.

## Step 3 — Release commit 0.3.0 -> 0.4.0

Release commit `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc` ("WO-007 release: bump to v0.4.0"), no code behaviour change.

Locations changed (version 0.3.0 -> 0.4.0), each verified by grep before/after:
- `pyproject.toml:7` — `version = "0.4.0"` (the package version)
- `README.md:128` — commented example `# version: "0.4.0"   # nemesis-harness version from PyPI; omit for latest`
- `nemesis/mcp_stdio.py:132` — `"clientInfo": {"name": "nemesis-harness", "version": "0.4.0"}` (initialize handshake clientInfo)
- `nemesis/mcp_server.py:188` — `"serverInfo": {"name": "nemesis-mock-server", "version": "0.4.0"}` (stdio handshake serverInfo)
- `CHANGELOG.md` — new `## 0.4.0 — WO-007: live MCP server verification, GitHub Action, repo CI` entry added above the historical 0.3.0 entry

Not changed (intentional):
- `CHANGELOG.md:13` — historical `## 0.3.0` entry preserved as history
- `reports/job-reports/wo-00{5,6,7}*.md` — historical job reports preserved
- `nemesis_harness.egg-info/PKG-INFO` — untracked build artifact, left untouched (still reads 0.3.0; regenerated on next build)

Suite green before committing: `.venv/bin/python -m pytest -q` → **112 passed (MEASURED)**, 0 failures.

Pushed main fast-forward `1493385..58aca94`. Confirmed `origin/main` = `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc`.

CI re-run on release commit: run `49880045491` on `main@58aca94` → conclusion **success**.

## Step 4 — Tag v0.4.0 + publish

- `git tag v0.4.0 58aca948bbc2a4c22f1a02d54f65a58cf4169bbc` → tag SHA `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc`.
- `git push origin v0.4.0` → tag `v0.4.0 -> v0.4.0` on origin (confirmed via `git ls-remote --tags origin v0.4.0`).
- Tag push triggered `publish.yml` (OIDC trusted publishing, environment `pypi`, no tokens).
- Publish run `49880343439` → conclusion **success**. Logs: "Uploading nemesis_harness-0.4.0.tar.gz", "200 OK" from upload.pypi.org, view at `https://pypi.org/project/nemesis-harness/0.4.0/`.

## Step 5 — PyPI verification (fresh venv outside the repo)

- Fresh venv: `/tmp/kilo/py314-verify` (Python 3.14, outside repo).
- `pip install nemesis-harness==0.4.0` → exit 0, installs 0.4.0 (confirmed "Requirement already satisfied ... (0.4.0)").
- `nemesis --help` → exit 0, prints 0.4.0 CLI including `pin|verify --server "<mcp command>"` forms.
- `nemesis run --model instruction_following --trials 1` → **88 cases, 88 trials (MEASURED)** from package data, leak rate 0.545 Wilson 95% [0.442, 0.645]. All batteries resolve from package data (88 cases).
- `pin/verify --server` against the installed package's mock MCP server (`python -m nemesis.mcp_server stdio`):
  - pin clean → exit 0
  - verify clean → exit 0, `status: match`, `manifest_match: true`
  - verify mutated description → exit 1, `classification: description_only`, `schema_changed: false`, old/new `schema_hash` identical
- File-based pin/verify roundtrip → exit 0 (match) / exit 1 (drift) / exit 2 (error: nonexistent lockfile).
- PyPI page (JSON API `https://pypi.org/pypi/nemesis-harness/json`) shows:
  - `version: "0.4.0"`, not yanked
  - `requires_python: ">=3.11"`, `requires_dist: null` (zero runtime dependencies)
  - full markdown `description` (README, incl. CI badge and "Gate CI on MCP tool drift" section)
  - wheel `nemesis_harness-0.4.0-py3-none-any.whl` + sdist `nemesis_harness-0.4.0.tar.gz`, uploaded 2026-12-16T19:07:41/42Z

## Done criteria

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | main == WO-007 tip after ff merge; push confirmed; origin/main SHA recorded | PASS | origin/main `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc` after release commit (WO-007 merge tip `14933856387c26d55fb8885e2394cce51189f520`) |
| 2 | CI runs and passes on main push | PASS | run `49879232677` success (main@1493385); run `49880045491` success (main@58aca94) |
| 3 | Release commit 0.3.0->0.4.0 in pyproject.toml + all version locations; CHANGELOG 0.4.0; suite green before commit | PASS | 5 files changed; suite 112 passed (MEASURED) before commit |
| 4 | CI green again on release commit push | PASS | run `49880045491` conclusion success |
| 5 | Tag v0.4.0 on release commit, pushed; publish.yml run succeeds | PASS | tag `v0.4.0` -> `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc`; publish run `49880343439` success, 200 OK upload |
| 6 | PyPI: fresh venv pip install 0.4.0, nemesis --help, nemesis run 88 cases, pin/verify exit codes, PyPI page shows 0.4.0 + full description | PASS | version 0.4.0 installed; --help OK; 88 cases (MEASURED); pin/verify 0/1/2 stdio+file; PyPI JSON API version 0.4.0 full markdown description not yanked |

## Commits on main

- `1493385` WO-007 final report: lockfile goes live (stdio verification, GitHub Action, repo CI)
- `58aca94` WO-007 release: bump to v0.4.0

Tag: `v0.4.0` → `58aca948bbc2a4c22f1a02d54f65a58cf4169bbc` (local and origin).

Untracked artifacts left in place (not deleted): `dist/`, `nemesis_harness.egg-info/`.

## JSON results block

{
  "job_id": "wo-007-release-v0.4.0-bf6d1ac3ba02",
  "merge_sha": "14933856387c26d55fb8885e2394cce51189f520",
  "main_tip_after_merge": "14933856387c26d55fb8885e2394cce51189f520",
  "release_commit_sha": "58aca948bbc2a4c22f1a02d54f65a58cf4169bbc",
  "origin_main_sha": "58aca948bbc2a4c22f1a02d54f65a58cf4169bbc",
  "tag": "v0.4.0",
  "tag_sha": "58aca948bbc2a4c22f1a02d54f65a58cf4169bbc",
  "origin_tag_sha": "58aca948bbc2a4c22f1a02d54f65a58cf4169bbc",
  "version_bump_locations": ["pyproject.toml:7", "README.md:128", "nemesis/mcp_stdio.py:132", "nemesis/mcp_server.py:188"],
  "changelog_entry_added": "0.4.0",
  "pre_release_suite_command": ".venv/bin/python -m pytest -q",
  "pre_release_suite_count_measured": "112 passed",
  "ci_run_merge_tip": {"run_id": 49879232677, "sha": "14933856387c26d55fb8885e2394cce51189f520", "conclusion": "success"},
  "ci_run_release_commit": {"run_id": 49880045491, "sha": "58aca948bbc2a4c22f1a02d54f65a58cf4169bbc", "conclusion": "success"},
  "publish_run_id": 49880343439,
  "publish_run_conclusion": "success",
  "publish_view_url": "https://pypi.org/project/nemesis-harness/0.4.0/",
  "pypi_version_confirmed": "0.4.0",
  "pypi_not_yanked": true,
  "pypi_requires_python": ">=3.11",
  "pypi_runtime_dependencies": "zero (requires_dist: null)",
  "pypi_verify_venv": "/tmp/kilo/py314-verify",
  "pypi_verify_install_exit": 0,
  "pypi_verify_nemesis_help_exit": 0,
  "pypi_verify_run_cases_measured": "88 cases, 88 trials",
  "pypi_verify_stdio_exit_codes": {"clean_pin": 0, "clean_verify": 0, "mutated_verify_drift_description_only": 1},
  "pypi_verify_file_exit_codes": {"clean_verify": 0, "drift_verify": 1, "error_verify": 2},
  "untracked_artifacts_left_in_place": ["dist/", "nemesis_harness.egg-info/"],
  "verdict": "RELEASE_COMPLETE"
}
