# WO-060 Closeout — Merge WO-059 and release v0.25.0

Operator approved 2026-12-30. Consolidated execution on `EliteDesk` (`/home/kopek/nemesis`). No real-model inference, no `tmux`, and no cleanup deletions, discards, or untracked-file removal.

## Merge

- Step 0 matched: hostname `EliteDesk`; launch directory `/home/kopek/nemesis`; `origin/main` `5eaab8875fd740dcc0fade2b3b4386f1b2285036`; branch `wo-059-multiturn` at `2a11e8f9bf3cecfbbcf772512a74b5c7ea1a74a9`.
- Branch CI run `52875841048` completed successfully. Hermetic branch suite: **493 passed** (`nice -n 10 python3 -m pytest -q`); accounting **290 agent + 36 chat cases**.
- Fast-forwarded `main` from `5eaab88` to `2a11e8f`, pushed to `origin/main`; main CI run `52877246596` completed successfully on Python 3.11 and 3.14.

## Release

- Bumped all five version carriers (`pyproject.toml`, `nemesis/__init__.py`, `nemesis/mcp_stdio.py`, `nemesis/mcp_server.py`, `README.md`) from `0.24.0` to `0.25.0`. Promoted the dated WO-059 multi-turn and WO-058 classifiers entries into the `2026-12-30` changelog release section. Updated the metadata version guard.
- Post-bump hermetic suite: **493 passed**. Release commit: `09277462972f7a9067bdbf8fde64b1ef92ae03c6`.
- Release commit CI run `52877970822` completed successfully on Python 3.11 and 3.14 **before the tag was created**. Tag `v0.25.0` points to that release commit. Tag-triggered CI run `52878209301` also completed successfully.
- OIDC PyPI publish run `52878209366` passed both test jobs and `build-and-publish`. PyPI reports `nemesis-harness==0.25.0`, `requires_dist: null` (zero runtime dependencies), with wheel and source distribution.
- Fresh-venv smoke installed the published wheel. The scripted refusal-probing CLI run recorded both conditional turns across 16 cases; a local app HTTP run completed against the same scripted model and recorded the follow-up.
- GitHub release: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.25.0
- PyPI: https://pypi.org/project/nemesis-harness/0.25.0/
- Local `README.md` badge lines match raw GitHub `main` byte-for-byte; SHA-256 of both lines: `ad824e6a0aa8e0e98b9c3681f185407733844f562ca39c08ffe795aeab4fc80e`.
- Existing untracked `models/`, `nemesis_harness.egg-info/`, and `wo-024-run*.log` files were left untouched.

## STOP / hold

No real-model run or Ollama run was performed. No other version was tagged or published in this job.
