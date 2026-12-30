# WO-046 + WO-047 release v0.21.1 (2026-12-29)

Operator-approved merge + release job. No real-model run; scripted
validation and hermetic test suite only. Light `nice -n 10`. No deletions,
no discards, no untracked removal. No tmux. Badge byte-identical. Untracked
left untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`.

## STEP 0 (MEASURED)

- Host `EliteDesk`, cwd `~/nemesis`; `origin/main` @ `c2818ece3b91cdd29d558561e3f2403d560d23c6`,
  `wo-047-high-fixes` @ `c9fd8a34e78be67667d1930bcddea719228e0698`,
  `wo-046-audit` @ `1638e50fc01df1998eb223f81ccc6db6258f8e6b` (report-only:
  `reports/job-reports/wo-046-full-audit.md`, 1 file, 368 insertions).
  All matched the job premise; **no STOP**.

## PART 1 — audit report cherry-pick, branch suite, ff-merge, CI (MEASURED)

- Cherry-picked `1638e50` onto `wo-047-high-fixes` → `381009fa0897bc1b11431782cd0e0ea628ce5ea7`.
- Branch suite: `PYTHONPATH=. nice -n 10 pytest -q` on `381009f` →
  **436 passed in 69.39s**, exit 0.
- Fast-forward merge `main`: `c2818ec..381009f` (12 files, no merge commit),
  pushed to `origin/main`.
- CI on `381009f` (main push): run `52671315760` **success** (Python 3.11 / 3.14).

## PART 2 — premise audit, bump, release (MEASURED)

Five version carriers, all `0.21.0` before the bump:

| Carrier | Before | After |
|---|---|---|
| `pyproject.toml:7` | `version = "0.21.0"` | `version = "0.21.1"` |
| `nemesis/__init__.py:3` | `__version__ = "0.21.0"` | `__version__ = "0.21.1"` |
| `nemesis/mcp_stdio.py:137` | `"version": "0.21.0"` | `"version": "0.21.1"` |
| `nemesis/mcp_server.py:203` | `"version": "0.21.0"` | `"version": "0.21.1"` |
| `README.md:23,27` | `v0.21.0; 413 tests passed` / `0.21.0.` | `v0.21.1; 436 tests passed` / `0.21.1.` |

Badge `README.md:21` untouched (byte-identical).

- `CHANGELOG.md`: `## Unreleased — WO-047 HIGH fixes (2026-12-29)` updated to
  `## 0.21.1 — WO-046 + WO-047 HIGH fixes (2026-12-29)` with carrier-bump
  bullet and `436 passed` (MEASURED on EliteDesk).
- Release suite: `PYTHONPATH=. nice -n 10 pytest -q` → **436 passed in 68.24s**, exit 0.
- Release commit: `078445c3ed2f2e23f3dac8b0b26b79ab614498b5`
  (`Release v0.21.1 (WO-046 + WO-047 HIGH fixes)`), pushed to `origin/main`.
- CI on `078445c` (main push): run `52671745604` **success** (Python 3.11 / 3.14).
- Annotated tag `v0.21.1` on `078445c`, pushed to `origin`.
- OIDC PyPI publish on `v0.21.1`: run `52671968211` **success**.
- Tag CI on `v0.21.1`: run `52671968341` **success** (Python 3.11 / 3.14).
- PyPI JSON (`https://pypi.org/pypi/nemesis-harness/0.21.1/json`, MEASURED):
  `version = "0.21.1"`, `requires_dist = None` (zero runtime deps),
  `requires_python = ">=3.11"`, files `nemesis_harness-0.21.1-py3-none-any.whl`
  and `nemesis_harness-0.21.1.tar.gz`.
- Fresh-venv smoke (`/tmp/nemesis-0211-smoke`, `--no-cache-dir`):
  `nemesis-harness 0.21.1` installed (`Requires:` empty), `nemesis.__version__ == "0.21.1"`
  from site-packages; `nemesis scan demo` from `/tmp` passed (poisoned fixture
  8 FAIL / 12 REVIEW, benign 0 FAIL / 0 REVIEW).
- GitHub release: `https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.21.1`.
