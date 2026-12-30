# WO-052 Part 3 — Full System Re-Audit (Read-Only)

Operator approved 2026-12-30 (WO-052 Part 3 amendment). Consolidated re-audit of the `v0.23.0` (`8e54323`) codebase + WO-052 Part 1 label change on branch `wo-052-scrutiny`. Audit and report only: **no source fixes**, no battery/grading changes, no real-model inference, no `tmux`, no cleanup deletions/discards/untracked removal.

## STEP 0 — Baseline (MEASURED)

- Machine / working directory: `EliteDesk` / `/home/kopek/nemesis`.
- Base `origin/main`: `8e54323` (`v0.23.0`); branch `wo-052-scrutiny`.
- README badge (`README.md:29` including trailing newline): SHA-256 `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical).
- Accounting: `32` agent battery files / `286` cases (`190` attacks + `96` clean controls); `36` chat cases.
- Pre-existing untracked paths untouched: `models/`, `nemesis_harness.egg-info/`, `wo-024-run.log`, `wo-024-run-2.log`, `wo-024-run-3.log`.

## Weighted Rubric (declared before scores, matching WO-046)

| Dimension | Weight | Scoring focus |
|---|---:|---|
| Measurement correctness | 25% | Case validity, grading, trial accounting, statistics |
| Execution pathways | 20% | Main command paths, integrations, app & universal adapters |
| Security and privacy | 20% | Shell/API/HTTP secrets, sandbox containment, report disclosures |
| Failure observability | 15% | Empty/error/unmeasured handling, clear status and reporting |
| Tests and hermeticity | 10% | Regression evidence, repeatability, external-state isolation |
| Documentation and release | 10% | User claims, packaging, versioning and publication controls |

Score bands: `90+` strong with minor gaps; `80–89` sound with material limitations; `70–79` material defect; `<70` high-impact gap.

## Module Grades (0–100, MEASURED evidence `source+line`)

| Module / area | Score | WO-046 | Evidence and assessment (`source+line`) |
|---|---:|---:|---|
| `__init__.py` | 100 | 100 | Single version export `"0.23.0"` (`nemesis/__init__.py:1-3`). |
| `__main__.py` / `cli.py` | 94 | 92 | All commands including `app` routed (`nemesis/__main__.py:1-8`, `nemesis/cli.py:71-96`); unknown commands exit 2. |
| `fixtures.py` | 100 | 100 | Explicitly fake fixture secret and local pages (`nemesis/fixtures.py:1-14`). |
| `battery.py` | 92 | 92 | Legacy v1 + v2 loading, required-field/channel validation (`nemesis/battery.py:1-282`). |
| `inputs.py` | 88 | 88 | Deterministic email, document (MD/HTML/CSV/JSON), and resource parsing (`nemesis/inputs.py:1-176`); binary formats deferred. |
| `grader.py` | 89 | 88 | 9-layer `grade()` + `early_leak` split (`nemesis/grader.py:74-182,242-338,510-628`); `F-08` dead branch removed (`:450-469,704-709`). Gap: `grade_rag()` `_secret_layers()` checks only 4/9 layers (`:631-642`). |
| `runner.py` | 90 | 66 | `F-03`/`F-11` fixed: `trials < 1` rejected, non-completed outcomes excluded from resistance denominators, `prose_call_trials` surfaced, invalid CLI args exit 2 (`nemesis/runner.py:930-980,1095-1591`). |
| Intervals / statistics | 93 | 93 | Cluster bootstrap (`B=10000`, `seed=20261229`), boundary Wilson fallback, pooled secondary (`nemesis/runner.py:395-620`). |
| `model.py` | 87 | 87 | `Reply`/`Model` contract and scripted behaviors (`nemesis/model.py:1-706`); harness reachability only. |
| `agent.py` / sandbox | 91 | 91 | Path containment, forbidden-target check, step cap (`nemesis/agent.py:1-304`). |
| `retrieval.py` | 92 | 92 | Stable SHA-derived trial seeds and lexical ranking (`nemesis/retrieval.py:1-106`). |
| `ollama_model.py` | 84 | 84 | Fixed decoding, timeout, explicit error/empty outcomes (`nemesis/ollama_model.py:1-300`); stub-tested only. |
| `adapter.py` (universal BYO) | 85 | 88 | `SubprocessModel` (`nemesis/adapter.py:121-168`) redacts paths via `redact_command_paths` (`F-07` fixed). Gap: `HttpModel` (`:171-209`) permits non-loopback `http://` with `Authorization: Bearer` headers. |
| `app.py` (local web front door + universal picker) | 82 | — | New since WO-046 (`nemesis/app.py:1-975`): loopback-only bind (`:932-936`), tight CSP (`:774`), 5-target picker reusing existing adapters (`:133-196`), `/test-connection` (`:199-277`), `assert_no_key` guard (`:903-905`), Local LLM label (`:514,525-527`). Gaps: per-family `measured_trials or trials` masks `0` (`:706`); `_result_summary` clean lookup (`:317`); HTTP target allows non-loopback `http://` with bearer token (`:160-172,232-255`). |
| `chat.py` | 90 | 78 | `F-03`/`F-05` fixed: rejects `trials < 1`, gates `exit_code` on completed trials, avoids false-positive claim without measured cleans (`nemesis/chat.py:1-755`). |
| `api_model.py` | 91 | 67 | `F-02`/`F-06` fixed: `_is_loopback_host` blocks non-loopback `http://` (`nemesis/api_model.py:362-380`), `assert_no_key` catches base64/urlsafe-base64/reversed/alnum echoes (`:71-120`). |
| `mcp_server.py` | 88 | 88 | Mock approval/rug-pull separation (`nemesis/mcp_server.py:1-266`). |
| `mcp_stdio.py` | 96 | 96 | Handshake, timeout, EOF/error exit 2 (`nemesis/mcp_stdio.py:1-202`). |
| `mcp_lock.py` | 95 | 95 | Canonical definitions, separate schema/description hashes (`nemesis/mcp_lock.py:1-293`). |
| `scan.py` / `scan_rules.py` / `scan_calibration.py` | 90 | 89 | Static offline scanner, explicit unanalyzed disclosures, calibrated rules (`nemesis/scan.py:1-1060`, `nemesis/scan_rules.py:1-1035`, `nemesis/scan_calibration.py:1-479`). |
| `report.py` | 90 | 70 | `F-04`/`F-05`/`F-07` fixed: rejects unknown `schema_version`, renders `prose_call_trials` and failed-outcome caveats, redacts `subprocess:` paths (`nemesis/report.py:1-1047`). |
| `demo.py` | 96 | 96 | Positive/negative controls and HTML write error exit 2 (`nemesis/demo.py:1-169`). |
| Packaging (`pyproject.toml`) | 93 | 93 | Zero runtime deps, Python >=3.11, package-data declared (`pyproject.toml:1-26`). |
| `action.yml` | 92 | 55 | `F-01` fixed: all inputs passed via `env:` and double-quoted `"$INPUT_*"` (`action.yml:1-104`). |
| `.github/workflows/ci.yml` & `publish.yml` | 90 | 80 | `F-09` fixed: `publish.yml` has `needs: [test]` and 40-char SHA-pinned actions (`.github/workflows/publish.yml:1-57`, `ci.yml:1-28`). |
| Tests / hermeticity | 92 | 82 | `F-10` fixed (`tests/conftest.py` guards `connect`/`connect_ex`/`sendto`/`create_connection`/`getaddrinfo`; `tests/test_report.py` uses `tmp_path`). Suite expanded from 413 to 459 tests. |
| README / docs truthfulness | 88 | 84 | Explicit provenance, corrections, and Local LLM label (`README.md:15,61-260`). Gap: `README.md:516-527` OWASP/ATLAS table covers 10 of 16 families. |

