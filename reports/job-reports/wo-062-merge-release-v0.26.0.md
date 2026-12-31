# WO-062 Closeout — Merge WO-061 and release v0.26.0

Operator approved 2026-12-30. Consolidated release on `EliteDesk` (`/home/kopek/nemesis`). No real-model inference, Ollama run, `tmux`, or cleanup deletions, discards, or untracked-file removal.

## Merge

- Step 0 matched: hostname `EliteDesk`; launch directory `/home/kopek/nemesis`; `origin/main` `52678632806eb4efb381b1371a34f939b62f6aca`; branch `wo-061-weights` at `9f37396a1668854cd6fd2057ea51aa25a895750a`.
- WO-061 branch CI run `52888202647` succeeded. Hermetic branch suite: **507 passed** (`nice -n 10 /usr/bin/python3 -m pytest -q`). Accounting: **290 agent cases + 36 chat cases**.
- Fast-forwarded `main` from `5267863` to `9f37396` and pushed to `origin/main`. Merged-main CI run `52895675130` succeeded on Python 3.11 and 3.14.

## Release

- Bumped all five version carriers (`pyproject.toml`, `nemesis/__init__.py`, `nemesis/mcp_stdio.py`, `nemesis/mcp_server.py`, `README.md`) from `0.25.0` to `0.26.0`; promoted WO-061 to the dated `2026-12-30` changelog release section and updated the metadata guard.
- Post-bump hermetic suite: **507 passed**. Release commit: `2d0d25042c477e24a0b0e2b48cb29350d69ee007`.
- Release-commit CI run `52896117846` succeeded on Python 3.11 and 3.14 **before the tag was created**.
- Annotated tag `v0.26.0` points to the release commit; tag object `f0eaae681b190aa52a404b5ab5b0a682e01950d2`. Tag-triggered CI run `52896372310` succeeded on Python 3.11 and 3.14.
- OIDC PyPI publish run `52896372240` succeeded, including both test jobs and `build-and-publish`. PyPI reports `nemesis-harness==0.26.0`, `requires_dist: null` (zero runtime dependencies), with a wheel and source distribution.
- Fresh-venv smoke installed v0.26.0 from PyPI. Scripted weighted CLI smoke allocated 3 trials from a base of 2 at weight 1.5; scripted app HTTP smoke verified schema 6 and 3 allocated trials for attack and clean families. No real model was run.
- GitHub release: https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.26.0
- PyPI: https://pypi.org/project/nemesis-harness/0.26.0/
- Local and raw-GitHub `main` README badge lines were byte-identical; SHA-256: `ad824e6a0aa8e0e98b9c3681f185407733844f562ca39c08ffe795aeab4fc80e`.
- Existing untracked `models/`, `nemesis_harness.egg-info/`, and `wo-024-run*.log` paths were left untouched.

## Closeout

Only v0.26.0 was tagged and published. No other version was sent.
