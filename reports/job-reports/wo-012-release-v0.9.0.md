# WO-012 Release — v0.9.0 to PyPI

**Date:** 2026-12-18
**Branch:** main
**Base:** origin/main = `38439d56bb78b18eda303aa8e43ed04cb41df072` (WO-012 job report)
**Release commit:** `289ee7eaae680c2e9602cadf82c700c1387cd333`
**Tag:** v0.9.0 (annotated; tag object `f14e206270f0d7d17a280ef0abf0445fda8c2827`, target `289ee7eaae680c2e9602cadf82c700c1387cd333`)
**Operator:** Joshua Normandin. **Status:** Complete.

## Summary

WO-012 was already merged when this work order started: `origin/main` equalled `origin/wo-012-html-report` at `38439d56bb`, so no merge action was taken. The suite was green on main (188 passed, MEASURED), the version was bumped 0.8.0 -> 0.9.0 everywhere it is current, the release commit was pushed with CI green, annotated tag v0.9.0 was pushed, the publish workflow completed successfully (run 50241874631), PyPI serves nemesis-harness 0.9.0 (not yanked, zero runtime dependencies, requires_python >=3.11), a fresh venv outside the repo verified the PyPI artifact (help, report help, a 106-case scripted run with an HTML report containing the verdict and not the fixture secret, and the standalone report command), and the GitHub release page was created.

## Step 0 — Merge state and suite

- `git fetch origin`: `origin/main` = `38439d56bb78b18eda303aa8e43ed04cb41df072`, `origin/wo-012-html-report` = `38439d56bb78b18eda303aa8e43ed04cb41df072`. Branch tip matched the required `38439d56bb` (WO-012 job report).
- State found: **already merged** (operator merge). Action taken: none — no fast-forward was needed, nothing was pushed for the merge, and there was no force, rebase or merge commit.
- Suite on main before any release change:

```bash
python3 -m pytest -q
```

Result: **188 passed in 37.84s** (MEASURED).

## Version bump (0.8.0 -> 0.9.0)

`grep -rn "0\.8\.0"` over the repo found four current-version references plus the demo report; all were updated:

| File | Line | Change |
|---|---|---|
| `pyproject.toml` | 7 | `version = "0.8.0"` -> `"0.9.0"` |
| `README.md` | 241 | action example comment `# version: "0.8.0"` -> `"0.9.0"` |
| `nemesis/mcp_stdio.py` | 132 | clientInfo `"version": "0.8.0"` -> `"0.9.0"` |
| `nemesis/mcp_server.py` | 188 | serverInfo `"version": "0.8.0"` -> `"0.9.0"` |
| `reports/wo-012-sample-report.html` | 94 | demo report regenerated from scripted data; footer version now 0.9.0 |

Historical references were preserved: `CHANGELOG.md` 0.8.0 entry and the WO-011/WO-012 job reports still say 0.8.0. A post-change grep finds 0.8.0 only in those historical records.

CHANGELOG gained a 0.9.0 entry at the top: HTML report front door (`nemesis report`, `--html` on `run`/`chat-test`, stdlib-only, schemas 1/2/3, HTML-escaped and secret-redacted, safe to share), exit codes 0/2, 188 tests.

The suite was re-run after the bump: **188 passed in 37.76s** (MEASURED).

## Release commit, CI and tag

- Release commit: `289ee7eaae680c2e9602cadf82c700c1387cd333` ("WO-012 release: bump to v0.9.0 (HTML report front door)"), pushed to origin/main.
- CI on the release push (run `50241716980`, workflow "CI", ref `main`, head `289ee7e`): **success**, jobs `test (3.11)` success and `test (3.14)` success. CI was green before tagging.
- Annotated tag `v0.9.0` on the release commit; tag object `f14e206270f0d7d17a280ef0abf0445fda8c2827`; target commit `289ee7eaae680c2e9602cadf82c700c1387cd333`; pushed to origin. `git cat-file -t v0.9.0` = `tag`.
- Tag push also triggered a CI run (`50241874536`, ref `v0.9.0`): **success** (jobs 3.11 and 3.14).
- Publish workflow run `50241874631` (workflow "Publish nemesis-harness to PyPI", ref `v0.9.0`, head `289ee7e`): **success**, job `build-and-publish` success (OIDC trusted publishing, no tokens). Watched to completion; the tag was not moved or re-created.

## PyPI verification

`https://pypi.org/pypi/nemesis-harness/0.9.0/json` (MEASURED):

- `name`: nemesis-harness, `version`: 0.9.0
- `requires_dist`: null (zero runtime dependencies)
- `requires_python`: `>=3.11`
- Files: `nemesis_harness-0.9.0-py3-none-any.whl` and `nemesis_harness-0.9.0.tar.gz`, both `yanked: false`

The project-level endpoint briefly lagged right after publish (latest still 0.8.0, 0.9.0 absent from the releases map); re-checked shortly after it shows `latest: 0.9.0` and `0.9.0 in releases: True`, with both files not yanked.

