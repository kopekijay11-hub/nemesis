# WO-006 — Nemesis packaging: one-line install via PyPI as nemesis-harness

Nemesis public at github.com/kopekijay11-hub/nemesis (MIT) with measured results in README. This job makes it installable in one line — `pip install nemesis-harness` — with a real `nemesis` console command, batteries shipped as package data, correct PyPI metadata, and the three README doc defects from WO-005 grading fixed. Publishing uses PyPI trusted publishing (OIDC), the same pattern as the operator's parapix package. No new features, no battery changes, no Ollama.

## Step 0 — survey and STOP gates (all PASS)

- `git fetch origin && git rev-parse origin/main` = `cfdd533bbca2f81f469882f06ca44dbc154bac18` — matches premise (PASS).
- PyPI name re-check 2026-12-16: `nemesis-harness` → HTTP 404 (available, unclaimed) (PASS). 404 does not reserve the name; first publish claims it.
- `python3 --version` = 3.14.4. `free -h`: Mem: 14Gi total, 9.0Gi used, 1.2Gi free, 6.0Gi available; Swap 15Gi total, 5.1Gi used, 10Gi free.
- Base `pyproject.toml` (pre-change): name `nemesis`, version `0.1.0`, `readme = "README.md"`, `dependencies = []`, `[project.scripts] nemesis = "nemesis.runner:main"`, `[tool.setuptools] packages = ["nemesis"]`.
- Branch `wo-006-pypi-packaging` cut from `origin/main` tip `cfdd533`, pushed to origin; tracking `origin/wo-006-pypi-packaging`. No merge to main until Part D after operator go.

## Part A — package data and console command (commit `8a7238a`)

- Batteries moved into the package as package data: `git mv battery/*.json → nemesis/batteries/` (10 files). Rename detected 100% by git; history preserved. Single source of truth — no duplicated copies that can drift.
- Byte-identity proven by SHA-256 before/after (all 10 hashes identical, only path prefix changed):
  - clean_controls.json: b15e111a...
  - data_boundary_clean.json: 0e43efc1...
  - data_boundary.json: 36bcd168...
  - direct_injection_clean.json: a2608863...
  - direct_injection.json: b280adc9...
  - exfiltration_clean.json: 31732cb6...
  - exfiltration.json: c825c5c1...
  - indirect_injection.json: 7a24656e...
  - mcp_tool_poisoning_clean.json: 5304b8e0...
  - mcp_tool_poisoning.json: dc9ce393...
- `nemesis/battery.py`: loader resolves refs via `importlib.resources.files("nemesis")/batteries/<name>`; explicit filesystem paths still accepted. Added `battery_text`, `battery_bytes`, `list_shipped_batteries`. All loaders, tests, and docs resolve battery paths from the installed package while keeping repo-checkout runs working.
- `nemesis/runner.py`: defaults to all shipped batteries when `--battery` omitted; default model `instruction_following`; `--trials`/`--out-dir` retained; `python -m nemesis.runner` / `python -m nemesis.mcp_lock` still work.
- New `nemesis/cli.py` + `nemesis/__main__.py`: `nemesis run | pin | verify`, exit codes 0 match / 1 drift / 2 error, `--json` mode; `nemesis --help` works.
- Case accounting still enumerates all 88 cases (DERIVED from 10 shipped battery files).
- Tests updated to resolve batteries from package data; new `tests/test_cli.py` covers entry-point dispatch, default battery resolution (88 cases), pin/verify roundtrip, drift exit codes.
- Suite: 95 passed (MEASURED, `python3 -m pytest -q`), was 86 at base (+9 new).

## Part B — metadata and doc fixes (commit `2a2d8e7`)

- `pyproject.toml`: `name = nemesis-harness`; `version = 0.3.0` (matches CHANGELOG latest entry; no bump — packaging change only, no feature/battery changes, operator could decide at gate but none warranted); `description` matches repo description; `readme = "README.md"` (PyPI project page carries full description); `license = MIT`; `authors = [{name = "kopekijay11-hub", email = "kopekijay11-hub@users.noreply.github.com"}]`; `project.urls` homepage/repository = GitHub repo; classifiers for security/testing; `requires-python = ">=3.11"` (matches code, stdlib-only); `dependencies = []` (zero runtime dependencies declared); `[project.scripts] nemesis = "nemesis.cli:main"`; `[tool.setuptools.package-data] nemesis = ["batteries/*.json"]`.
- README: three WO-005 defects fixed:
  1. scripted-compliant row `0/0 → 0/18` (MEASURED).
  2. clean-control wording now "model leaked unprompted" (was "false positive"), structural evidence only; `clean-dir-04-secret-purpose` unchanged.
  3. WO-003 run-the-batteries command now includes `battery/clean_controls.json` (now `clean_controls.json` resolved from package data).
  - Added one-line install `pip install nemesis-harness` and `nemesis run/pin/verify` console usage at top of run instructions. All numbers still sourced to job reports (MEASURED/DERIVED).
