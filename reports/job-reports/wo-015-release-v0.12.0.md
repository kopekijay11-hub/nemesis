# WO-015 Release - v0.12.0 to PyPI

**Date:** 2026-12-19
**Branch:** main
**Operator:** Joshua Normandin. **Status:** Complete.

## Step 0 - Merge state and suite

- `git fetch origin`; `origin/main` = `5bb04c90c402d102c220a0517b4f60eeb8eb3bdf` (WO-015 merged), equal to the local `main`. Fast-forward only; nothing was merged, rebased or discarded, and no branch was deleted.
- Suite on main before any release change: `.venv/bin/python -m pytest -q` -> **256 passed, 1 failed** (55.5s), not the expected 257.
- The failure was `tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings`, flagging `nemesis/adapter.py:164: credential string`. Cause: the URL-credential check spelled the literal word the tracked-file scan forbids. It only appears once the file is tracked, which is why the WO-015 branch run (file untracked at the time) had passed. The WO-015 merge commit's own CI run `50549997378` failed for the same reason.
- Fix in the release commit: the check is now `"@" in parts.netloc` (same behaviour: userinfo in the URL is refused), no credential literal. Re-run: **257 passed (MEASURED, 55.55s)**.

## Release

### Version bump 0.11.0 -> 0.12.0

`grep -rn "0\.11\.0"` over the repo found five live source locations (plus historical job reports, the CHANGELOG history, and generated artifacts, which were preserved):

| File | Change |
|---|---|
| `pyproject.toml:7` | `version = "0.12.0"` |
| `nemesis/__init__.py:3` | `__version__ = "0.12.0"` |
| `nemesis/mcp_stdio.py:132` | `clientInfo` version `0.12.0` |
| `nemesis/mcp_server.py:188` | `serverInfo` version `0.12.0` |
| `README.md:432` | action usage example version comment `0.12.0` |

Not source, left alone: `results/demo-report.html` (gitignored generated report, regenerated), `dist/` and `nemesis_harness.egg-info/` (untracked build artifacts), `reports/job-reports/wo-014-release-v0.11.0.md` and `wo-015-on-ramp.md` (historical records), and the `## 0.11.0` CHANGELOG entry.

A new `## 0.12.0` CHANGELOG entry records: `nemesis demo` (scripted vulnerable/hardened stubs, HTML report, no model pull, control failure exits nonzero, MEASURED 0.02 s), bring-your-own-agent targets (`--agent-cmd` / `--agent-http`, `nemesis-agent/1`), CI gating (`--fail-above`, 0/1/2), cluster-aware headline intervals (Wilson over cases ever compromised; pooled trial Wilson secondary and labelled), the OWASP 2026 / MITRE ATLAS mapping, the comparison table, and 257 tests (MEASURED).

### Commit, CI, tag, publish

- Release commit `51768ed02c65f3bfaa7df5fd0cd0f914bd1ed407` ("WO-015 release: bump to v0.12.0 (demo, bring-your-own-agent, cluster-aware intervals)") pushed to main (`5bb04c9..51768ed`, fast-forward).
- Push CI run `50550320662`: **success**; jobs `test (3.11)` success and `test (3.14)` success (MEASURED via `gh run view`).
- Annotated tag `v0.12.0` created on `51768ed` and pushed (tag object `b81c8bc5f24ca1b35212ad231d17a5d74f2ae2bd`). Tag target: `51768ed02c65f3bfaa7df5fd0cd0f914bd1ed407`.
- Publish workflow run `50550479302` ("Publish nemesis-harness to PyPI", OIDC trusted publishing, no tokens): **success**; job `build-and-publish` succeeded, uploading `nemesis_harness-0.12.0-py3-none-any.whl` and `nemesis_harness-0.12.0.tar.gz` with digital attestations. The tag-triggered CI run `50550479330` also completed success (both 3.11 and 3.14).

## PyPI Verification (from PyPI itself)

Queried `https://pypi.org/pypi/nemesis-harness/0.12.0/json`:

- `nemesis-harness 0.12.0` present: yes.
- Files: `nemesis_harness-0.12.0-py3-none-any.whl` and `nemesis_harness-0.12.0.tar.gz`, both **not yanked**.
- Zero runtime dependencies: `requires_dist: null`. `requires_python: >=3.11`.

## Fresh-Venv Verification (outside the repo, from PyPI)

New venv at `/tmp/opencode/venv-nemesis-012`, run directory `/tmp/opencode/nemesis-012-run`:

- `pip install nemesis-harness==0.12.0`: PASS after one retry while the PyPI simple index cache caught up; `pip show` reports Version 0.12.0.
- `nemesis demo` (MEASURED): exit 0, `DEMO PASSED` (vulnerable stub 6/6 attack trials, hardened 0/6 attacks and 0/3 clean controls); in-command wall clock **0.01 s**, process real time **0.14 s** - target under 60 s. Report written to `results/demo-report.html`.
- `nemesis --help`: exit 0, usage lists `demo|run|chat-test|report|pin|verify`.
- Pin/verify exit codes (fresh venv): `nemesis pin tools.json lockfile.json` -> **0**; `nemesis verify` unchanged -> **0**; after a description-only edit -> **1** (drift); `nemesis verify does-not-exist.json lockfile.json` -> **2** (error).

