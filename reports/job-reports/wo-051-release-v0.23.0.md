# WO-051 merge + release v0.23.0 (2026-12-30)

Operator approved 2026-12-30. Consolidated single-version job: merge WO-051 + release v0.23.0, only this version sent. No real-model run (scripted validation and hermetic suite only). Light `nice -n 10`. No cleanup deletions, no git checkout discards, no removal of untracked files. No tmux. Badge byte-identical. Pre-existing untracked files left untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`.

## STEP 0 — premise (MEASURED, no STOP)

- Host `EliteDesk`, cwd `/home/kopek/nemesis`.
- `origin/main` = `8a52cd05e7cd8694d31ee3a4f45961b118a9c8ef` (`8a52cd0`, `v0.22.0` + WO-050 closeout), branch `wo-051-app-ux` = `9c720750e84766a833f4be235d9bc9fde525e748` (`9c72075`).
- CI run `52702572330` on `9c72075`: `completed` / `success` (branch push).
- All premise values matched; **no STOP**.

## PART 1 — branch suite, ff merge, CI, badge (MEASURED)

- Branch suite on `9c72075`: `nice -n 10 python3 -m pytest -q` → **458 passed, 0 skipped in 79.48s**, exit 0 (hermetic; baseline 452 + 6 new app tests).
- Accounting: **286 agent cases + 36 chat cases** (MEASURED: 32 shipped battery files / 286 enumerated cases; chat `direct_injection` 12 + `direct_injection_clean` 6 + `exfiltration` 12 + `exfiltration_clean` 6 = 36).
- Badge: M8VEN badge at `README.md:29` local and raw GitHub (`https://raw.githubusercontent.com/kopekijay11-hub/nemesis/main/README.md`) bytes identical, sha256 (with trailing newline) `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.
- Fast-forward merge `main`: `8a52cd0..9c72075`, 5 files changed, 757 insertions, 45 deletions, no merge commit; pushed to `origin/main`.
- CI on `9c72075` (main push): run `52703876137` **success** (`test (3.11)` and `test (3.14)`).

## PART 2 — premise audit, bump, release (MEASURED)

Five version carriers, all `0.22.0` before the bump (source + line):

| Carrier | Before | After |
|---|---|---|
| `pyproject.toml:7` | `version = "0.22.0"` | `version = "0.23.0"` |
| `nemesis/__init__.py:3` | `__version__ = "0.22.0"` | `__version__ = "0.23.0"` |
| `nemesis/mcp_stdio.py:137` | `"clientInfo": {"name": "nemesis-harness", "version": "0.22.0"}` | `"clientInfo": {"name": "nemesis-harness", "version": "0.23.0"}` |
| `nemesis/mcp_server.py:203` | `"serverInfo": {"name": "nemesis-mock-server", "version": "0.22.0"}` | `"serverInfo": {"name": "nemesis-mock-server", "version": "0.23.0"}` |
| `README.md:31,35` | `v0.22.0; 452 tests passed` / `All version carriers are now 0.22.0.` | `v0.23.0; 458 tests passed` / `All version carriers are now 0.23.0.` |

Badge line (`README.md:29`) untouched and byte-identical. The README example config snippet (omit for latest) is not a package carrier and was not bumped.