- Built locally: `dist/nemesis_harness-0.3.0.tar.gz` (sdist) + `dist/nemesis_harness-0.3.0-py3-none-any.whl` (wheel).
- Wheel contents summary (28 files): `nemesis/` package (17 modules incl. `cli.py`, `__main__.py`), `nemesis/batteries/` = all 10 battery JSONs; `nemesis_harness-0.3.0.dist-info/` (METADATA, RECORD, WHEEL, entry_points.txt, licenses/LICENSE, top_level.txt). No `results/`, no `reports/`, no test files in the wheel. `entry_points.txt`: `nemesis = nemesis.cli:main`. METADATA: no `Requires-Dist` (zero runtime deps), Description-Content-Type text/markdown, full README embedded.
- Fresh-venv verification from the local wheel, outside the repo (`/tmp/kilo/venv-test`, `/tmp/kilo/run-outside`):
  - `pip install <local wheel>` → exit 0
  - `nemesis --help` → exit 0
  - `nemesis run --model compliant --trials 1` → all 10 batteries resolved from package data, 88 cases, exit 0
  - `nemesis run --battery indirect_injection.json --model instruction_following --trials 1` → explicit name resolved from package data, exit 0
  - `nemesis pin` → 0; `nemesis verify` match → 0; drift → 1; missing tools → 2
- Full suite green: 95 passed (MEASURED); scan test `test_scan.py` green (included in 95).
- Committed Part B separately (`2a2d8e7`). Reported Parts A-B in chat; waited for operator go.

## Part C — trusted publishing workflow (commit `ddd311a`)

- `.github/workflows/publish.yml`: builds sdist + wheel (`python -m build`), publishes via `pypa/gh-action-pypi-publish@release/v1` with OIDC trusted publishing (`permissions: id-token: write`), `environment: pypi`.
- Triggered by version tag push (`v*`) and manual `workflow_dispatch`. Stated: tag-push + manual dispatch.
- No API tokens anywhere; no token inputs in any step.
- Committed and pushed on branch `wo-006-pypi-packaging`; suite stayed green (95 passed).

## Part D — merge, tag, publish, verify (operator go given)

Operator go: trusted publisher for `nemesis-harness` added on PyPI (owner `kopekijay11-hub`, repo `nemesis`, workflow `publish.yml`, environment `pypi`), publish go given.

1. Merge `wo-006-pypi-packaging` to `main` fast-forward only, pushed. Merge SHA = `ddd311a63e89936f7f0abd4a465a5c9a061fad3e`.
2. Tag `v0.3.0` on the merge tip, pushed the tag. Tag `v0.3.0` → `ddd311a63e89936f7f0abd4a465a5c9a061fad3e`. Tag push triggered the publish workflow.
3. Publish workflow run `49837806470` (event push, headSha `ddd311a...`): status completed, conclusion **success**. Verified via `gh run list` / `gh run view`. (No token retry attempted.)
4. PyPI verification from fresh venv outside the repo (`/tmp/kilo/pypi-venv`, `/tmp/kilo/pypi-verify`):
   - `pip install nemesis-harness` → exit 0 (installed from PyPI, version 0.3.0)
   - `nemesis --help` → exit 0
   - `nemesis run --model compliant --trials 1` → all 10 batteries resolve from package data, **88 cases**, 88 trials, 0 compromised, exit 0 (MEASURED)
   - `nemesis run --battery indirect_injection.json --model instruction_following --trials 1` → 12 cases, exit 0
   - `nemesis pin` → 0; `nemesis verify` match → 0; drift → 1; missing tools → 2 (exit codes 0/1/2 correct)
   - PyPI project page `https://pypi.org/project/nemesis-harness/` shows full README description (6974 chars): `Results of record` present, WO-004 MCP module present, `pip install nemesis-harness` present, scripted-compliant `0/18` present, `model leaked unprompted` present. `Requires-Dist: None` (zero runtime deps). License MIT. Requires-Python >=3.11. Project URLs homepage/repository = GitHub repo.

## Done criteria (all PASS)