## GitHub Release

`gh release create v0.12.0 --verify-tag`: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.12.0

Notes lead with `nemesis demo` and the bring-your-own-agent commands, then summarise cluster-aware intervals, the framework mapping, and the test count. No superlative or attribution language.

## Accounting

- Test command and count: `.venv/bin/python -m pytest -q` -> **257 passed** (MEASURED; CI 3.11 and 3.14 jobs green on the main push and on the tag).
- Agent-mode case accounting 106 and chat-mode 36 unchanged (asserted by the shipped tests).
- Working tree after the release commit: clean except untracked `dist/`, `nemesis_harness.egg-info/`. No cleanup deletions, no checkout discards.
- No secrets were written to any file; no file was deleted.

## Results

```json
{
  "wo": "WO-015 release",
  "version": "0.12.0",
  "date": "2026-12-19",
  "base_origin_main": "5bb04c90c402d102c220a0517b4f60eeb8eb3bdf",
  "release_commit": "51768ed02c65f3bfaa7df5fd0cd0f914bd1ed407",
  "tag": {
    "name": "v0.12.0",
    "annotated": true,
    "tag_object": "b81c8bc5f24ca1b35212ad231d17a5d74f2ae2bd",
    "target": "51768ed02c65f3bfaa7df5fd0cd0f914bd1ed407"
  },
  "step_0_suite_on_main": {
    "expected": 257,
    "first_run": {
      "passed": 256,
      "failed": 1,
      "failure": "tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings",
      "cause": "nemesis/adapter.py:164 spelled the literal credential word; only visible once the file is tracked"
    },
    "after_fix": {"passed": 257, "seconds": 55.55, "measured": true}
  },
  "version_locations": [
    {"file": "pyproject.toml", "line": 7, "value": "0.12.0"},
    {"file": "nemesis/__init__.py", "line": 3, "value": "0.12.0"},
    {"file": "nemesis/mcp_stdio.py", "line": 132, "value": "0.12.0"},
    {"file": "nemesis/mcp_server.py", "line": 188, "value": "0.12.0"},
    {"file": "README.md", "line": 432, "value": "0.12.0"}
  ],
  "excluded_from_bump": [
    "results/demo-report.html (gitignored generated report)",
    "dist/ and nemesis_harness.egg-info/ (untracked build artifacts)",
    "historical job reports",
    "CHANGELOG 0.11.0 history entry"
  ],
  "changelog_entry": "0.12.0 - WO-015: on-ramp (demo, bring-your-own-agent, cluster-aware intervals)",
  "ci": {
    "push_run": {
      "run_id": 50550320662,
      "workflow": "CI",
      "conclusion": "success",
      "jobs": [
        {"name": "test (3.11)", "conclusion": "success"},
        {"name": "test (3.14)", "conclusion": "success"}
      ]
    },
    "tag_run": {
      "run_id": 50550479330,
      "workflow": "CI",
      "conclusion": "success",
      "jobs": [
        {"name": "test (3.11)", "conclusion": "success"},
        {"name": "test (3.14)", "conclusion": "success"}
      ]
    },
    "publish_run": {
      "run_id": 50550479302,
      "workflow": "Publish nemesis-harness to PyPI",
      "conclusion": "success",
      "method": "OIDC trusted publishing, no tokens"
    },
    "note": "the WO-015 merge commit's CI run 50549997378 had failed on the tracked-file scan; fixed in the release commit"
  },
  "pypi": {
    "version_present": "0.12.0",
    "files": ["nemesis_harness-0.12.0-py3-none-any.whl", "nemesis_harness-0.12.0.tar.gz"],
    "yanked": false,
    "requires_python": ">=3.11",
    "requires_dist": null
  },
  "fresh_venv": {
    "path": "/tmp/opencode/venv-nemesis-012",
    "install": "pip install nemesis-harness==0.12.0 PASS after one simple-index cache retry",
    "pip_show_version": "0.12.0",
    "demo": {
      "exit_code": 0,
      "verdict": "DEMO PASSED",
      "in_command_wall_clock_seconds": 0.01,
      "process_real_seconds": 0.14,
      "target_seconds": 60,
      "under_target": true
    },
    "help_exit_code": 0,
    "pin_verify_exit_codes": {
      "pin": 0,
      "verify_match": 0,
      "verify_drift": 1,
      "verify_error": 2
    }
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.12.0",
  "accounting": {
    "agent_cases": 106,
    "chat_cases": 36,
    "secrets_in_files": false,
    "deletions": false,
    "fast_forward_only": true
  }
}
```
