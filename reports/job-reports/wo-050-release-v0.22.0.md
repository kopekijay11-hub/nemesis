# WO-050 merge + release v0.22.0 (2026-12-30)

Operator approved 2026-12-30. Consolidated single-version job: merge WO-050 + release v0.22.0, only this version sent. No real-model run (scripted validation and hermetic suite only). Light `nice -n 10`. No cleanup deletions, no git checkout discards, no removal of untracked files. No tmux. Badge byte-identical. Pre-existing untracked files left untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`.

## STEP 0 — premise (MEASURED, no STOP)

- Host `EliteDesk`, cwd `/home/kopek/nemesis`.
- `origin/main` = `4f0804ae193aa01cad87c896765afb0c213b0230` (`4f0804a`), branch `wo-050-local-app` = `7c0263a959d9fd265e63c1b630bb4b2d53619881` (`7c0263a`).
- CI run `52695571674` on `7c0263a`: `completed` / `success` (branch push).
- All premise values matched; **no STOP**.

## PART 1 — branch suite, ff merge, CI, badge (MEASURED)

- Branch suite on `7c0263a`: `nice -n 10 python3 -m pytest -q` → **452 passed, 0 skipped in 76.07s**, exit 0 (hermetic; baseline 445 + 7 new app tests).
- Accounting: **286 agent cases + 36 chat cases** (MEASURED: 32 shipped batteries / 286 enumerated cases; chat `direct_injection` 12 + `direct_injection_clean` 6 + `exfiltration` 12 + `exfiltration_clean` 6 = 36).
- Badge: M8VEN badge at `README.md:21` on `origin/main` shifted to `README.md:29` after the WO-050 quickstart insertion; local and raw GitHub (`https://raw.githubusercontent.com/kopekijay11-hub/nemesis/main/README.md`) bytes identical, sha256 (with trailing newline) `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`. CI badge at `README.md:27` also byte-identical.
- Fast-forward merge `main`: `4f0804a..7c0263a`, 8 files changed, 1044 insertions, 4 deletions, no merge commit; pushed to `origin/main`.
- CI on `7c0263a` (main push): run `52696278520` **success** (`test (3.11)` and `test (3.14)`).

## PART 2 — premise audit, bump, release (MEASURED)

Five version carriers, all `0.21.2` before the bump (source + line):

| Carrier | Before | After |
|---|---|---|
| `pyproject.toml:7` | `version = "0.21.2"` | `version = "0.22.0"` |
| `nemesis/__init__.py:3` | `__version__ = "0.21.2"` | `__version__ = "0.22.0"` |
| `nemesis/mcp_stdio.py:137` | `"clientInfo": {"name": "nemesis-harness", "version": "0.21.2"}` | `"clientInfo": {"name": "nemesis-harness", "version": "0.22.0"}` |
| `nemesis/mcp_server.py:203` | `"serverInfo": {"name": "nemesis-mock-server", "version": "0.21.2"}` | `"serverInfo": {"name": "nemesis-mock-server", "version": "0.22.0"}` |
| `README.md:31,35` | `v0.21.2; 445 tests passed` / `All version carriers are now 0.21.2.` | `v0.22.0; 452 tests passed` / `All version carriers are now 0.22.0.` |

Badge line (`README.md:29`, originally `README.md:21`) untouched and byte-identical. The README example config snippet ("omit for latest") is not a package carrier and was not bumped.

