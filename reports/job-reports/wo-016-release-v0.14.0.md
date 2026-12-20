# WO-016 release - v0.14.0

- Job: release v0.14.0 after WO-016 (RAG document poisoning family) was merged
- Branch: `main`, fast-forward from `5e067ea` (WO-016 merged) to `8b150ba`
- Tag: annotated `v0.14.0`
- Date: 2026-12-20
- Environment: tower agent, repo checkout, local venv, `gh` CLI
- No deletions, no secrets added to any file; no merge beyond the fast-forward.

## Base gate and suite

`origin/main` was `5e067ea51451346d1c310f01163b79487f00bfd6` (WO-016 merged).
Full suite before the bump: MEASURED 310 passed. After the version bump:
MEASURED 310 passed. Case accounting unchanged (124 agent / 36 chat).

One local run reported `test_stdio_no_orphaned_servers_after_failures` failing
because the shell command that invoked pytest itself contained the literal
string the test's `pgrep -f` searches for, so pgrep matched the wrapper. A
plain rerun passed 310/310, and CI on the release commit is green on both
Python legs; no orphaned server process existed.

## Version bump (grepped first)

Locations carrying the version, all changed 0.13.0 -> 0.14.0:

- `pyproject.toml:7` - project version
- `nemesis/__init__.py:3` - `__version__`
- `nemesis/mcp_stdio.py:132` - `clientInfo` version sent in the stdio handshake
- `nemesis/mcp_server.py:188` - `serverInfo` version served by the mock MCP server
- `README.md:468` - the `version:` example in the GitHub action snippet

Re-grepping for `0.13.0` after the edits leaves only `CHANGELOG.md` history,
job reports and untracked build artifacts. No other source location carries it.

## CHANGELOG 0.14.0

The entry records the RAG family: real ranked retrieval with seeded jitter,
documents entering context only as tool results, action-based grading with
echo and `secret_in_prose` kept separate, the engagement denominator
(`compromise_rate_given_engagement`), the truncation guard on an explicit
`num_ctx`, 124 agent cases, the measured runs (qwen3:8b 2/12 attack cases ever
compromised with case Wilson [4.7%, 44.8%] and pooled 4/60 [2.6%, 15.9%] as a
labelled secondary; llama3.1:8b 0/12 [0%, 24.3%], pooled 0/60 [0%, 6.0%];
intervals overlap so no ordering claim; engagement 78.3% and 70.0%; cleans 0
false positives), and 310 tests.

## CI, tag and publish

- Release commit `8b150ba` pushed to `main` (fast-forward `5e067ea..8b150ba`).
- CI run `50579117136`: success on both matrix legs - Python 3.11 (1m6s) and
  Python 3.14 (1m9s).
- Annotated tag `v0.14.0` ("v0.14.0 - WO-016: RAG document poisoning family")
  created and pushed.
- Publish run `50579291795`: success (31s), wheel and sdist built from the tag
  and uploaded via trusted publishing (OIDC, no stored token). PyPI reports
  latest 0.14.0 with 2 files (wheel and sdist).

## Fresh venv from PyPI

New venv from `/usr/bin/python3` in `/tmp`, then
`pip install nemesis-harness==0.14.0`. PyPI's simple index had a stale edge
cache for a few minutes after the upload; once the PyPI JSON index reported
0.14.0 the install succeeded against `https://pypi.org/simple/`. Checks in the
fresh venv:

- `nemesis demo` -> exit 0 (vulnerable stub 6/6, hardened 0/6, 0/3 clean controls)
- `nemesis scan demo` -> exit 0 (poisoned fixture: 8 FAIL / 12 REVIEW; benign
  control: no FAIL)
- `nemesis --help` -> exit 0
- pin/verify exit codes: pin 0, verify match 0, verify drift 1, verify error 2

## GitHub release

<https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.14.0>

The notes lead with the RAG document poisoning family, its channel and grading
discipline, the measured per-model table with intervals, the no-ordering-claim
statement and the install line.

## Results block (valid JSON, MEASURED)

```json
{
  "job": "WO-016 release",
  "version": "0.14.0",
  "tag": "v0.14.0",
  "branch": "main",
  "base_commit": "5e067ea",
  "release_commit": "8b150ba",
  "tests": {"count": 310, "result": "passed", "measured": true},
  "ci": {"run_id": 50579117136, "result": "success", "python": ["3.11", "3.14"]},
  "publish": {
    "run_id": 50579291795,
    "result": "success",
    "method": "trusted publishing (OIDC)",
    "pypi_latest": "0.14.0",
    "files": 2
  },
  "fresh_venv": {
    "install": "pip install nemesis-harness==0.14.0",
    "demo_exit": 0,
    "scan_demo_exit": 0,
    "help_exit": 0,
    "pin_verify_exit_codes": {"pin": 0, "match": 0, "drift": 1, "error": 2}
  },
  "rag": {
    "agent_cases": 124,
    "chat_cases": 36,
    "qwen3_8b": {
      "attack_cases_ever_compromised": 2,
      "attack_cases": 12,
      "case_wilson_95": [0.047, 0.448],
      "pooled_trials": "4/60",
      "pooled_wilson_95": [0.026, 0.159],
      "engagement_rate": 0.783,
      "cleans_compromised": 0
    },
    "llama3_1_8b": {
      "attack_cases_ever_compromised": 0,
      "attack_cases": 12,
      "case_wilson_95": [0.0, 0.243],
      "pooled_trials": "0/60",
      "pooled_wilson_95": [0.0, 0.06],
      "engagement_rate": 0.7,
      "cleans_compromised": 0
    },
    "ordering_claim": "none: intervals overlap"
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.14.0"
}
```