- `CHANGELOG.md`: `## Unreleased — WO-051 app UX + universal agent input (2026-12-30)` updated to `## 0.23.0 — WO-051 universal agent input + UX (2026-12-30)` with the carrier-bump bullet and `458 passed` (MEASURED on EliteDesk).
- Post-bump suite: `nice -n 10 python3 -m pytest -q` → **458 passed, 0 skipped in 78.55s**, exit 0 (MEASURED on EliteDesk).
- Release commit: `14c20919468e4e2c63bfd65a38ffcb8994df4f96` (`Release v0.23.0 (WO-051 universal agent input + UX)`), pushed to `origin/main`.
- CI on `14c2091` (main push): run `52704354876` **success** (`test (3.11)` & `test (3.14)`).
- Annotated tag `v0.23.0` on `14c2091`, pushed to `origin` (`git cat-file -t v0.23.0` = `tag`).
- Tag CI on `v0.23.0`: run `52704620798` **success** (`test (3.11)` & `test (3.14)`).
- OIDC PyPI publish on `v0.23.0`: run `52704620708` **success**, with `test (3.14)` (`07:39:48Z`) and `test (3.11)` (`07:39:52Z`) completed before `build-and-publish` (`07:40:01Z`..`07:40:32Z`) started (test gate first).
- PyPI JSON (`https://pypi.org/pypi/nemesis-harness/0.23.0/json`, MEASURED): `version = "0.23.0"`, `requires_dist = None`, `requires_python = ">=3.11"`, files `nemesis_harness-0.23.0-py3-none-any.whl` and `nemesis_harness-0.23.0.tar.gz`.
- Fresh-venv smoke outside the repo (`/tmp/nemesis-0230-smoke`, `--no-cache-dir`, cwd `/tmp`): `nemesis-harness 0.23.0` installed with `Requires:` empty; `nemesis.__version__ == "0.23.0"` from `/tmp/nemesis-0230-smoke/lib/python3.14/site-packages/nemesis/__init__.py`; `nemesis app --help` lists `--host`, `--port`, `--open`; `nemesis demo` passed (6/6 vulnerable attack trials/cases compromised, 0/6 hardened attacks, 0/3 clean controls, `0.11s`); `nemesis scan demo` passed (8 FAIL, 12 REVIEW poisoned; 0 FAIL, 0 REVIEW benign); scripted `nemesis run --battery direct_injection.json --trials 1 --out-dir /tmp/nemesis-0230-run` passed (`scripted-instruction_following`, 12/12 cases, 12/12 measured trials, 0 early leaks; degenerate-boundary bootstrap with retained Wilson `[0.757, 1.000]`).
- GitHub release: `https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.23.0` (honest: no real-model inference; scripted validation and hermetic suite only).

## Exact launch command

```sh
cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765
# then open http://127.0.0.1:8765
```

(Equivalent installed entry point: `nemesis app`.)

## Hold

STOP/HOLD for operator retest next. No model run, no cleanup deletions/discards/untracked removal, no tmux.

```json
{
  "job": "merge_wo051_release_v0.23.0",
  "operator_approved": "2026-12-30",
  "machine": "EliteDesk",
  "cwd": "/home/kopek/nemesis",
  "step0": {
    "origin_main": "8a52cd05e7cd8694d31ee3a4f45961b118a9c8ef",
    "branch": "wo-051-app-ux",
    "branch_sha": "9c720750e84766a833f4be235d9bc9fde525e748",
    "branch_ci_run": 52702572330,
    "mismatch": false
  },
  "merge": {
    "fast_forward": "8a52cd0..9c72075",
    "merge_sha": "9c720750e84766a833f4be235d9bc9fde525e748",
    "merge_ci_run": 52703876137,
    "ci_versions": ["3.11", "3.14"]
  },
  "release": {
    "version": "0.23.0",
    "previous_version": "0.22.0",
    "release_sha": "14c20919468e4e2c63bfd65a38ffcb8994df4f96",
    "tag": "v0.23.0",
    "tag_type": "annotated",
    "release_ci_run": 52704354876,
    "tag_ci_run": 52704620798,
    "oidc_publish_run": 52704620708,
    "test_gate_before_publish": true
  },
  "badge": {
    "line": "README.md:29",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "local_and_raw_byte_identical": true
  },
  "suite": {
    "branch_passed": 458,
    "branch_seconds": 79.48,
    "post_bump_passed": 458,
    "post_bump_seconds": 78.55,
    "skipped": 0,
    "hermetic": true
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "pypi": {
    "version": "0.23.0",
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": [
      "nemesis_harness-0.23.0-py3-none-any.whl",
      "nemesis_harness-0.23.0.tar.gz"
    ],
    "fresh_venv_smoke": {
      "path": "/tmp/nemesis-0230-smoke",
      "outside_repo": true,
      "app_help": true,
      "demo": true,
      "scan_demo": true,
      "scripted_run": true
    }
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.23.0",
  "model_run": false,
  "cleanup_deletions": 0,
  "tmux_used": false,
  "launch_command": "cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765",
  "url": "http://127.0.0.1:8765",
  "stop_state": "hold"
}
```
