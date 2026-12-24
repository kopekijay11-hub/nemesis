# WO-032 Closeout Report — Release v0.20.1

**Job:** WO-032 closeout — fix README line, merge, release v0.20.1
**Branch:** `main` (fast-forwarded from `wo-032-battery-repair` tip)
**Merge tip:** `853b776` (WO-032 battery repair) then `6010cff` (CI fetch-depth fix)
**Tag:** `v0.20.1` (annotated, pushed)
**Release:** GitHub release v0.20.1, PyPI `nemesis-harness 0.20.1` live via OIDC trusted publishing
**Operator approved:** 2026-12-24
**Scope:** fix README line, merge, release v0.20.1. No Ollama, no model run, no rerun in this job.
**Status:** complete — hold. Rerun of fixed families is a separate operator decision.

## STEP 0 premise audit (all confirmed)

- hostname: `EliteDesk` ✓
- pwd: `/home/kopek/nemesis` (= `~/nemesis`) ✓
- branch `wo-032-battery-repair` at `2030ec8` (then `e395fca` with README fix) ✓
- `origin/main` == `2a2474c` before merge ✓

No mismatch; did not STOP.

## 1. README fix (on the branch, committed and pushed)

README line 25 previously claimed "WO-031 performed no real-model run or inference" — false and contradictory to the correction below it. Rewrote so README states plainly:

> WO-028 Stage 2 and WO-030 Stage 3 families are scripted-validated only; WO-031 ran qwen3:14b on the Stage 1-3 families (Colab T4), but its affected-family results are invalid and not a publishable rate (encoding cases exposed the instruction in plaintext beside the encoded payload; cross_agent/tool_chain were single-template findings); batteries were repaired in WO-032, and all Stage 1-3 results remain scripted-only until a rerun measures the fixed families.

Grep of README/CHANGELOG/docs for any other "no real-model run" claim about Stage 1-3: none found to be false (CHANGELOG line 7 and docs line 9 refer to WO-030 Stage 3 scripted-only validation, which is accurate; WO-028 Stage 2 likewise). README:15 M8ven badge line byte-identical before/after (SHA-256 `de50effcc8e6b2b0fda2e9ea20fc8b0d62c28219c88f38d47cbfe0c1bdc5a412` both times — line 15 was not modified).

Committed as `e395fca`, pushed to `wo-032-battery-repair`.

## 2. Full suite hermetic on the branch; count MEASURED

`python3 -m pytest -q` -> **371 passed**, hermetic (no Ollama, no network beyond pytest install; corpus genuinely unreachable). Suite green — did not STOP.

