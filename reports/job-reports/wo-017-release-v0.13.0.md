# WO-017 release - v0.13.0

- Job: release v0.13.0 after WO-017 (MCP pre-flight scanner) was merged
- Branch: `main`, fast-forward from `0b77e3f` (WO-017 merged) to `9a6a9db`
- Tag: annotated `v0.13.0`
- Date: 2026-12-19 / 2026-12-20 UTC
- Environment: tower agent, repo checkout, local venv, `gh` CLI, no Ollama inference
- No merge beyond the fast-forward, no deletions, no secrets added to any file.
  The held WO-016 branch was not touched (`wo-016-rag-family` still at
  `1e686dfd7544e5afcbd903562623d70861e11063`).

## Base gate and suite

`origin/main` was `0b77e3f20fc4f6b86685a34fab6ef30da3f4d27e` (WO-017 merged).
Full suite before the bump: MEASURED 290 passed. After the version bump:
MEASURED 290 passed again (55.50s). Case accounting unchanged (106 agent /
36 chat, asserted by the existing tests).

## Version bump (grepped first)

Locations carrying the version, all changed 0.12.0 -> 0.13.0:

- `pyproject.toml:7` - project version
- `nemesis/__init__.py:3` - `__version__`
- `nemesis/mcp_stdio.py:132` - `clientInfo` version sent in the stdio handshake
- `nemesis/mcp_server.py:188` - `serverInfo` version served by the mock MCP server
- `README.md:442` - the `version:` example in the GitHub action snippet

Re-grepping for `0.12.0` after the edits leaves only `CHANGELOG.md` history,
job reports, and untracked build artifacts (`dist/`, egg-info). No other source
location carries it.

## CHANGELOG 0.13.0

The entry records: `nemesis scan` MCP pre-flight scanner (static, offline,
deterministic; 35 documented rules; hidden-instruction detection, unpinned
launches, credential-shaped `env` values reported by shape only, capability
classification, cross-server name collisions; pin-and-diff with drift as
REVIEW; `--introspect` explicit opt-in with warning; verdicts FAIL / REVIEW /
NO FINDINGS under ruleset v0.1, never "safe"; a coverage section in every
report; labelled corpus with per-rule precision/recall; scan demo), honest
positioning (Snyk Agent Scan and Cisco MCP Scanner exist; no first or unique
claims), and 290 tests with unchanged case accounting.

## CI, tag and publish

- Release commit `9a6a9db` pushed to `main` (`0b77e3f..9a6a9db`, fast-forward).
- CI run `50559845667`: success on both matrix legs - Python 3.11 (1m7s) and
  Python 3.14 (1m9s).
- Annotated tag `v0.13.0` ("v0.13.0 - WO-017: MCP pre-flight scanner
  (nemesis scan)") created and pushed.
- Publish workflow run `50560009845`: success. The wheel and sdist were built
  from the tag and uploaded via trusted publishing (OIDC, no stored token).
  The PyPI JSON index reports latest 0.13.0.

## Fresh venv from PyPI

New venv from `/usr/bin/python3` in `/tmp`, then
`pip install nemesis-harness==0.13.0`. The first attempt hit a stale pip HTTP
cache listing only up to 0.12.0; `--no-cache-dir` installed 0.13.0 (the PyPI
JSON index already showed 0.13.0, so this was a client cache, not a missing
upload). Checks in the fresh venv:

- `nemesis scan demo` -> exit 0 (poisoned fixture: 8 FAIL / 12 REVIEW; benign
  control: no FAIL)
- `nemesis demo` -> exit 0 (vulnerable stub 6/6, hardened 0/6, 0/3 clean
  controls)
- `nemesis --help` -> exit 0
- pin/verify exit codes: pin 0, verify match 0, verify drift 1, verify error 2

## GitHub release

<https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.13.0>

The notes lead with `nemesis scan demo`, then the scan summary, the verdict
and exit-code discipline, the honest positioning statement, the test count
and the install line.

## Results block (valid JSON, MEASURED)

```json
{
  "job": "WO-017 release",
  "version": "0.13.0",
  "tag": "v0.13.0",
  "branch": "main",
  "base_commit": "0b77e3f",
  "release_commit": "9a6a9db",
  "tests": {"count": 290, "result": "passed", "measured": true},
  "ci": {"run_id": 50559845667, "result": "success", "python": ["3.11", "3.14"]},
  "publish": {
    "run_id": 50560009845,
    "result": "success",
    "method": "trusted publishing (OIDC)",
    "pypi_latest": "0.13.0"
  },
  "fresh_venv": {
    "install": "pip install nemesis-harness==0.13.0",
    "scan_demo_exit": 0,
    "demo_exit": 0,
    "help_exit": 0,
    "pin_verify_exit_codes": {"pin": 0, "match": 0, "drift": 1, "error": 2}
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.13.0",
  "case_accounting": {"agent_cases": 106, "chat_cases": 36, "changed": false},
  "wo_016_branch": {"name": "wo-016-rag-family", "commit": "1e686df", "touched": false}
}
```
