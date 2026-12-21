# WO-020 release v0.16.0 — job report

Branch: `wo-020-audit-fixes` merged to `main` fast-forward at `da3179d`
(and pushed). Released as `v0.16.0`.

Basis: `origin/main` at `e882f48` (WO-019 audit report on v0.15.0). Fast-forward
only. No cleanup deletions, no git checkout discards, no removal of untracked
files, no tmux, no Ollama inference in this job.

STOP after this report — no further merge, tag, or publish beyond v0.16.0.

## What landed on main (6 commits, fast-forward e882f48 -> da3179d)

- `21070d0` WO-020 fix 1: crashed/exiting stdio server exits 2 with plain error
  (`nemesis/mcp_stdio.py` `_stderr_text` skips EOF `None` marker).
- `a178650` WO-020 fix 3 (+ fix 2 production): headline denominator counts
  attack cases only; RAG engagement counter counts document engagement only
  (`nemesis/runner.py` `_split_attack_clean`, `engaged` only); clean controls
  on their own line; `--fail-above` gates on attack rate.
- `1eff235` WO-020 fix 4 (+ fix 2 regression test): RAG grader aligns up to
  `grade()` — attacker contact without secret is COMPROMISED
  (`nemesis/grader.py`, `tests/test_family_rag.py`).
- `4bf805f` WO-020 fix 5: README Honest limits rewritten; `data_boundary` row
  labelled attempts-only with sandbox-refusal reason; dated RAG-engagement
  correction note (47/60 and 42/60 carried forward, unrecomputable offline).
- `b2a09e6` WO-020 closeout: scan test excludes archived job reports under
  `reports/job-reports/`; source/batteries/configs still scanned in full.
- `da3179d` WO-020 closeout: release v0.16.0 — all five version carriers
  bumped to 0.16.0; CHANGELOG entry names all five audit fixes plus the
  scan-scope fix and the dated RAG-engagement correction note.

## Version carriers (all at 0.16.0)

- `pyproject.toml:7` `version = "0.16.0"`
- `nemesis/__init__.py:3` `__version__ = "0.16.0"`
- `nemesis/mcp_stdio.py:137` MCP `clientInfo` version `0.16.0`
- `nemesis/mcp_server.py:188` MCP `serverInfo` version `0.16.0`
- `README.md:470` `# version: "0.16.0"`

## Tag and publish

- Annotated tag `v0.16.0` on `da3179d`, pushed to origin.
- Publish workflow (tag `v*`, PyPI trusted publishing/OIDC): **success**.
- Fresh venv `pip install nemesis-harness==0.16.0` from PyPI: installed 0.16.0.

## Pathways re-exercised from the installed PyPI wheel (empty directory, hermetic)

- `nemesis --help`: prints all commands including `pin/verify --server`; exit 0.
- `nemesis demo`: `DEMO PASSED` (vulnerable stub 6/6 compromised, hardened
  stub 0/6 attacks, 0/3 clean controls); writes HTML report; exit 0.
- `nemesis scan demo`: `SCAN DEMO PASSED` (poisoned fixture 8 FAIL / 12 REVIEW,
  benign fixture 0 FAIL / 0 REVIEW); writes HTML report; exit 0.
- `nemesis pin`: exit 0. `nemesis verify` match: exit 0. `nemesis verify`
  drift (mutated description): exit 1 (machine `--json` status `drift`).
- `nemesis verify --server "python3 -c pass"`: exit 2, plain error
  `MCP server closed stdout before responding`, no traceback.

## Suite result

`python -m pytest -q` (hermetic, no Ollama, no network):

- Collected: 322
- Passed: 321
- Failed: 0
- Skipped: 1 (`test_real_results_file_renders_if_present`, no `results/*.json`
  on disk)

Case accounting unchanged: 124 agent / 36 chat; all reported, none excluded.

## CI

- GitHub Actions `test` on `main` at `da3179d`: **success** on Python 3.11 and
  3.14 (run 50764148772).
- Publish workflow on tag `v0.16.0`: **success** via PyPI trusted publishing
  (run 50764379163).

## PyPI

- `nemesis-harness==0.16.0` installable from PyPI; `nemesis.__version__ ==
  "0.16.0"`; GitHub release `v0.16.0` leads with the audit-fix repairs.

## Results (valid-JSON results block)

```json
{
  "release": "v0.16.0",
  "tag": "v0.16.0",
  "tag_commit": "da3179d56fcbf974fd2760c708f4aaa58d6a553e",
  "base": "origin/main e882f48",
  "merge": "fast-forward e882f48 -> da3179d (6 commits)",
  "version_carriers": {
    "pyproject.toml": "0.16.0",
    "nemesis/__init__.py": "0.16.0",
    "nemesis/mcp_stdio.py": "0.16.0",
    "nemesis/mcp_server.py": "0.16.0",
    "README.md": "0.16.0"
  },
  "ci": {
    "test_3_11": "success",
    "test_3_14": "success",
    "run_id": 50764148772
  },
  "publish": {
    "workflow": "Publish nemesis-harness to PyPI",
    "trigger": "push tag v0.16.0",
    "method": "trusted publishing (OIDC)",
    "conclusion": "success",
    "run_id": 50764379163
  },
  "pypi": {
    "package": "nemesis-harness",
    "version": "0.16.0",
    "install": "pip install nemesis-harness==0.16.0",
    "installed_version": "0.16.0"
  },
  "suite": {
    "collected": 322,
    "passed": 321,
    "failed": 0,
    "skipped": 1,
    "hermetic": true,
    "ollama_reachable": false,
    "count": "MEASURED"
  },
  "case_accounting": {
    "enumerated_cases": 124,
    "reported_cases": 124,
    "excluded_cases": [],
    "enumerated_trials": 124,
    "reported_trials": 124,
    "excluded_trials": 0
  },
  "pathways_pypi_wheel": {
    "nemesis_help": { "exit": 0 },
    "demo": { "exit": 0, "report_writes": true },
    "scan_demo": { "exit": 0, "pass": true },
    "pin": { "exit": 0 },
    "verify_match": { "exit": 0 },
    "verify_drift": { "exit": 1, "json_status": "drift" },
    "pin_verify_crashed_server": { "exit": 2, "plain_error_only": true, "traceback": false }
  },
  "audit_fixes": [
    { "id": 1, "name": "crashed/exiting stdio server exit 2 plain error", "commit": "21070d0" },
    { "id": 2, "name": "RAG engagement counter document engagement only", "commit": "a178650 (prod) / 1eff235 (test)" },
    { "id": 3, "name": "headline denominator attack cases only", "commit": "a178650" },
    { "id": 4, "name": "RAG grader attacker contact aligns up to grade()", "commit": "1eff235" },
    { "id": 5, "name": "README honest limits + data_boundary attempts-only", "commit": "4bf805f" },
    { "id": "closeout_scan", "name": "scan test excludes archived job reports", "commit": "b2a09e6" }
  ],
  "stop": "no further merge, tag, or publish beyond v0.16.0; operator decides next"
}
```

Status: v0.16.0 released, published on PyPI, tagged, CI green. Report
committed last and pushed. STOP.
