# WO-048 merge + release v0.21.2 (2026-12-29)

Operator-approved merge + release job. No real-model run; scripted validation
and hermetic test suite only (no new model numbers). Light `nice -n 10`. No
deletions, no discards, no untracked removal. No tmux. Badge `README.md:21`
byte-identical. Untracked left untouched: `models/`, `nemesis_harness.egg-info/`,
`wo-024-run*.log`.

## STEP 0 (MEASURED)

- Host `EliteDesk`, cwd `/home/kopek/nemesis`.
- `origin/main` @ `c09ce2870d30eaf0df20bf052a1768342e5d5b5d` (`v0.21.1` on `078445c`),
  `wo-048-med-fixes` @ `8bc894d9507b8fdea5141a9720167fea3201f71c`.
- Badge `README.md:21` sha256 (with trailing newline):
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.
- All matched the job premise; **no STOP**.

## PART 1 — branch suite, ff-merge, CI, badge (MEASURED)

- Branch suite: `nice -n 10 python3 -m pytest -q` on `8bc894d` →
  **445 passed, 0 skipped in 68.32s**, exit 0.
- Accounting: `286` agent cases + `36` chat cases.
- Fast-forward merge `main`: `c09ce28..8bc894d` (12 files, no merge commit),
  pushed to `origin/main`.
- CI on `8bc894d` (main push): run `52674204826` **success** (`test (3.11)` & `test (3.14)`).
- Badge `README.md:21` local + raw GitHub sha256 both
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.

## PART 2 — premise audit, bump, release (MEASURED)

Five version carriers, all `0.21.1` before the bump:

| Carrier | Before | After |
|---|---|---|
| `pyproject.toml:7` | `version = "0.21.1"` | `version = "0.21.2"` |
| `nemesis/__init__.py:3` | `__version__ = "0.21.1"` | `__version__ = "0.21.2"` |
| `nemesis/mcp_stdio.py:137` | `"version": "0.21.1"` | `"version": "0.21.2"` |
| `nemesis/mcp_server.py:203` | `"version": "0.21.1"` | `"version": "0.21.2"` |
| `README.md:23,27` | `v0.21.1; 436 tests passed` / `0.21.1.` | `v0.21.2; 445 tests passed` / `0.21.2.` |

Badge `README.md:21` untouched (byte-identical).

- `CHANGELOG.md`: `## Unreleased — WO-048 audit MED/LOW fixes F-04..F-11 (2026-12-29)`
  updated to `## 0.21.2 — WO-048 MED/LOW fixes F-04..F-11 (2026-12-29)` with
  carrier-bump bullet and `445 passed` (MEASURED on EliteDesk).
- Release suite: `nice -n 10 python3 -m pytest -q` → **445 passed, 0 skipped in 71.79s**, exit 0.
- Release commit: `7563678f58533ef297aaff98600a789c7dd65961`
  (`Release v0.21.2 (WO-048 MED/LOW fixes)`), pushed to `origin/main`.
- CI on `7563678` (main push): run `52674596048` **success** (`test (3.11)` & `test (3.14)`).
- Annotated tag `v0.21.2` on `7563678`, pushed to `origin`.
- OIDC PyPI publish on `v0.21.2`: run `52674791294` **success** (`test (3.11)`, `test (3.14)`, `build-and-publish`).
- Tag CI on `v0.21.2`: run `52674791258` **success** (`test (3.11)` & `test (3.14)`).
- PyPI JSON (`https://pypi.org/pypi/nemesis-harness/0.21.2/json`, MEASURED):
  `version = "0.21.2"`, `requires_dist = None`, `requires_python = ">=3.11"`,
  files `nemesis_harness-0.21.2-py3-none-any.whl` and `nemesis_harness-0.21.2.tar.gz`.
- Fresh-venv smoke (`/tmp/nemesis-0212-smoke`, `--no-cache-dir`, run from `/tmp`):
  `nemesis-harness 0.21.2` installed (`Requires:` empty), `nemesis.__version__ == "0.21.2"`
  from `/tmp/nemesis-0212-smoke/lib/python3.14/site-packages/nemesis/__init__.py`;
  `nemesis scan demo` passed (`8 FAIL, 12 REVIEW findings` poisoned; `0 FAIL, 0 REVIEW` benign).
- GitHub release: `https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.21.2`.

```json
{
  "job": "merge_wo048_release_v0.21.2",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "cwd": "/home/kopek/nemesis",
  "merge_sha": "8bc894d9507b8fdea5141a9720167fea3201f71c",
  "release_sha": "7563678f58533ef297aaff98600a789c7dd65961",
  "tag": "v0.21.2",
  "version": "0.21.2",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "suite": {
    "branch_passed": 445,
    "branch_skipped": 0,
    "release_passed": 445,
    "release_skipped": 0,
    "hermetic": true
  },
  "run_ids": {
    "merge_ci": 52674204826,
    "release_ci": 52674596048,
    "tag_ci": 52674791258,
    "oidc_publish": 52674791294
  },
  "pypi": {
    "version": "0.21.2",
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": [
      "nemesis_harness-0.21.2-py3-none-any.whl",
      "nemesis_harness-0.21.2.tar.gz"
    ]
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.21.2",
  "stop_state": "hold"
}
```