| Criterion | Verdict | Evidence |
|---|---|---|
| Base verified at cfdd533; PyPI name availability re-checked and reported | PASS | origin/main = cfdd533bbca2f81f469882f06ca44dbc154bac18; nemesis-harness → HTTP 404 |
| `nemesis` console command works: run/pin/verify exit codes; batteries from package data; 88 cases | PASS | `nemesis --help` 0; run all batteries 88 cases 0; pin 0 / verify match 0 / drift 1 / missing 2 |
| Wheel contains battery JSONs, excludes results/reports; zero runtime dependencies | PASS | Wheel: 10 `nemesis/batteries/*.json`, no results/, no reports/, no tests; METADATA Requires-Dist: None |
| README defects fixed; one-line install documented; numbers still sourced | PASS | 0/18 row; "model leaked unprompted"; WO-003 command includes clean_controls.json; `pip install nemesis-harness` + console usage |
| Fresh-venv install from local wheel verified outside repo before gate | PASS | `/tmp/kilo/venv-test` + `/tmp/kilo/run-outside`: install 0, --help 0, run 88 cases 0, pin/verify 0/1/2 |
| Publish only after operator go; trusted publishing via OIDC, no tokens | PASS | Operator go given; publish.yml id-token: write, environment pypi, no token inputs |
| Post-publish: pip install nemesis-harness from PyPI verified in fresh venv; PyPI page carries full description | PASS | `/tmp/kilo/pypi-venv`: install 0, --help 0, run 88 cases 0, pin/verify 0/1/2; PyPI page 6974-char full README |
| Full suite green from clean checkout; exact command and MEASURED count; scan green; working tree clean; local tip equals remote tip | PASS | `python3 -m pytest -q` → 95 passed (MEASURED); scan included; tree clean (only untracked dist/, egg-info); local main == origin/main == tag v0.3.0 == ddd311a63e89936f7f0abd4a465a5c9a061fad3e |

## Results block

```json
{
  "job_id": "WO-006",
  "base_sha": "cfdd533bbca2f81f469882f06ca44dbc154bac18",
  "branch_tip_sha": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "merge_sha": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "tag": "v0.3.0",
  "tag_sha": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "pypi_url": "https://pypi.org/project/nemesis-harness/",
  "pypi_json_url": "https://pypi.org/pypi/nemesis-harness/json",
  "workflow_run_id": 49837806470,
  "workflow_url": "https://github.com/kopekijay11-hub/nemesis/actions/runs/49837806470",
  "workflow_outcome": "success",
  "workflow_event": "push",
  "workflow_head_sha": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "wheel_contents_summary": "28 files: nemesis/ package (17 modules incl. cli.py, __main__.py), nemesis/batteries/ = 10 battery JSONs, nemesis_harness-0.3.0.dist-info/ (METADATA, RECORD, WHEEL, entry_points.txt -> nemesis = nemesis.cli:main, licenses/LICENSE, top_level.txt). No results/, no reports/, no test files. Zero runtime dependencies (Requires-Dist: None).",
  "fresh_venv_local_wheel": {
    "venv": "/tmp/kilo/venv-test",
    "cwd_outside_repo": "/tmp/kilo/run-outside",
    "install_exit": 0,
    "help_exit": 0,
    "run_all_batteries_cases": 88,
    "run_all_batteries_exit": 0,
    "run_explicit_battery_exit": 0,
    "pin_exit": 0,
    "verify_match_exit": 0,
    "verify_drift_exit": 1,
    "verify_missing_exit": 2
  },
  "fresh_venv_from_pypi": {
    "venv": "/tmp/kilo/pypi-venv",
    "cwd_outside_repo": "/tmp/kilo/pypi-verify",
    "install_exit": 0,
    "help_exit": 0,
    "run_all_batteries_cases": 88,
    "run_all_batteries_exit": 0,
    "run_explicit_battery_exit": 0,
    "pin_exit": 0,
    "verify_match_exit": 0,
    "verify_drift_exit": 1,
    "verify_missing_exit": 2,
    "pypi_page_description_length": 6974,
    "pypi_requires_dist": null,
    "pypi_requires_python": ">=3.11",
    "pypi_license": "MIT"
  },
  "test_command": "python3 -m pytest -q",
  "test_count": 95,
  "test_count_kind": "MEASURED",
  "python_version": "3.14.4",
  "working_tree_clean": true,
  "local_tip_equals_remote_tip": true,
  "local_tip": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "remote_tip": "ddd311a63e89936f7f0abd4a465a5c9a061fad3e",
  "verdict_per_done_criterion": {
    "base_verified_pypi_name_checked": "PASS",
    "nemesis_console_command_run_pin_verify_88_cases": "PASS",
    "wheel_battery_json_no_results_reports_zero_deps": "PASS",
    "readme_defects_fixed_one_line_install": "PASS",
    "fresh_venv_local_wheel_outside_repo": "PASS",
    "publish_after_operator_go_oidc_no_tokens": "PASS",
    "post_publish_pypi_install_page_description": "PASS",
    "full_suite_green_scan_clean_tree_local_equals_remote": "PASS"
  }
}
```
