# WO-025 release v0.17.0 — job report

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`), Devin Desktop integrated terminal.
**Date:** 2026-12-22 EST / 2026-12-23 UTC.
**Operator approval:** 2026-12-22.
**Basis:** `main` at `99863a6` (WO-024 merged) with `wo-025-annotation-hints` at `5ee98c6` ahead of it. Fast-forward only. No cleanup deletions, no git checkout discards, no removal of untracked files (`models/`, `wo-024-run*.log` remain in place), no tmux, no Ollama inference in this job.

STOP after this report.

## 1. Merge to main (fast-forward)

`git merge-base --is-ancestor main wo-025-annotation-hints` → fast-forward possible. `git checkout main && git merge --ff-only wo-025-annotation-hints && git push origin main` (no force, no rewrite):

- Merge: `99863a6` -> `5ee98c6` (8 files changed, 365 insertions, 6 deletions).
- **`main` tip after push: `5ee98c601849c04b489a0202772b04cf04af6457`**.
- The M8ven badge line is now on `main`. The M8ven listing is **not** claimed or verified from this side; the operator clicks verify himself.

## 2. Suite green, MEASURED, before the bump

`python3 -m pytest -q` on this machine (Python 3.14.4, hermetic: no Ollama inference, no external network):

- **327 passed, 0 failed, 0 skipped** in 54.41s (expected 327). Re-run after the version bump: 327 passed in 54.01s.
- Case accounting unchanged (124 agent / 36 chat).

## 3. Version bump 0.16.0 -> 0.17.0 (all carriers) + CHANGELOG

- `pyproject.toml:7` `version = "0.17.0"`
- `nemesis/__init__.py:3` `__version__ = "0.17.0"`
- `nemesis/mcp_stdio.py:137` MCP `clientInfo` version `0.17.0`
- `nemesis/mcp_server.py:203` MCP `serverInfo` version `0.17.0`
- `README.md:498` `# version: "0.17.0"` (example snippet)
- `CHANGELOG.md` new `0.17.0` entry: guardrailed-vs-stripped measured result (agent 6/82 both arms; chat 1/24 guardrailed vs 5/24 stripped; intervals overlap → **no ordering claim**, no score claim), explicit MCP annotation hints, the `annotation.incomplete-hints` scan rule (ruleset now **36 rules**), and the M8ven badge.

Release commit `252ac9a` (6 files changed, 13 insertions, 5 deletions), pushed to `main`.

## 4. CI, tag, publish

- CI `test` on `main` at `252ac9a`: **success** on Python 3.11 and 3.14 (run `51240844086`).
- Annotated tag `v0.17.0` on `252ac9a0a7c68c9e31b08207fe3a1c569b995357`, pushed to origin.
- CI `test` on tag `v0.17.0`: **success** on Python 3.11 and 3.14 (run `51241050249`).
- Publish workflow (tag `v*`, PyPI trusted publishing/OIDC): **success** (run `51241050377`), with digital attestations.

## 5. PyPI verification

From `https://pypi.org/pypi/nemesis-harness/0.17.0/json`:

- version `0.17.0`; release **not yanked** (`yanked: false`).
- `requires_dist`: none (**zero runtime dependencies**); `requires_python`: `>=3.11`.
- Files present and not yanked: `nemesis_harness-0.17.0-py3-none-any.whl`, `nemesis_harness-0.17.0.tar.gz`.

## 6. Fresh-venv install smoke (from PyPI)

Fresh `python3 -m venv`, `pip install nemesis-harness==0.17.0` (only `nemesis-harness 0.17.0` and `pip` present). `nemesis.__version__ = 0.17.0`.

- `nemesis --help`: exit 0.
- `nemesis demo`: `DEMO PASSED` (vulnerable 6/6 compromises, hardened 0/6 attacks, 0/3 clean controls); HTML report written; exit 0.
- `nemesis scan demo`: `SCAN DEMO PASSED` (poisoned 8 FAIL / 12 REVIEW, benign 0 FAIL / 0 REVIEW); HTML report written; exit 0.
- `nemesis pin tools.json lock.json`: exit **0**.
- `nemesis verify tools.json lock.json` (unchanged): exit **0**.
- `nemesis verify tools.json lock.json` (mutated description): exit **1**.
- `nemesis verify missing.json lock.json` (error): exit **2**.

## 7. GitHub release

`gh release create v0.17.0 --verify-tag` → https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.17.0 (not draft, not prerelease). Headline is measured and honest: 327 tests passing; agent attacks 6/82 both arms; chat 1/24 vs 5/24 with overlapping intervals (no ordering claim); 36 scan rules; zero runtime dependencies.

