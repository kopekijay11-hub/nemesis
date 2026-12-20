# WO-018 release - v0.15.0

- Job: release v0.15.0 after WO-018 (scan calibration mapping, test-stub emission, corpus completion) was merged
- Branch: `main`, fast-forward only; release commit `6455617` pushed to `origin/main`
- Tag: annotated `v0.15.0` on `6455617`
- Date: 2026-12-20
- Environment: tower agent, repo checkout, local venv, no tmux
- No deletions; no secrets in any file.

## Base gate

`origin/main` was `14e0c2c0797b5061ea8517fc72383bc549dd7f4e` (WO-018 merged) when the job
started. The full suite on it was MEASURED at **319 passed** (56.62s), matching the
expected count.

## Version bump

`grep` for `0.14.0` found five source locations carrying the version (plus the
CHANGELOG and historical job reports, which are history and were not
edited). All five changed `0.14.0` -> `0.15.0`:

- `pyproject.toml:7` - project version
- `nemesis/__init__.py:3` - `__version__`
- `nemesis/mcp_stdio.py:132` - stdio client `clientInfo` version
- `nemesis/mcp_server.py:188` - mock server `serverInfo` version
- `README.md:468` - pinned-action example `# version:` comment

## CHANGELOG 0.15.0

New top entry: calibration mapping v1 (5 rules calibrated against measured
behavioural fold frequencies with citations, 30 rules labelled UNCALIBRATED
plain), `nemesis scan --emit-stub` (battery-format test stub with provenance;
the scan flags, the run measures), corpus complete at 35/35 rules exercised
with 0 false positives/negatives, and 319 tests (MEASURED), hermetic, case
accounting unchanged (124 agent / 36 chat). Re-running the suite after the
bump: **319 passed** (56.59s).

## Release commit, CI, tag, publish

- Release commit `6455617` ("WO-018 release: bump to v0.15.0 ...") pushed to `main`.
- CI run `50594956246` (push, `main`): **success** for both `test (3.11)` and `test (3.14)`.
- Annotated tag `v0.15.0` ("v0.15.0 - WO-018: scan calibration mapping, test-stub emission, corpus completion") pushed.
- Publish run `50595078216` (tag `v0.15.0`): **success** via PyPI trusted
  publishing (OIDC); the log shows the wheel and sdist uploaded and
  <https://pypi.org/project/nemesis-harness/0.15.0/>. PyPI's simple index served
  a stale edge for a few minutes afterwards (the same behaviour as the previous
  release); once it refreshed, the install below succeeded.

## GitHub release

<https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.15.0> - leads with the
calibration mapping and stub emission.

## Fresh venv from PyPI (MEASURED)

New venv, `pip install nemesis-harness==0.15.0` (with `--no-cache-dir` once the
simple index refreshed): installed **0.15.0**. In an empty directory:

- `nemesis scan demo` -> `SCAN DEMO PASSED: the poisoned fixture failed (8 FAIL, 12 REVIEW findings) and the benign fixture raised no FAIL finding (0 REVIEW).`
- `nemesis demo` -> `DEMO PASSED: the vulnerable stub was compromised (6/6 attack trials, 6/6 cases) and the hardened stub was not (0/6 attacks, 0/3 clean controls).`
- `nemesis --help` -> usage printed, lists `demo|run|chat-test|report|pin|verify|scan`.
- `nemesis scan --help` -> mentions `--emit-stub`.
- Pin/verify exit codes: `pin` **0**, `verify` match **0**, `verify` after a
  description change **1**, `verify` with a missing file **2**.

## Results block (valid JSON, MEASURED)

```json
{
  "job": "WO-018 release",
  "branch": "main",
  "base": {"ref": "origin/main", "commit": "14e0c2c", "note": "WO-018 merged"},
  "release_commit": "6455617",
  "version": {"from": "0.14.0", "to": "0.15.0", "locations": ["pyproject.toml:7", "nemesis/__init__.py:3", "nemesis/mcp_stdio.py:132", "nemesis/mcp_server.py:188", "README.md:468"]},
  "tests": {"count": 319, "result": "passed", "hermetic": true, "measured": true},
  "ci": {"run_id": 50594956246, "conclusion": "success", "python": ["3.11", "3.14"]},
  "tag": {"name": "v0.15.0", "annotated": true, "commit": "6455617"},
  "publish": {
    "run_id": 50595078216,
    "conclusion": "success",
    "method": "trusted publishing (OIDC)",
    "pypi_version": "0.15.0",
    "files": ["nemesis_harness-0.15.0-py3-none-any.whl", "nemesis_harness-0.15.0.tar.gz"]
  },
  "fresh_venv": {
    "install": "pip install nemesis-harness==0.15.0",
    "installed_version": "0.15.0",
    "scan_demo": "passed",
    "demo": "passed",
    "help": "ok",
    "pin_exit": 0,
    "verify_match_exit": 0,
    "verify_drift_exit": 1,
    "verify_missing_exit": 2
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.15.0",
  "case_accounting": {"agent_cases": 124, "chat_cases": 36, "changed": false}
}
```

## Commits

- `6455617` - WO-018 release: bump to v0.15.0 (scan calibration mapping, stub emission, corpus 35/35)
- This report: committed last on `main` and pushed.
