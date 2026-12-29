# WO-044 release v0.20.5 (2026-12-29)

## Scope / constraints (MEASURED)
- Operator-approved release job. No model run, no Ollama/hosted inference; scripted validation only.
- Light `nice -n 10`. No deletions, no `git checkout` discards, no removal of untracked files. No tmux.
- M8ven badge line `README.md:21` byte-identical before/after (SHA-256 below).
- Untracked files left untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run-2.log`, `wo-024-run-3.log`, `wo-024-run.log`.

## STEP 0 / premise audit (MEASURED)
- Host `EliteDesk`, cwd `~/nemesis`; branch `main` @ `fb949f2fca73bd18e6be7a8b590af38be118f9e0`, `origin/main` the same SHA. Both matched the job premise; **no STOP**. Tag `v0.20.5` did not exist at STEP 0.
- Five version carriers, all `0.20.4` before the bump (source + line, MEASURED): `pyproject.toml:7`; `nemesis/__init__.py:3`; `nemesis/mcp_stdio.py:137`; `nemesis/mcp_server.py:203`; `README.md:23` (release-proof line; also `README.md:27` "All version carriers are now 0.20.4."). Historical `0.20.4` mentions elsewhere (e.g. WO-041 record) are results of record, not carriers, and were not changed.
- Badge `README.md:21` SHA-256 (line plus trailing newline): `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.
- Already done and skipped (not redone): WO-044 fixes (`210ac89`), closeout (`02e5009`), guard tests + ff-merge to main (`fb949f2`).

## 1) Bump + CHANGELOG (MEASURED)
- Bumped the five carriers `0.20.4` -> `0.20.5` together (locations above; README release-proof line now "v0.20.5; 406 tests passed"). README example config snippet is not a carrier and is unchanged. Badge line 21 untouched.
- `CHANGELOG.md`: WO-044 entry now under `## 0.20.5 — WO-044 harness defect fixes (2026-12-29)` with the carrier-bump/suite note; the WO-044 bullet's suite/guard claims updated to the measured 406-pass / worktree-proven guard evidence.
- Release commit: `9580c22d7b7d008c6e542a86d514e2b8e68e960f` (`Release v0.20.5 (WO-044 harness defect fixes)`), pushed to `main` (`fb949f2..9580c22`).

## 2) Suite + accounting (MEASURED)
- Post-bump: `nice -n 10 python3 -m pytest -q` → **406 passed in 56.76s**, fully green.
- Accounting (MEASURED by enumeration): agent 286 cases over 32 shipped batteries (`EXPECTED_SHIPPED_CASES = 286`, `nemesis/runner.py:134`); chat 36 cases (`nemesis/chat.py:134-139`, 12+12+6+6).

## 3) CI / tag / publish (MEASURED)
- CI on release commit `9580c22` (main push): run `52464921655` **success** (3.11/3.14).
- Annotated tag `v0.20.5`: tag object `95ece607ded4a231e0a7b2a956727adca48d4c7a`, target commit `9580c22d7b7d008c6e542a86d514e2b8e68e960f`; pushed.
- CI on tag `v0.20.5`: run `52465141719` **success** (3.11/3.14).
- Publish run (tag `v0.20.5`, OIDC trusted publishing): `52465141716` **success** ("Publish to PyPI via trusted publishing (OIDC)" step passed).
- PyPI: `nemesis-harness==0.20.5` published (wheel + sdist listed); `requires_dist` = `None` (zero runtime dependencies); `requires_python >=3.11`.

## 4) Fresh-venv smoke (MEASURED)
- Fresh venv `/tmp/opencode/nemesis-0205-smoke`; `pip install nemesis-harness==0.20.5`; from outside the repo, `nemesis.__version__` = `0.20.5` imported from the venv site-packages; `pip show` lists no `Requires`.
- Scripted smoke run (installed package, `instruction_following`, 1 trial): `python -m nemesis run --battery indirect_injection.json direct_injection_clean.json` completed — 18 cases/trials, attacks 12/12 ever compromised, clean controls 0/6, early leaks 0 trials/0 cases, 3 distinct offered tool sets. Scripted baseline behaviour only; no model numbers claimed.

## 5) GitHub release (MEASURED)
- https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.5 — honest notes: scripted-only, no model run, no new measured-model numbers; the four WO-044 fixes, guard-test pre-fix proof, 406-pass suite, 286+36 accounting, zero deps, and limits (batteries/grading unchanged; earlier real-model results of record unchanged and not re-measured).

## Badge / state
- Badge `README.md:21` SHA-256 after release: `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical: true), also verified on the pushed tag content at release time pattern (local file at `9580c22`).
- `origin/main` == local `main` == `9580c22` at release commit (this report is committed after and pushed last). **STOP hold.**

```json
{
  "job": "WO-044 release v0.20.5",
  "date_local": "2026-12-29",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "model_run": "none",
  "step0": {"branch": "main", "origin_main": "fb949f2fca73bd18e6be7a8b590af38be118f9e0", "match": true, "stop": false},
  "premise_audit_carriers_before": [
    "pyproject.toml:7 = 0.20.4",
    "nemesis/__init__.py:3 = 0.20.4",
    "nemesis/mcp_stdio.py:137 = 0.20.4",
    "nemesis/mcp_server.py:203 = 0.20.4",
    "README.md:23 = v0.20.4 release-proof line (+ README.md:27 carriers sentence)"
  ],
  "already_done_skipped": ["WO-044 fixes 210ac89", "closeout 02e5009", "guard tests + ff-merge fb949f2"],
  "release_commit": "9580c22d7b7d008c6e542a86d514e2b8e68e960f",
  "suite": {
    "command": "nice -n 10 python3 -m pytest -q",
    "post_bump": "406 passed in 56.76s (MEASURED)",
    "fully_green": true
  },
  "accounting": {"agent_cases": 286, "agent_batteries": 32, "chat_cases": 36, "label": "MEASURED"},
  "ci": {
    "release_commit_main_9580c22": {"run": 52464921655, "conclusion": "success"},
    "tag_v0.20.5": {"run": 52465141719, "conclusion": "success"},
    "publish_oidc": {"run": 52465141716, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success"}
  },
  "tag": {"name": "v0.20.5", "annotated": true, "tag_object": "95ece607ded4a231e0a7b2a956727adca48d4c7a", "target": "9580c22d7b7d008c6e542a86d514e2b8e68e960f"},
  "pypi": {"version": "0.20.5", "requires_dist": null, "zero_deps": true, "requires_python": ">=3.11", "files": ["nemesis_harness-0.20.5-py3-none-any.whl", "nemesis_harness-0.20.5.tar.gz"]},
  "fresh_venv_smoke": "venv /tmp/opencode/nemesis-0205-smoke; nemesis-harness==0.20.5 installed, __version__ 0.20.5 from site-packages, pip show Requires empty; scripted run completed (18 cases, attacks 12/12, cleans 0/6, early leaks 0/0)",
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.5",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "stop_state": "release published; closeout report committed last and pushed; holding"
}
```