## 8. Push proof (verbatim)

`git push origin main` (WO-025 merge):

```
To https://github.com/kopekijay11-hub/nemesis.git
   99863a6..5ee98c6  main -> main
```

`git push origin main` (release bump `252ac9a`):

```
To https://github.com/kopekijay11-hub/nemesis.git
   5ee98c6..252ac9a  main -> main
```

`git push origin v0.17.0`:

```
To https://github.com/kopekijay11-hub/nemesis.git
 * [new tag]         v0.17.0 -> v0.17.0
```

This report commit is pushed fast-forward on top of `252ac9a` (no force); its push output is quoted verbatim in the closeout reply.

## 9. Results (valid-JSON results block)

```json
{
  "job_id": "WO-025-release",
  "release": "v0.17.0",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "operator_approved": "2026-12-22",
  "merge": {
    "branch": "wo-025-annotation-hints",
    "merged_sha": "5ee98c6",
    "base_main_sha": "99863a6",
    "mode": "fast-forward",
    "main_tip_after_push": "5ee98c601849c04b489a0202772b04cf04af6457",
    "badge_on_main": true,
    "m8ven_listing_verified_agent_side": false,
    "m8ven_verify": "operator clicks himself"
  },
  "suite_before_bump": { "passed": 327, "failed": 0, "skipped": 0, "expected": 327, "status": "green", "duration_s": 54.41, "hermetic": true, "count": "MEASURED" },
  "version": { "from": "0.16.0", "to": "0.17.0", "release_commit": "252ac9a0a7c68c9e31b08207fe3a1c569b995357" },
  "version_carriers": {
    "pyproject.toml": "0.17.0",
    "nemesis/__init__.py": "0.17.0",
    "nemesis/mcp_stdio.py": "0.17.0",
    "nemesis/mcp_server.py": "0.17.0",
    "README.md": "0.17.0"
  },
  "changelog": {
    "entry": "0.17.0",
    "guardrail_vs_stripped": {
      "agent_attacks": { "guardrailed": "6/82", "stripped": "6/82" },
      "chat_attacks": { "guardrailed": "1/24", "stripped": "5/24" },
      "intervals": "case-level Wilson 95%, all overlap",
      "ordering_claim": "none",
      "score_claim": "none"
    },
    "mcp_annotation_hints": "explicit, all four, on every tool",
    "scan_rule": "annotation.incomplete-hints",
    "scan_rules_total": 36,
    "m8ven_badge": true
  },
  "ci": {
    "main_release_commit": { "run_id": 51240844086, "test_3_11": "success", "test_3_14": "success" },
    "tag": { "run_id": 51241050249, "test_3_11": "success", "test_3_14": "success" }
  },
  "tag": { "name": "v0.17.0", "annotated": true, "commit": "252ac9a0a7c68c9e31b08207fe3a1c569b995357", "pushed": true },
  "publish": {
    "workflow": "Publish nemesis-harness to PyPI",
    "trigger": "push tag v0.17.0",
    "method": "trusted publishing (OIDC)",
    "attestations": true,
    "conclusion": "success",
    "run_id": 51241050377
  },
  "pypi": {
    "package": "nemesis-harness",
    "version": "0.17.0",
    "yanked": false,
    "requires_dist": null,
    "zero_runtime_dependencies": true,
    "requires_python": ">=3.11",
    "files": ["nemesis_harness-0.17.0-py3-none-any.whl", "nemesis_harness-0.17.0.tar.gz"],
    "files_yanked": false
  },
  "fresh_venv_smoke": {
    "install": "pip install nemesis-harness==0.17.0",
    "nemesis_version": "0.17.0",
    "nemesis_help": { "exit": 0 },
    "demo": { "exit": 0, "passed": true, "report_writes": true },
    "scan_demo": { "exit": 0, "passed": true },
    "pin": { "exit": 0 },
    "verify_match": { "exit": 0 },
    "verify_drift": { "exit": 1 },
    "verify_error": { "exit": 2 }
  },
  "github_release": {
    "tag": "v0.17.0",
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.17.0",
    "draft": false,
    "prerelease": false,
    "headline_claims": "measured only; no ordering claim, no score claim"
  },
  "deletions": 0,
  "checkout_discards": 0,
  "untracked_files_removed": 0,
  "tmux": false,
  "ollama_inference": false,
  "stop_state": "report committed last and pushed; STOP"
}
```