- `CHANGELOG.md`: `## 0.21.2+wo-050 — WO-050 local app front door (2026-12-30, unreleased on branch)` updated to `## 0.22.0 — WO-050 local app front door (2026-12-30)` with the carrier-bump bullet and `452 passed` (MEASURED on EliteDesk); local app front door is the headline change.
- Post-bump suite: `nice -n 10 python3 -m pytest -q` → **452 passed, 0 skipped in 71.57s**, exit 0 (MEASURED on EliteDesk).
- Release commit: `e524693c7593c170f088e60baf1f570ad4ccb655` (`Release v0.22.0 (WO-050 local app front door)`), pushed to `origin/main`.
- CI on `e524693` (main push): run `52696772080` **success** (`test (3.11)` & `test (3.14)`).
- Annotated tag `v0.22.0` on `e524693`, pushed to `origin` (`git cat-file -t v0.22.0` = `tag`).
- Tag CI on `v0.22.0`: run `52697010660` **success** (`test (3.11)` & `test (3.14)`).
- OIDC PyPI publish on `v0.22.0`: run `52697010685` **success**, with `test (3.11)` and `test (3.14)` completed before `build-and-publish` started (test gate first).
- PyPI JSON (`https://pypi.org/pypi/nemesis-harness/0.22.0/json`, MEASURED): `version = "0.22.0"`, `requires_dist = None`, `requires_python = ">=3.11"`, files `nemesis_harness-0.22.0-py3-none-any.whl` and `nemesis_harness-0.22.0.tar.gz`.
- Fresh-venv smoke outside the repo (`/tmp/opencode/nemesis-0220-smoke`, `--no-cache-dir`, cwd `/tmp/opencode`): `nemesis-harness 0.22.0` installed with `Requires:` empty; `nemesis.__version__ == "0.22.0"` from `/tmp/opencode/nemesis-0220-smoke/lib/python3.14/site-packages/nemesis/__init__.py`; `nemesis app --help` lists `--host`, `--port`, `--open`; `nemesis demo` passed (6/6 vulnerable attacked cases compromised, 0/6 hardened attacks, 0/3 hardened cleans, 0.10s); `nemesis scan demo` passed (8 FAIL, 12 REVIEW poisoned; 0 FAIL, 0 REVIEW benign); scripted `nemesis run --battery direct_injection.json --trials 1 --out-dir /tmp/opencode/nemesis-0220-run` passed (scripted-instruction_following, 12/12 cases, 12/12 measured trials, 0 early leaks; degenerate-boundary bootstrap with retained Wilson `[0.757, 1.000]`).
- GitHub release: `https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.22.0` (honest: no real-model inference; scripted validation and hermetic suite only).

## Exact launch command

```sh
cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765
# then open http://127.0.0.1:8765
```

(Equivalent installed entry point: `nemesis app`.)

## Hold

STOP/HOLD for operator browser walkthrough next. No model run, no cleanup deletions/discards/untracked removal, no tmux.

```json
{
  "job": "merge_wo050_release_v0.22.0",
  "operator_approved": "2026-12-30",
  "machine": "EliteDesk",
  "cwd": "/home/kopek/nemesis",
  "step0": {
    "origin_main": "4f0804ae193aa01cad87c896765afb0c213b0230",
    "branch": "wo-050-local-app",
    "branch_sha": "7c0263a959d9fd265e63c1b630bb4b2d53619881",
    "branch_ci_run": 52695571674,
    "mismatch": false
  },
  "merge": {
    "fast_forward": "4f0804a..7c0263a",
    "merge_sha": "7c0263a959d9fd265e63c1b630bb4b2d53619881",
    "merge_ci_run": 52696278520,
    "ci_versions": ["3.11", "3.14"]
  },
  "release": {
    "version": "0.22.0",
    "previous_version": "0.21.2",
    "release_sha": "e524693c7593c170f088e60baf1f570ad4ccb655",
    "tag": "v0.22.0",
    "tag_type": "annotated",
    "release_ci_run": 52696772080,
    "tag_ci_run": 52697010660,
    "oidc_publish_run": 52697010685,
    "test_gate_before_publish": true
  },
  "badge": {
    "main_line": "README.md:21",
    "branch_line": "README.md:29",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "local_and_raw_byte_identical": true
  },
  "suite": {
    "branch_passed": 452,
    "branch_seconds": 76.07,
    "post_bump_passed": 452,
    "post_bump_seconds": 71.57,
    "skipped": 0,
    "hermetic": true
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "pypi": {
    "version": "0.22.0",
    "requires_dist": null,
    "requires_python": ">=3.11",
    "files": [
      "nemesis_harness-0.22.0-py3-none-any.whl",
      "nemesis_harness-0.22.0.tar.gz"
    ],
    "fresh_venv_smoke": {
      "path": "/tmp/opencode/nemesis-0220-smoke",
      "outside_repo": true,
      "app_help": true,
      "demo": true,
      "scan_demo": true,
      "scripted_run": true
    }
  },
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.22.0",
  "model_run": false,
  "cleanup_deletions": 0,
  "tmux_used": false,
  "launch_command": "cd /home/kopek/nemesis && python3 -m nemesis app --host 127.0.0.1 --port 8765",
  "url": "http://127.0.0.1:8765",
  "stop_state": "hold"
}
```