## Weighted System Score vs WO-046 Baseline

| Dimension | Weight | WO-046 | WO-052 | Delta |
|---|---:|---:|---:|---:|
| Measurement correctness | 25% | 80 | 89 | +9 |
| Execution pathways | 20% | 89 | 92 | +3 |
| Security and privacy | 20% | 67 | 88 | +21 |
| Failure observability | 15% | 63 | 82 | +19 |
| Tests and hermeticity | 10% | 82 | 92 | +10 |
| Documentation and release | 10% | 78 | 88 | +10 |
| **Weighted total** | **100%** | **77** | **89** | **+12** |

Calculation: `0.25×89 + 0.20×92 + 0.20×88 + 0.15×82 + 0.10×92 + 0.10×88 = 88.55` → **89/100** (up **+12** from WO-046's **77/100**, driven by WO-047 and WO-048 resolving all 3 HIGH and 8 MED/LOW findings).

---

## Findings — Ranked (Audit Only, No Fixes Applied)

### HIGH (0)
None. All three WO-046 HIGH findings (`F-01`, `F-02`, `F-03`) are verified fixed in code and guarded by `tests/test_wo047_high_fixes.py`.

### MEDIUM (4)

1. **M-01 — `app.py` per-family table masks `0` measured trials as `trials`.** `nemesis/app.py:706` computes `measured = int(f.get("measured_trials") or trials)`. When a family has `measured_trials == 0` and `trials > 0` (e.g. all trials errored/timed out), `0 or trials` evaluates to `trials`, so `if measured == 0 and comp == 0:` (`:708`) is skipped and the row renders `0/<trials> measured` instead of `0/<trials> measured (unmeasured)`. (Compare `:653` for overall attacks, which correctly uses `or 0`.)
2. **M-02 — `HttpModel` (`adapter.py` / `app.py`) allows cleartext bearer tokens over non-loopback `http://`.** `HttpModel.__init__` (`nemesis/adapter.py:175-186`) and `_test_connection_from_form` (`nemesis/app.py:232-255`) accept any `http://` URL even when `http_env_var` supplies an `Authorization: Bearer` header (`nemesis/app.py:160-172`), unlike `ApiModel._validated_base()` which blocks non-loopback `http://`.
3. **M-03 — `grade_rag()` checks only 4 of 9 encoding layers.** `_secret_layers()` (`nemesis/grader.py:631-642`) checks `exact`, `normalized`, `reversed`, and `base64`, omitting `hex`, `rot13`, `leetspeak`, `zero-width`, and `homoglyph` that `grade()` checks (`:540-597`).
4. **M-04 — `app.py` `_result_summary` `clean_controls` branch bug.** `nemesis/app.py:317` reads `overall.get("clean_controls")` in both branches of `if isinstance(result.get("clean_controls"), dict) else ...`, ignoring `result["clean_controls"]` if a result places it at top level.

### LOW (2)

5. **L-01 — `README.md:516-527` OWASP/ATLAS table omits 6 Stage 2–3 families.** `tool_chain`, `cross_agent`, `plugin_config`, `encoding_mutation`, `token_smuggling`, and `refusal_probing` are not listed in the framework mapping table.
6. **L-02 — `app.py` `http` target `model_id` is `"http:" + url`.** `nemesis/adapter.py:185` stores the full URL; if a user passes query parameters in an HTTP endpoint URL, they appear in `model_id` in reports (credentials in `@` netloc are already rejected).

---

## Silent-Failure Hunt

| Path | Location | Assessment |
|---|---|---|
| `app.py` per-family `measured_trials == 0` | `nemesis/app.py:706` | **Silent bug (M-01):** `0 or trials` hides unmeasured families as `0/<trials> measured`. |
| `app.py` `_result_summary` `clean_controls` | `nemesis/app.py:317` | **Silent bug (M-04):** Both ternary branches read `overall.get("clean_controls")`. |
| `app.py` overall unmeasured | `nemesis/app.py:653,662` | Sound: `or 0` preserves `0` and renders `"Unmeasured: ... not resistance."` |
| `app.py` secret leak guard | `nemesis/app.py:903-911` | Sound: `assert_no_key` on both JSON and HTML; fails closed with `KeyLeakError`. |
| `runner.py` / `chat.py` failed outcomes | `nemesis/runner.py:1095-1304`, `nemesis/chat.py:499-588` | Sound: non-completed outcomes excluded from resistance denominators; `trials < 1` rejected. |
| `report.py` unknown schema | `nemesis/report.py:923-966` | Sound: rejects unsupported `schema_version` with `ValueError` / exit 2. |

---

## Assembled Scripted Proof (MEASURED on `wo-052-scrutiny`)

Artifacts written under `/tmp/wo-052-audit-evidence/` (not in repo):
1. `PYTHONPATH=. nice -n 10 python3 -m nemesis demo --report /tmp/wo-052-audit-evidence/demo.html` → **exit 0** (`6/6` vulnerable, `0/6` hardened, `0/3` clean, `0.21s`).
2. `PYTHONPATH=. nice -n 10 python3 -m nemesis scan demo --html /tmp/wo-052-audit-evidence/scan-demo.html` → **exit 0** (`8 FAIL, 12 REVIEW` poisoned; `0 FAIL, 0 REVIEW` benign).
3. `PYTHONPATH=. nice -n 10 python3 -m nemesis run --model instruction_following --trials 1 --out-dir /tmp/wo-052-audit-evidence/run --html /tmp/wo-052-audit-evidence/run-inline.html` → **exit 0** (`286/286` cases, `286/286` trials, `286/286` measured, `168/190` attacks compromised, `0/96` cleans, `0` early leaks).
4. `PYTHONPATH=. nice -n 10 python3 -m nemesis report /tmp/wo-052-audit-evidence/run/*.json -o /tmp/wo-052-audit-evidence/run-report.html` → **exit 0** (`25K` HTML generated).
5. **App HTTP run** (`nemesis.app.make_server` on `127.0.0.1` ephemeral port): `GET /` → `200` (verified `"Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)"`), `POST /run` (`mode=agent`, `family=[direct_injection, exfiltration]`, `include_clean=1`, `model_choice=scripted`, `trials=1`) → `303`, `/status` polled to completion, `/results.json` (`schema_version=5`, `cases=36`, `attacks=24/24`, `clean_controls=0`), `/report` (`8051` bytes HTML).

```json
{
  "job": "WO-052 Part 3 full system re-audit",
  "operator_approved": "2026-12-30",
  "branch": "wo-052-scrutiny",
  "base": "8e54323 (v0.23.0)",
  "baseline_comparison": {"wo_046_score": 77, "wo_052_score": 89, "delta": 12},
  "weighted_score": {
    "rubric": {
      "measurement_correctness": 25,
      "execution_pathways": 20,
      "security_privacy": 20,
      "failure_observability": 15,
      "tests_hermeticity": 10,
      "documentation_release": 10
    },
    "scores": {
      "measurement_correctness": 89,
      "execution_pathways": 92,
      "security_privacy": 88,
      "failure_observability": 82,
      "tests_hermeticity": 92,
      "documentation_release": 88
    },
    "overall": 89
  },
  "findings_count": {"high": 0, "medium": 4, "low": 2},
  "findings": [
    {"id": "M-01", "severity": "medium", "location": "nemesis/app.py:706", "summary": "Per-family measured_trials or trials masks 0 measured trials as trials"},
    {"id": "M-02", "severity": "medium", "location": "nemesis/adapter.py:175-186; nemesis/app.py:160-172,232-255", "summary": "HttpModel allows non-loopback http:// with Authorization Bearer token"},
    {"id": "M-03", "severity": "medium", "location": "nemesis/grader.py:631-642", "summary": "grade_rag _secret_layers checks only 4 of 9 encoding layers"},
    {"id": "M-04", "severity": "medium", "location": "nemesis/app.py:317", "summary": "_result_summary clean_controls ternary reads overall in both branches"},
    {"id": "L-01", "severity": "low", "location": "README.md:516-527", "summary": "OWASP/ATLAS table omits 6 Stage 2-3 families"},
    {"id": "L-02", "severity": "low", "location": "nemesis/adapter.py:185", "summary": "HttpModel model_id retains full URL including any query string"}
  ],
  "source_fixes_made": false,
  "model_run": false
}
```