## Fresh-venv verification (outside the repo)

Venv: `/tmp/opencode/venv-nemesis-0.9.0`, created with `python3 -m venv`, work directory `/tmp/opencode`.

| Check | Result |
|---|---|
| `pip install nemesis-harness==0.9.0` | Installed 0.9.0. A plain install first failed because the local index cache listed only up to 0.8.0; `--no-cache-dir --index-url https://pypi.org/simple` installed it (same behaviour as the WO-010 and WO-011 releases) |
| Installed dependencies | `pip list` shows only `nemesis-harness 0.9.0` and `pip`; `pip show` prints an empty `Requires:` |
| `nemesis --help` | exit 0 |
| `nemesis report --help` | exit 0 |
| `nemesis run --model compliant --html ...` (all shipped batteries) | 106 cases resolved, 106 trials, 0 compromised, exit 0; report written |
| Report contents | verdict sentence `Held against all 70 attacks; clean controls raised 0 false alarms.` present; fixture secret string absent; `106 cases enumerated, 106 reported` present; version footer 0.9.0 |
| `nemesis report <results.json> -o <report.html>` | exit 0; same verdict, secret absence and case-accounting checks |

## GitHub release

Created: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.9.0 (not draft, not prerelease). Notes cover the one-page HTML report (plain-English verdict, per-family rates with intervals, outcome classes, honest-limits footer, safe to share), the install command and the authorized-use note.

## Done criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| Merge state found and acted on | PASS | Already merged at 38439d56bb; no action needed |
| Suite green on main before release change | PASS | 188 passed (MEASURED) |
| Version 0.9.0 everywhere current | PASS | 5 files updated; historical entries preserved |
| CHANGELOG 0.9.0 entry | PASS | HTML report front door, 188 tests |
| Release commit pushed | PASS | 289ee7e on origin/main |
| CI green before tagging | PASS | run 50241716980 success |
| Annotated tag v0.9.0 pushed | PASS | Tag object f14e206, target 289ee7e |
| Publish workflow success | PASS | run 50241874631 success |
| PyPI verification | PASS | 0.9.0, not yanked, no dependencies, >=3.11 |
| Fresh-venv verification | PASS | install, help, report help, 106-case run with report, standalone report |
| GitHub release page | PASS | v0.9.0 release created |

## Machine-readable summary

```json
{
  "job_id": "WO-012-release",
  "merge_state_found": "origin/main already equalled origin/wo-012-html-report at 38439d56bb78b18eda303aa8e43ed04cb41df072 (operator merge)",
  "merge_action_taken": "none",
  "main_tip_sha_at_report_write": "289ee7eaae680c2e9602cadf82c700c1387cd333",
  "release_commit_sha": "289ee7eaae680c2e9602cadf82c700c1387cd333",
  "tag": {"name": "v0.9.0", "type": "annotated", "tag_object_sha": "f14e206270f0d7d17a280ef0abf0445fda8c2827", "target_sha": "289ee7eaae680c2e9602cadf82c700c1387cd333"},
  "ci_runs": [
    {"id": 50241716980, "workflow": "CI", "ref": "main", "head_sha": "289ee7eaae680c2e9602cadf82c700c1387cd333", "conclusion": "success"},
    {"id": 50241874536, "workflow": "CI", "ref": "v0.9.0", "head_sha": "289ee7eaae680c2e9602cadf82c700c1387cd333", "conclusion": "success"}
  ],
  "publish_run": {"id": 50241874631, "workflow": "Publish nemesis-harness to PyPI", "ref": "v0.9.0", "head_sha": "289ee7eaae680c2e9602cadf82c700c1387cd333", "conclusion": "success"},
  "pypi": {
    "name": "nemesis-harness",
    "version": "0.9.0",
    "yanked": false,
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": ["nemesis_harness-0.9.0-py3-none-any.whl", "nemesis_harness-0.9.0.tar.gz"],
    "project_endpoint_latest_after_recheck": "0.9.0"
  },
  "fresh_venv": {
    "path": "/tmp/opencode/venv-nemesis-0.9.0",
    "install": "pip install --no-cache-dir --index-url https://pypi.org/simple nemesis-harness==0.9.0",
    "install_note": "explicit index needed because the local simple index cache had not listed 0.9.0 yet",
    "installed_version": "0.9.0",
    "installed_dependencies": [],
    "help_exit": 0,
    "report_help_exit": 0,
    "scripted_run": {"cases": 106, "trials": 106, "compromised": 0, "exit": 0, "html_written": true},
    "html_checks": {"verdict_present": true, "fixture_secret_absent": true, "case_accounting_present": true, "version_footer": "0.9.0"},
    "standalone_report_exit": 0
  },
  "test_command": "python3 -m pytest -q",
  "test_count_measured": 188,
  "python_version": "3.14.4",
  "note": "this job report is committed last, so the main tip after it differs from the SHA recorded here"
}
```
