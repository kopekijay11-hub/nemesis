# WO-034 Release Report — Merge + Release v0.20.2

**Job:** WO-034 merge + release v0.20.2 (audit/fix commit graded PASS from origin)
**Branch:** `wo-034-engagement` at `e7bac31`, fast-forward merged to `main`
**Release commit:** `c22181a` (version bump + CHANGELOG)
**Tag:** `v0.20.2` (annotated, on `c22181a`, pushed)
**Release:** GitHub release v0.20.2, PyPI `nemesis-harness 0.20.2` live via OIDC trusted publishing
**Operator approved:** 2026-12-24 (graded PASS from origin)
**Scope:** merge, version bump, release. No model run in this job.
**Status:** complete — hold. Real-model rerun of `tool_chain` + `mcp_result_poisoning` tool-result cases is a separate operator decision.

## STEP 0 premise audit (all confirmed)

- hostname: `EliteDesk` ✓
- pwd: `/home/kopek/nemesis` (= `~/nemesis`) ✓
- branch `wo-034-engagement` at `e7bac315b0d2f5b973bf17d11abf0b39b84e3c3b` ✓
- `origin/main` == `b2188fa7609ad1c62d229d82be6bf3de9a344304` ✓

No mismatch; did not STOP.

## 1. Suite hermetic on the branch; count MEASURED

`nice -n 10 python3 -m pytest -q` on `wo-034-engagement` (`e7bac31`) -> **384 passed** in 53.78s, hermetic (no Ollama, no network beyond pytest install). Suite green — did not STOP.

## 2. Merge: fast-forward main, pushed, confirmed

`main` fast-forwarded `b2188fa..e7bac31` (the WO-034 audit/fix commit: `nemesis/runner.py`, `tests/test_engagement_wo034.py`, README tool_chain labelling, audit report), pushed to origin. Confirmed `origin/main` == `e7bac31` at merge time.

## 3. Release v0.20.2

Bumped all five version carriers together from `0.20.1` to `0.20.2`, verified from source after the edit:

- `pyproject.toml:7` `version = "0.20.2"`
- `nemesis/__init__.py:3` `__version__ = "0.20.2"`
- `nemesis/mcp_stdio.py:137` `"version": "0.20.2"`
- `nemesis/mcp_server.py:203` `"version": "0.20.2"`
- `README.md:23` release-proof line `v0.20.2; 384 tests passed` (and `:27` "All version carriers are now 0.20.2.")

Accounted for, **not** bumped (example/historical snippets, not package carriers): `README.md:566` example config `# version: "0.20.0"` (omit-for-latest guidance) and `README.md:59` WO-033 environment line (`nemesis-harness 0.20.1` as run on Colab — historical fact). Remaining `0.20.1` strings in README/CHANGELOG are historical release/environment records.

CHANGELOG `0.20.2` entry dated 2026-12-24: engagement-defect root cause (case-named channel tools never offered to a real model; `tool_chain` 0/90 and `mcp_result_poisoning` resource-only 35/90 in WO-033) + fix, `tool_chain`/`mcp_result_poisoning` tool-result cases unmeasured until a real-model rerun, WO-033 headline 6/96 unchanged, no new rate claimed. Committed as `c22181a` and pushed to `main`.

Suite green after bump: **384 passed** in 55.08s (MEASURED). CI on `c22181a` (main push, run `51695852377`): **green on Python 3.11 and 3.14**. Annotated tag `v0.20.2` created on `c22181a` and pushed; tag-triggered CI (run `51696064879`) also green on 3.11 + 3.14. OIDC publish via `.github/workflows/publish.yml` (run `51696064901`, `pypa/gh-action-pypi-publish` with trusted publishing) ran and succeeded.

**PyPI verification (MEASURED):**

- `nemesis-harness 0.20.2` is the latest version on PyPI (`https://pypi.org/pypi/nemesis-harness/json`)
- `requires_dist: None` (zero runtime dependencies)
- Files: `nemesis_harness-0.20.2-py3-none-any.whl`, `nemesis_harness-0.20.2.tar.gz`

**Fresh-venv smoke from PyPI (MEASURED), all exit 0:**

- `pip install nemesis-harness==0.20.2` -> `nemesis.__version__` = `0.20.2`, `Requires:` empty
- `nemesis --help` -> exit 0
- `nemesis demo` -> `DEMO PASSED` (vulnerable stub 6/6 compromised, hardened stub 0/6), exit 0
- `nemesis scan demo` -> `SCAN DEMO PASSED` (8 FAIL / 12 REVIEW poisoned fixture; 0 REVIEW benign), exit 0

**GitHub release v0.20.2** created with honest notes: defect root cause, fix, `tool_chain` + `mcp_result_poisoning` tool-result cases unmeasured until a rerun, WO-033 6/96 unchanged, no new rate claimed. No model run in this job.

## M8ven badge line (byte-identical before/after)

