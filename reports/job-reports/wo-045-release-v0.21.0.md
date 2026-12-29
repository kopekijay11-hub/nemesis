# WO-045 release v0.21.0 (2026-12-29)

Operator-approved merge + release job. No model run; scripted validation
only. Light `nice -n 10`. No deletions, no discards, no untracked removal.
No tmux. Badge byte-identical. Untracked left untouched: `models/`,
`nemesis_harness.egg-info/`, `wo-024-run*.log`.

## STEP 0 (MEASURED)

- Host `EliteDesk`, cwd `~/nemesis`; branch `wo-045-bootstrap` @
  `72076b8d69d238923488b04e3f21a48d5056a4ae`; `origin/main` @
  `f2bd5a6a0da24c01b3ab1db96974e1247f2ee83d`. All matched the job premise;
  **no STOP**. Tag `v0.21.0` did not exist at STEP 0.
- Already done and skipped (not redone): WO-045 build + guard tests on
  `wo-045-bootstrap` (`72076b8`, see `wo-045-cluster-bootstrap.md`).

## PART 1 — branch suite, ff-merge, CI (MEASURED)

- Branch suite: `nice -n 10 python3 -m pytest -q` on `72076b8` →
  **413 passed in 78.87s**, exit 0.
- Fast-forward merge `main`: `f2bd5a6..72076b8` (10 files, no merge commit),
  pushed to `origin/main`.
- CI on `72076b8` (main push): run `52468897487` **success** (3.11/3.14).

## PART 2 — premise audit, bump, release (MEASURED)

Five version carriers, all `0.20.5` before the bump (source + line):

| Carrier | Before |
|---|---|
| `pyproject.toml:7` | `version = "0.20.5"` |
| `nemesis/__init__.py:3` | `__version__ = "0.20.5"` |
| `nemesis/mcp_stdio.py:137` | clientInfo version `"0.20.5"` |
| `nemesis/mcp_server.py:203` | serverInfo version `"0.20.5"` |
| `README.md:23` | release-proof `v0.20.5; 406 tests passed` (+ `README.md:27` "All version carriers are now 0.20.5.") |

Historical `0.20.5` mentions elsewhere (CHANGELOG prior entries, job
reports) are records of their time, not carriers, and were not changed.
README example config snippet (omit for latest) is not a carrier.

- Bumped the five carriers `0.20.5 -> 0.21.0` together; README release-proof
  line now `v0.21.0; 413 tests passed`. Badge line 21 untouched.
- `CHANGELOG.md`: WO-045 entry moved from Unreleased to
  `## 0.21.0 — WO-045 cluster bootstrap intervals (2026-12-29)`, with the
  carrier-bump bullet; entry records bootstrap headline + Wilson retained
  labelled + degenerate guard + guard tests + 286+36 accounting.
- Post-bump suite: `413 passed in 69.49s`, exit 0 (MEASURED).
- Accounting (MEASURED): agent 286 cases / 32 shipped batteries
  (`EXPECTED_SHIPPED_CASES=286`); chat 36 (12+12+6+6).
- Release commit `7920df670895442e0fcc31b9618b3828a61ee512`
  (`Release v0.21.0 (WO-045 cluster bootstrap intervals)`), pushed to main.
  CI on `7920df6` (main): run `52469447841` **success**.
- Annotated tag `v0.21.0`: tag object `f0de061fe4f03119f413c2f6d5b22ed9eb909669`,
  target `7920df6…`; pushed. CI on tag: run `52469694142` **success**.
- Publish (OIDC trusted publishing, tag push): run `52469694161` **success**.
- PyPI (MEASURED via PyPI JSON API): `nemesis-harness 0.21.0` present,
  wheel `nemesis_harness-0.21.0-py3-none-any.whl` + sdist
  `nemesis_harness-0.21.0.tar.gz`; `requires_dist = None` (zero runtime
  dependencies, `dependencies = []`); `requires_python >=3.11`.

## Fresh-venv smoke (MEASURED)

- Venv `/tmp/opencode/nemesis-0210-smoke`; first `pip install` hit a PyPI
  simple-index lag (listed only up to 0.20.5 while the JSON API already
  showed 0.21.0); retry with `--no-cache-dir` installed
  `nemesis-harness==0.21.0` from site-packages. From outside the repo:
  `nemesis.__version__ == "0.21.0"`, file under the venv site-packages;
  `pip show` → `Requires:` empty.
