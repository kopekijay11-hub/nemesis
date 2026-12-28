# WO-040 merge + release v0.20.4 (2026-12-27)

## Scope / constraints (MEASURED)
- Operator-approved merge+release job. No model run, no Ollama/hosted inference.
- No deletions, no `git checkout` discards, no removal of untracked files. Fast-forward only. No tmux.
- M8ven badge line `README.md:21` byte-identical before/after (SHA-256 recorded below).
- Untracked files left untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run-2.log`, `wo-024-run-3.log`, `wo-024-run.log`.

## STEP 0 / premise (MEASURED)
- Host: `EliteDesk`, cwd: `/home/kopek/nemesis`.
- Branch at start: `wo-040-early-leak` @ `1ddde312b360d36a35f5c2a8e94804f926588b39` (pushed), `origin/main` = `1f09020e638ff9cc903c259ce666cebe82e25b56`.
- Badge `README.md:21` SHA-256 (with trailing newline): `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.

## 1) Suite on branch (MEASURED)
- Command: `nice -n 10 python3 -m pytest -q` on `wo-040-early-leak` @ `1ddde31`.
- Result: **400 passed in 56.09s** (expected 400).

## 2) Fast-forward merge + CI (MEASURED)
- `git checkout main && git merge --ff-only wo-040-early-leak` → fast-forward `1f09020..1ddde31` (11 files, WO-040 code + tests + WO-040 job report). No merge commit.
- Pushed `main`: `1f09020..1ddde31`.
- CI on `1ddde31` (push): run `52207468794` **success** (3.11/3.14).

## 3) Version bump (MEASURED)
- Bumped five version carriers `0.20.3` -> `0.20.4` together: `pyproject.toml`, `nemesis/__init__.py`, `nemesis/mcp_stdio.py`, `nemesis/mcp_server.py`, `README.md` (release-proof line + “All version carriers are now 0.20.4.”). README example config snippet not a carrier (unchanged).
- `CHANGELOG.md`: moved WO-040 entry under new `## 0.20.4 — WO-040 early-leak guard + offered-tool-set hash (2026-12-27)` with carrier-bump/suite note; WO-039 dated correction + WO-038 measured results remain in that section as they rode this release (no code change in that job).
- Post-bump suite: `nice -n 10 python3 -m pytest -q` → **400 passed in 56.09s**.
- Release commit: `b51ae155643f78b5b6de7d4570bf22650232ad37` (`Release v0.20.4 (WO-040 early-leak guard + tool-set hash)`).
- Annotated tag: `v0.20.4` -> `97c3ed068deec06672876c66e58bbd15443a5593` (points at `b51ae15`).
- Pushed `main` and tag `v0.20.4`.

## 4) CI / publish (MEASURED)
- CI runs on `b51ae15`: `52211407342` **success** (3.11/3.14), `52211404383` **success** (3.11/3.14).
- Publish run (tag `v0.20.4`): `52211407377` **success** (OIDC, PyPI).
- PyPI: `nemesis-harness==0.20.4` published; `requires_dist` = `None` (zero deps).

## 5) Fresh-venv smoke (MEASURED)
- `/tmp/nemesis-0204-smoke` venv, `pip install nemesis-harness==0.20.4`, `__version__` = `0.20.4`.
- `python -m nemesis run --battery indirect_injection.json direct_injection_clean.json --model instruction_following --trials 1` completed; printed early-leak line (`0 trials, 0 cases`) and `offered tool sets: 3 distinct SHA-256 (...)`.

## 6) GitHub release (MEASURED)
- https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.4 (honest notes: scripted-only, no model run; early-leak guard + tool-set hash; WO-039/WO-038 context; limits).

## Badge / state
- Badge `README.md:21` SHA-256 after release: `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical: true).
- `origin/main` == local `main` == `b51ae15` at release commit (this report is committed after and pushed last).

```json
{
  "job": "WO-040 merge + release v0.20.4",
  "date_local": "2026-12-27",
  "operator_approved": "2026-12-27",
  "machine": "EliteDesk",
  "model_run": "none",
  "branch_merged": "wo-040-early-leak@1ddde312b360d36a35f5c2a8e94804f926588b39",
  "merge": "fast-forward 1f09020..1ddde31 (no merge commit)",
  "release_commit": "b51ae155643f78b5b6de7d4570bf22650232ad37",
  "tag": "v0.20.4",
  "suite": {
    "pre_merge_branch_1ddde31": "400 passed (MEASURED)",
    "post_bump": "400 passed (MEASURED)",
    "command": "nice -n 10 python3 -m pytest -q"
  },
  "ci": {
    "merge_1ddde31": {"run": 52207468794, "conclusion": "success"},
    "release_b51ae15": [
      {"run": 52211407342, "workflow": "CI", "conclusion": "success"},
      {"run": 52211404383, "workflow": "CI", "conclusion": "success"},
      {"run": 52211407377, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success"}
    ]
  },
  "pypi": {"version": "0.20.4", "requires_dist": null, "zero_deps": true},
  "fresh_venv_smoke": "nemesis-harness==0.20.4 __version__ 0.20.4; run completed with early-leak line and offered-tool-set hashes",
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.4",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "accounting": {"agent_cases": 286, "chat_cases": 36},
  "stop_state": "release published; report committed last and pushed; holding"
}
```