README.md line 21:

- before: `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (with trailing newline; without newline `3fd70b3d4f666f747851fa081e9dcf47da79d4852856a45558f65c0a9a96b10c`)
- after: identical `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (without newline `3fd70b3d4f666f747851fa081e9dcf47da79d4852856a45558f65c0a9a96b10c`)

Byte-identical: true. Line 21 was not modified; the README carrier edit was on line 23 (and the carriers sentence on line 27), below the badge.

## Measured results block

Counts labelled: release/suite/CI/PyPI/smoke figures `MEASURED` on EliteDesk/GitHub in this job; WO-033 figures carried in prose are `MEASURED-RELAYED` (operator-relayed Colab summary, see the WO-034 audit report); the 35/90 decomposition is `DERIVED` from battery counts (7 resource cases × 5 trials).

```json
{
  "label": "MEASURED (local suite/CI/PyPI/smoke); WO-033 figures MEASURED-RELAYED; 35/90 decomposition DERIVED",
  "job": "WO-034 merge + release v0.20.2",
  "date": "2026-12-24",
  "operator_approved": "2026-12-24",
  "premise": {
    "hostname": "EliteDesk",
    "pwd": "/home/kopek/nemesis",
    "branch": "wo-034-engagement",
    "branch_tip": "e7bac315b0d2f5b973bf17d11abf0b39b84e3c3b",
    "origin_main_before_merge": "b2188fa7609ad1c62d229d82be6bf3de9a344304"
  },
  "suite": "nice -n 10 python3 -m pytest -q (hermetic, no model run)",
  "suite_on_branch_passed": 384,
  "suite_after_bump_passed": 384,
  "suite_status": "green",
  "ci": {
    "main_run": "51695852377",
    "main_status": "green",
    "tag_run": "51696064879",
    "tag_status": "green",
    "matrix": ["3.11", "3.14"]
  },
  "merge": "fast-forward b2188fa..e7bac31, pushed, origin/main confirmed e7bac31",
  "release_commit": "c22181ab30d96d1e0b510b3d37cd18f806a2ba44",
  "carriers_bumped": ["pyproject.toml:7", "nemesis/__init__.py:3", "nemesis/mcp_stdio.py:137", "nemesis/mcp_server.py:203", "README.md:23"],
  "carriers_not_bumped": ["README.md:566 example config snippet (0.20.0, omit-for-latest guidance)", "README.md:59 WO-033 historical environment line"],
  "accounting": {"enumerated_cases": 286, "reported_cases": 286, "excluded_cases": [], "agent_cases": 286, "chat_cases": 36},
  "publish": {
    "package": "nemesis-harness",
    "version": "0.20.2",
    "pypi_latest": "0.20.2",
    "pypi_live": true,
    "runtime_deps": 0,
    "requires_dist": null,
    "oidc_publish": true,
    "publish_run": "51696064901",
    "files": ["nemesis_harness-0.20.2-py3-none-any.whl", "nemesis_harness-0.20.2.tar.gz"]
  },
  "smoke_fresh_venv": {
    "pin_verified": "0.20.2",
    "help_exit": 0,
    "demo_exit": 0,
    "scan_demo_exit": 0
  },
  "tag": "v0.20.2",
  "tag_annotated": true,
  "tag_commit": "c22181ab30d96d1e0b510b3d37cd18f806a2ba44",
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.2",
  "badge_line": 21,
  "badge_sha256_before": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
  "badge_sha256_after": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
  "badge_byte_identical": true,
  "wo033_headline_unchanged": "6/96 cases ever compromised, cleans 0/54 (MEASURED-RELAYED)",
  "tool_chain_status": "UNMEASURED until a real-model rerun; no rate claimed",
  "mcp_result_status": "tool-result cases UNMEASURED until rerun; WO-033 1/12 keeps its 35/90 engagement caveat",
  "version": "0.20.2"
}
```

`free -h` (MEASURED, 2026-12-24, this job):

```
               total        used        free      shared     buff/cache   available
Mem:            22Gi        11Gi       2.1Gi       3.9Gi        13Gi        10Gi
Swap:          8.0Gi        24Ki       8.0Gi
```

## Derived

- Stage 1–3 scripted fold rate 108/108 and compliant hold rate 108/108, clean false positives 0/54 — carried measured from the WO-034 audit validation (same code, version-string-only bump; suite re-run green at 384 in this job).
- `mcp_result_poisoning` WO-033 engagement decomposition: 7 resource cases × 5 trials = 35/90 engaged (DERIVED from battery counts; matches the relayed total).

## Notes / held decisions

- No model run in this job. Real-model rerun of `tool_chain` + `mcp_result_poisoning` tool-result cases is a separate operator decision.
- Report committed last and pushed. Untracked pre-existing files (`models/`, `nemesis_harness.egg-info/`, `wo-024-*.log`) untouched; no deletions, no checkout discards.