- Scripted smoke (installed package, from `/tmp/opencode/smoke0210`,
  `instruction_following`, 1 trial, `indirect_injection.json
  direct_injection_clean.json`): 18 cases/trials; attacks `12/12 cases ever
  compromised … cluster-bootstrap 95% degenerate at boundary; Wilson
  retained 95% headline [0.757, 1.000]`; clean controls `0/6 … Wilson
  retained [0.000, 0.390]`; early leaks 0 trials/0 cases; 3 distinct offered
  tool sets. Scripted baseline only; no model numbers claimed. The smoke
  output also exercises the WO-045 degenerate-guard rendering in 0.21.0.

## GitHub release (MEASURED)

- https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.21.0 —
  honest notes: scripted-only, no model run, no new measured-model numbers;
  cluster-bootstrap headline with Wilson retained labelled and degenerate
  guard, 7 guard tests with pinned synthetic values, 413-pass suite,
  286+36 accounting, zero deps, limits (batteries/grading unchanged;
  earlier real-model results of record unchanged and not re-measured;
  historical README Wilson tables not recomputed).

## Badge / state

- Badge `README.md:21` SHA-256 (line + trailing newline), before/after:
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`
  — byte-identical.
- This closeout report is committed last and pushed; final `main` SHA is
  pasted in the job reply. **STOP hold.**

```json
{
  "job": "WO-045 merge + release v0.21.0",
  "date_local": "2026-12-29",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "model_run": "none",
  "step0": {"branch": "wo-045-bootstrap", "branch_sha": "72076b8d69d238923488b04e3f21a48d5056a4ae", "origin_main": "f2bd5a6a0da24c01b3ab1db96974e1247f2ee83d", "match": true, "stop": false},
  "already_done_skipped": ["WO-045 build + guard tests 72076b8"],
  "part1": {
    "branch_suite": "413 passed in 78.87s (MEASURED, nice -n 10 python3 -m pytest -q on 72076b8)",
    "ff_merge": "f2bd5a6 -> 72076b8",
    "ci_on_72076b8_main": {"run": 52468897487, "conclusion": "success"}
  },
  "premise_audit_carriers_before": [
    "pyproject.toml:7 = 0.20.5",
    "nemesis/__init__.py:3 = 0.20.5",
    "nemesis/mcp_stdio.py:137 = 0.20.5",
    "nemesis/mcp_server.py:203 = 0.20.5",
    "README.md:23 = v0.20.5 release-proof line (+ README.md:27 carriers sentence)"
  ],
  "release_commit": "7920df670895442e0fcc31b9618b3828a61ee512",
  "suite_post_bump": {"command": "nice -n 10 python3 -m pytest -q", "result": "413 passed in 69.49s", "fully_green": true, "label": "MEASURED"},
  "accounting": {"agent_cases": 286, "agent_batteries": 32, "chat_cases": 36, "label": "MEASURED"},
  "ci": {
    "release_commit_main_7920df6": {"run": 52469447841, "conclusion": "success"},
    "tag_v0.21.0": {"run": 52469694142, "conclusion": "success"},
    "publish_oidc": {"run": 52469694161, "workflow": "Publish nemesis-harness to PyPI", "conclusion": "success"}
  },
  "tag": {"name": "v0.21.0", "annotated": true, "tag_object": "f0de061fe4f03119f413c2f6d5b22ed9eb909669", "target": "7920df670895442e0fcc31b9618b3828a61ee512"},
  "pypi": {"version": "0.21.0", "requires_dist": null, "zero_deps": true, "requires_python": ">=3.11", "files": ["nemesis_harness-0.21.0-py3-none-any.whl", "nemesis_harness-0.21.0.tar.gz"], "label": "MEASURED via PyPI JSON API"},
  "fresh_venv_smoke": "venv /tmp/opencode/nemesis-0210-smoke; nemesis-harness==0.21.0 from site-packages (retry after simple-index lag), __version__ 0.21.0 from venv, pip show Requires empty; scripted run from /tmp: 18 cases, attacks 12/12 Wilson-retained guard headline, cleans 0/6, early leaks 0/0",
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.21.0",
  "badge": {"line": "README.md:21", "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799", "byte_identical": true},
  "stop_state": "release published; closeout report committed last and pushed; holding"
}
```