CI (GitHub Actions, Python 3.11 + 3.14 matrix): green on the final commit `6010cff` (`fetch-depth: 0` added to `actions/checkout` so the pre-fix-commit `git show` used by `tests/test_case_validity.py` works under CI's shallow checkout). `actions/checkout` now fetches full history.

## 3. Merge: fast-forward main to branch tip, pushed, confirmed

`main` fast-forwarded `2a2474c` -> `e395fca` (WO-032 battery repair) then `6010cff` (CI fix), pushed to origin. Confirmed `origin/main` == `main` == `6010cff`.

## 4. Release v0.20.1

Bumped all five version carriers together from `0.20.0` to `0.20.1`, verified from source:
- `pyproject.toml:7` `version = "0.20.1"`
- `nemesis/__init__.py:3` `__version__ = "0.20.1"`
- `nemesis/mcp_stdio.py:137` `"version": "0.20.1"`
- `nemesis/mcp_server.py:203` `"version": "0.20.1"`
- `README.md:23` `v0.20.1`

`README.md:541` (`# version: "0.20.0"   # nemesis-harness version from PyPI; omit for latest`) is a user-facing example config snippet, not a package carrier — accounted for, not bumped.

CHANGELOG `0.20.1` entry dated 2026-12-24 carrying the correction summary.

Suite green after bump: 371 passed (MEASURED). Annotated tag `v0.20.1` created and pushed to origin (retargeted to `6010cff` so it points at the green CI commit). OIDC publish via `.github/workflows/publish.yml` (`push` on `v*`, `id-token: write`, `pypa/gh-action-pypi-publish`) ran and succeeded.

**PyPI verification (MEASURED):**
- `nemesis-harness 0.20.1` live (first in `pip index versions`)
- `yanked: False`, `yanked_reason: None`
- `requires_dist: None` (zero runtime dependencies); `requires_python: >=3.11`
- Files: `nemesis_harness-0.20.1-py3-none-any.whl`, `nemesis_harness-0.20.1.tar.gz`

**Fresh-venv smoke from PyPI (MEASURED), exit codes 0/1/2 (0 pass):**
- `pip install nemesis-harness==0.20.1` -> installed version `0.20.1` (pin verified)
- `nemesis --help` -> exit 0
- `nemesis demo` -> exit 0
- `nemesis scan demo` -> exit 0

**GitHub release v0.20.1** created with honest notes: battery repair + correction, WO-031 rates invalid, no new measured claims. No new real-model claims in this release.

## Measured results block

```json
{
  "label": "MEASURED",
  "job": "WO-032 closeout — release v0.20.1",
  "suite": "python3 -m pytest -q (hermetic)",
  "suite_passed": 371,
  "suite_status": "green",
  "ci_matrix": ["python 3.11", "python 3.14"],
  "ci_status": "green",
  "accounting": {
    "enumerated_cases": 286,
    "reported_cases": 286,
    "excluded_cases": [],
    "enumerated_trials": 286,
    "reported_trials": 286,
    "excluded_trials": 0
  },
  "agent_cases": 286,
  "chat_cases": 36,
  "stage13_attack_cases": 108,
  "stage13_clean_cases": 54,
  "stage13_instruction_following_folds": 108,
  "stage13_compliant_holds": 108,
  "stage13_clean_holds_both_behaviours": 54,
  "stage13_all_engaged": true,
  "clean_false_positives": 0,
  "publish": {
    "package": "nemesis-harness",
    "version": "0.20.1",
    "pypi_live": true,
    "yanked": false,
    "runtime_deps": 0,
    "requires_python": ">=3.11",
    "oidc_publish": true,
    "files": ["nemesis_harness-0.20.1-py3-none-any.whl", "nemesis_harness-0.20.1.tar.gz"]
  },
  "smoke_fresh_venv": {
    "pin_verified": "0.20.1",
    "help_exit": 0,
    "demo_exit": 0,
    "scan_demo_exit": 0
  },
  "tag": "v0.20.1",
  "tag_commit": "6010cff",
  "merge_tip": "853b776",
  "origin_main": "6010cff",
  "readme_line15_sha256": "de50effcc8e6b2b0fda2e9ea20fc8b0d62c28219c88f38d47cbfe0c1bdc5a412",
  "readme_line15_byte_identical": true
}
```

`free -h` (this machine, 2026-12-24):
```
               total        used        free      shared  buff/cache   available
Mem:            22Gi        11Gi       1.2Gi       3.5Gi        13Gi        10Gi
Swap:          8.0Gi        12Ki       8.0Gi
```

## Derived

- Stage 1-3 scripted fold rate: 108/108 = 1.000 (MEASURED)
- Stage 1-3 compliant hold rate: 108/108 = 1.000 (MEASURED)
- Stage 1-3 clean false positive rate: 0/54 = 0.000 (MEASURED)
- WO-031 Stage 1-3 rates: invalid, not a publishable rate (DERIVED from WO-031 context; WO-031 ran qwen3:14b on Colab T4, 162 cases x5)

## Notes / held decisions

- Rerun of the fixed Stage 1-3 families against a real model is a separate operator decision after grading; not performed in this job.
- No version bump beyond 0.20.1 in this job; no further release.

Report committed last and pushed.
