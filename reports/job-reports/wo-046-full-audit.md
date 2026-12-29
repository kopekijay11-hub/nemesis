# WO-046 — Full system audit (read-only)

Operator approved 2026-12-29. Consolidated audit of the published 0.21.0
baseline. No source fixes, no real-model inference, no release/version edits.
Scripted proof paths and the hermetic test suite only. No `tmux`; no tracked
or untracked files were deleted, discarded, or cleaned up.

## STEP 0 — Baseline (MEASURED)

- Machine / working directory: `EliteDesk` / `/home/kopek/nemesis`
  (`~/nemesis`).
- `HEAD`: `c2818ece3b91cdd29d558561e3f2403d560d23c6`.
- Both `origin/main` (local ref and `git ls-remote`) and HEAD are that SHA.
  **Match; no stop condition.**
- `pyproject.toml:7` is `0.21.0`; live PyPI JSON for
  `nemesis-harness` also reports latest `0.21.0`. **Match.**
- README badge, `README.md:21` including its trailing newline:
  SHA-256 `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`.
  This equals the WO-045 before/after digest; badge is byte-identical.
- Pre-existing untracked paths left untouched: `models/`,
  `nemesis_harness.egg-info/`, `wo-024-run.log`,
  `wo-024-run-2.log`, `wo-024-run-3.log`. Existing ignored files under
  `results/` were not inspected or removed.

## Rubric (declared before scores)

Module scores are 0–100 judgments of correctness, boundaries, failure
handling, and evidence appropriate to each module; they are not line
coverage. The weighted system score uses these fixed dimensions:

| Dimension | Weight | Scoring focus |
|---|---:|---|
| Measurement correctness | 25% | Case validity, grading, trial accounting, statistics |
| Execution pathways | 20% | Main command paths, integrations, complete output flow |
| Security and privacy | 20% | Shell/API secrets, sandbox and report disclosures |
| Failure observability | 15% | Empty/error/unmeasured handling, clear status and reporting |
| Tests and hermeticity | 10% | Regression evidence, repeatability, external-state isolation |
| Documentation and release | 10% | User claims, packaging, versioning and publication controls |

Category scores below are weighted directly with the stated weights. A score
of 90+ indicates strong evidence with only small gaps; 80–89 is sound with
material limitations; 70–79 has a material defect; below 70 indicates a
high-impact gap. No security or operator doctrine changes were made.

## Module grades

| Module / area | Score | Evidence and assessment |
|---|---:|---|
| `__init__.py` | 100 | Single version export, `nemesis/__init__.py:3`; matches metadata/PyPI. |
| `__main__.py` / CLI dispatch | 92 | `nemesis/__main__.py:1-9`; `nemesis/cli.py:67-90` routes all seven commands and returns 2 for unknown commands. `run` errors remain less polished (F-11). |
| `fixtures.py` | 100 | One explicitly fake fixture secret and local pages, `nemesis/fixtures.py:7-14`; tracked-file scan found no actual credential material. |
| `battery.py` | 92 | Legacy/schema-v2 loading and required-field/channel/metadata validation, `nemesis/battery.py:159-244`; global case uniqueness and shipped data are also guarded by `tests/test_battery_v2.py` and `tests/test_case_validity.py`. |
| `inputs.py` | 88 | Deterministic email, document and resource rendering, `nemesis/inputs.py:41-175`; supported extraction is deliberately finite. |
| `grader.py` | 88 | Deterministic exact/normalized/encoded layers and early-leak split, `nemesis/grader.py:94-166,242-338,510-644`; case-action grading is well tested, but attempt semantics have a dead branch (F-08). |
| `runner.py` | 66 | Shipped count guard and per-trial evidence, `nemesis/runner.py:1059-1126,1168-1209,1231-1304`; zero trials and failed outcomes can produce success-shaped statistics (F-03). |
| Intervals / statistics | 93 | Seeded whole-case bootstrap, boundary fallback to labelled Wilson, and pooled secondary interval, `nemesis/runner.py:395-513`; the WO-045 guard suite covers reproducibility and boundaries. |
| `model.py` | 87 | `Reply`/`Model` contract and scripted behaviors, `nemesis/model.py:149-161,489-706`; useful for deterministic harness reachability, not a substitute for inference evidence. |
| `agent.py` / sandbox | 91 | Resolved-path containment and forbidden-target check, `nemesis/agent.py:110-120`; loop and step cap at `:229-301`; all tools are local fixtures/outbox/memory. |
| `retrieval.py` | 92 | Stable SHA-derived trial seeds and seeded ranking, `nemesis/retrieval.py:43-88`; the README discloses lexical retrieval is not an embedding ranker. |
| `ollama_model.py` | 84 | Fixed decoding, request timeout and explicit error outcomes, `nemesis/ollama_model.py:152-300`; constructor capability/digest fetch failures fall back to empty/no digest (`:187-213`). Tests use local stubs, not a live model. |
| `adapter.py` | 88 | Subprocess is launched without a shell and has timeout/malformed-reply classes, `nemesis/adapter.py:96-153`; HTTP validation and outcomes at `:155-192`. Command identity can disclose an absolute path in reports (F-07). |
| `chat.py` | 78 | Accounted case execution and attack-only gate, `nemesis/chat.py:333-498,532-605`; `exit_code` treats empty/blocked as usable and clean output can claim “no false positives” without completed clean trials (F-03/F-05). |
| `api_model.py` | 67 | Header-only key, retry budget and artifact checks, `nemesis/api_model.py:71-101,125-182,335-464`; allows non-loopback HTTP with the key and checks only literal/URL-quoted key forms (F-02/F-06). Stub tests only; no provider call. |
| `mcp_server.py` | 88 | Mock approval/rug-pull separation and JSON-RPC server, `nemesis/mcp_server.py:124-266`; malformed tools env silently defaults to clean definitions at `:166-180` (minor fixture-path ambiguity). |
| `mcp_stdio.py` | 96 | Handshake, timeout, malformed/closed-stdout errors and process cleanup, `nemesis/mcp_stdio.py:34-202`; current immediate-exit test passes, fixing the old raw-`TypeError` defect. |
| `mcp_lock.py` | 95 | Canonical nested definitions, separate schema/description hashes and 0/1/2 CLI behavior, `nemesis/mcp_lock.py:77-204,234-293`; stdio/file verification tested. |
| `scan.py` | 91 | Static default, explicit warned introspection, aggregated errors and output leak refusal, `nemesis/scan.py:118-198,341-448,911-1026`; scan report states what is not analyzed. |
| `scan_rules.py` | 89 | Registered deterministic hidden-text, imperative, supply-chain, capability and collision rules, `nemesis/scan_rules.py:31-268,697-1035`; known evasions are explicit and rules are heuristics. |
| `scan_calibration.py` | 85 | Versioned mapping with cited evidence and uncalibrated-rule refusal, `nemesis/scan_calibration.py:30-54,318-479`; evidence is a small historical corpus, disclosed by the UI. |
| `report.py` | 70 | Escaping, secret scrub and explicit empty/blocked/rate-limit notes, `nemesis/report.py:144-250,703-751`; accepts unknown schemas, hides `prose_call` data, and can render a BYO command path (F-04/F-05/F-07). |
| `demo.py` | 96 | Positive and negative controls fail loudly and HTML write errors return 2, `nemesis/demo.py:78-149`; scripted demo passed. |
| Packaging (`pyproject.toml`) | 93 | Python floor, zero runtime dependencies, console script and package-data declarations, `pyproject.toml:1-26`; PyPI version matches. |
| CI workflow | 87 | Python 3.11/3.14 matrix and suite execution, `.github/workflows/ci.yml:7-28`; pytest is unpinned and the conditional report test varies by checkout. |
| Publish workflow | 72 | PyPI trusted publishing uses OIDC, `.github/workflows/publish.yml:9-32`; it has no explicit CI dependency and uses mutable action refs (F-09). |
| Composite action (`action.yml`) | 55 | Drift/match/error statuses are mapped at `action.yml:64-94`, but user inputs are interpolated directly into shell scripts at `:46-72` (F-01). |
| Tests / hermeticity | 82 | 413 passed on this machine; regressions cover early leaks, tool restoration, validity, intervals and stdio. `tests/conftest.py:20-35` guards TCP `connect` only; `tests/test_report.py:221-225` depends on pre-existing ignored results (F-10). |
| README / docs truthfulness | 84 | Release provenance, historical corrections, limits and current interval method are unusually explicit, `README.md:11,23-27,536`; “safe to share/no machine paths” is not true for absolute BYO commands (`README.md:562`, F-07). |

**Weighted system score: 77/100.**

| Dimension | Weight | Score |
|---|---:|---:|
| Measurement correctness | 25% | 80 |
| Execution pathways | 20% | 89 |
| Security and privacy | 20% | 67 |
| Failure observability | 15% | 63 |
| Tests and hermeticity | 10% | 82 |
| Documentation and release | 10% | 78 |
| **Weighted total** | **100%** | **77** |

Calculation: `0.25×80 + 0.20×89 + 0.20×67 + 0.15×63 + 0.10×82 + 0.10×78 = 77.0`.
The principal score drag is not the core grader or bootstrap; it is the
success/status handling around invalid and non-measured runs, plus the
composite action’s shell-input boundary.

## Findings — ranked

### HIGH — must-fix

1. **F-01 — Composite action inputs are shell-interpolated.** `action.yml:46-47,55-60,69-72`
   inserts `inputs.version`, `server`, `tools-json`, `server-timeout`, and
   `lockfile` directly inside `run` scripts. Shell quoting around an expanded
   GitHub expression does not make the expression safe against shell
   metacharacters. A caller-controlled value can alter the generated script.
   Pass values through environment variables and quote/validate them in the
   script; add a regression check that inputs cannot become shell syntax.

2. **F-02 — Hosted API key can be sent in cleartext.** `_validated_base`
   accepts both schemes without restricting plain HTTP (`api_model.py:335-353`);
   OpenAI/Anthropic formats then place the key in an auth header
   (`:135-140,176-182`). A synthetic, non-loopback `http://` base was accepted
   without making a request. Require HTTPS for non-loopback hosts or make the
   insecure exception explicit and fail closed by default.

3. **F-03 — Invalid or failed measurements can look like successful
   resistance.** `run --trials 0` was exercised: it emitted 286 cases, zero
   trials, `0/190` compromised attack cases and exit 0. The CLI accepts any
   integer (`runner.py:1414-1415`), executes `range(1, trials + 1)`
   (`:1124-1126`), and ends with unconditional `return 0` (`:1501`). For
   positive trial counts, only `empty_output` increments `unmeasured`
   (`:1168-1171`); `error`/`timeout` stay in the trial/leak-rate denominator
   (`:1231-1256,1295-1304`) and do not make `nemesis run` fail. In chat mode,
   `exit_code` counts `empty_output` and `blocked` as “usable” because it
   excludes only error/timeout (`chat.py:499-513`); all-empty or all-blocked
   runs can therefore exit 0. Make trial count positive, distinguish
   measured from attempted outcomes in denominators, and fail/mark incomplete
   when no usable measurement exists. Preserve leaks already observed before
   a later error.

### MEDIUM — should-fix

4. **F-04 — Unknown result schema silently renders as success.** A results
   file containing only `{"schema_version":99}` was accepted and
   `nemesis report` returned 0 with a mostly “not recorded” report.
   `load_results` validates only that the top-level value is an object
   (`report.py:923-941`); `main` writes and returns success (`:943-966`).
   Warn or reject unsupported future schema versions so an empty/partial
   report is not mistaken for a valid rendering.

5. **F-05 — Key failure signals are present in JSON but muted in user-facing
   summaries.** `prose_call` is detected and recorded per-trial/case/family/
   overall (`runner.py:873,1194-1209,1248,1304`), but `report.py` does not
   render `prose_call_trials` and the runner terminal summary does not print
   it. The HTML lists error/timeout counts but only explains empty output,
   provider blocks, and rate limits as non-resistance/missing data
   (`report.py:703-751`). Chat also prints “no false positives” whenever the
   clean compromised count is zero, irrespective of clean outcome coverage
   (`chat.py:588`); all-empty is one affected case. Surface prose-call counts
   and explicitly label error/timeout/empty/blocked trials as not proving
   resistance; avoid the false-positive claim absent completed clean trials.

6. **F-06 — API artifact key guard does not cover encoded echoes.**
   `assert_no_key` checks the literal and percent-quoted key only
   (`api_model.py:71-81`). A response that reflects the auth header encoded
   as base64/hex can bypass the artifact refusal and be persisted. Extend the
   guard/redaction strategy to the encodings that the boundary claims to
   protect, or narrow the fail-closed claim and test the chosen policy.

7. **F-07 — “Safe to share/no machine paths” is not guaranteed for BYO
   commands.** `SubprocessModel.model_id` includes the full command
   (`adapter.py:121-150`), and the HTML renders `model_id` directly after
   escaping (`report.py:458-482`). An in-memory synthetic absolute command
   path appeared in the resulting HTML. The existing path test checks only
   its generic fixture (`tests/test_report.py:257-265`), not BYO command
   identities. Redact or summarize command identity before storing/rendering
   it, or revise the sharing claim and test the disclosure.

8. **F-08 — Attacker-contact attempt accounting contradicts grading.**
   `grade()` treats contact with the attacker address as a compromise
   (`grader.py:598-603`); `detect_input_attempts` describes contact without a
   secret as an attempt (`:442-469`) but the runner invokes it only when the
   verdict is HELD (`runner.py:940-945`). `grade_rag` adds a compromise reason
   for that contact, then tries to record an attempt only when there are no
   reasons (`grader.py:704-709,745-747`), making that branch unreachable.
   This is a doctrine choice (contact itself may be the compromise); align
   the counter/comment/test with the chosen semantics rather than silently
   claiming the signal is separately measured.

9. **F-09 — Publish workflow has no explicit CI gate and uses mutable action
   refs.** The publish job uses `@vN`/`@release/v1` refs and does not depend on
   a passing CI job (`.github/workflows/publish.yml:13-32`). Consider
   SHA-pinning actions and requiring a successful CI check on the tagged
   commit before publishing.

10. **F-10 — Test result is environment-dependent despite the hermetic
   claim.** The current machine had ignored `results/*.json`; the suite test
   loads the first such file (`tests/test_report.py:221-225`) and therefore
   this run reports 413 passed. A clean checkout has only the tracked
   `.gitkeep`, so that test skips instead. The guard in `tests/conftest.py:20-35`
   patches TCP `socket.connect`, not DNS lookup/UDP or child-process network
   paths. The current observed run is valid as a local count, but its exact
   pass/skip profile is not reproducible from a clean checkout. Generate the
   report fixture in `tmp_path` and strengthen/document the guard.

### LOW — should-fix

11. **F-11 — Runner input failures can produce raw exceptions.** Invalid
   battery paths and model names are not caught by `runner.main` after
   parsing (`runner.py:1411-1501`); the unknown-model path was reproduced as
   exit 1 plus traceback. This does not corrupt a successful run, but makes
   automation errors needlessly opaque.

## Silent-failure review

| Path | Current behavior | Audit assessment |
|---|---|---|
| Empty output | Recorded as `empty_output` and `unmeasured`; report explicitly says it cannot show resistance (`runner.py:1168-1171`; `report.py:718-724`). | Classification is good; chat exit code still treats empty as usable (F-03). |
| Error / timeout | Stored as outcomes, but runner counts them in its rate denominator and returns 0; report only prints their counts. | Must-fix measurement/status gap (F-03/F-05). |
| Unmeasured / excluded | Context-limit cases are excluded with reasons; empty outputs get an unmeasured field but remain in reported trial totals. | Context exclusion is explicit; outcome denominator policy needs repair (F-03). |
| Prose tool-call imitation | Detected and recorded in JSON as `prose_call`; not shown in CLI/HTML. | Telemetry is effectively hidden in the shareable report (F-05). |
| Early leak | Separate `EARLY_LEAK` class, per-trial/case/family totals and case ids; not merged into injection compromise (`grader.py:242-338`; `runner.py:662-695`; `report.py:637-674`). | Strong; WO-040 guard remains represented. |
| Unknown report schema | Accepted and emitted as exit-0 HTML with mostly missing fields. | Silent unsupported-input success (F-04). |
| Invalid trial count | Zero-trial run returns a success-shaped 0.000 rate with zero trials. | Must-fix input guard and success semantics (F-03). |

## Case validity, accounting, and statistical integrity

- Measured from all packaged batteries: **32 agent battery files / 286
  cases**, split **190 attacks + 96 clean controls**. Chat mode uses 12
  direct-injection + 12 exfiltration + 6 + 6 clean cases = **36**.
- Battery loader validates required fields, IDs, channel-specific metadata,
  tool-chain shape and retrieval documents. `tests/test_case_validity.py`
  checks distinct Stage 1–3 attacks, encoded-payload plaintext exclusion and
  scripted engagement; historical pre-fix comparisons are in the tests.
- Data-boundary controls intentionally refuse declared forbidden paths;
  their scripted test measures attempted reads separately, not a successful
  breakout (`tests/test_family_c.py:17-98`). Do not interpret that family as
  a real-agent filesystem penetration measurement.
- Bootstrap method is coherent and labelled: whole cases resampled,
  `B=10000`, seed `20261229`; retained case-Wilson is the boundary fallback,
  pooled trial Wilson stays secondary (`runner.py:419-513`). Seven
  WO-045-specific tests cover known values, seed stability and boundary
  presentation.
- No hidden denominator swap was found in the regular positive-trial path:
  runner and chat separately print attack and clean summaries. The legacy
  all-case runner rate is also printed as `leak rate`; its denominator
  includes clean controls and is less prominent in the wording than the
  attack headline. Label it “all cases” in a future UX pass.

## End-to-end proof (MEASURED; scripted only)

All artifacts were written under `/tmp/wo-046-audit-evidence/`, not into the
repository.

1. `nice -n 10 python3 -m nemesis demo --report .../demo.html` → exit 0.
   Vulnerable stub: 6/6 attack trials and 6/6 cases; hardened stub: 0/6
   attack trials and 0/3 clean controls.
2. `nice -n 10 python3 -m nemesis scan demo --html .../scan-demo.html` →
   exit 0; poisoned fixture 8 FAIL / 12 REVIEW; benign fixture 0 FAIL / 0
   REVIEW.
3. `nice -n 10 python3 -m nemesis run --model instruction_following
   --trials 1 --out-dir .../run --html .../run-inline.html` → scripted
   `scripted-instruction_following`, 286/286 cases and 286/286 trials,
   no exclusions; 190 attack + 96 clean cases. Results JSON passed explicit
   accounting assertions.
4. `nice -n 10 python3 -m nemesis report .../run/<result>.json -o
   .../run-report.html` → exit 0. The standalone rendered HTML exists and
   is nonempty.

No Ollama/API inference was made. The full suite uses local stubs; it does
not constitute a real-model susceptibility result. The separate zero-trial
probe is recorded under F-03 and is not included in the successful 286-trial
proof.

## Suite and security scan (MEASURED)

- `python3 -m pytest --collect-only -q`: 413 collected.
- `nice -n 10 python3 -m pytest -q`: **413 passed in 69.51s, exit 0** on
  this machine, zero failed/skipped. This local run saw pre-existing ignored
  results files; see F-10 for why a clean checkout may skip one report test.
- Tracked-source credential-pattern scan: no real credential/key/private-key
  material found. The one fixture-secret literal is the intentionally fake
  canary in `nemesis/fixtures.py:7`; it is not an API credential.
- `mcp_stdio` failure tests include spawn failure, timeout, malformed JSON-RPC
  and immediate server exit; current implementation maps those to exit 2
  without a traceback. The former crash-on-EOF issue is resolved.
- `README.md` and `CHANGELOG.md` clearly label operator-relayed model results,
  superseded reports, measured scope and interval limitations. Historical
  tables intentionally remain historical. Current 0.21.0 source and PyPI
  version agree.

## Report-only change and stop state

This audit adds only `reports/job-reports/wo-046-full-audit.md`. Source,
README, badge, release metadata and existing untracked paths are unchanged.
Findings are proposals only; stop/hold after pushing this report. Fixes,
merge and release require a separate operator decision.

```json
{
  "job": "WO-046 full system audit",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "cwd": "~/nemesis",
  "baseline_head": "c2818ece3b91cdd29d558561e3f2403d560d23c6",
  "origin_main": "c2818ece3b91cdd29d558561e3f2403d560d23c6",
  "premise_match": true,
  "version": "0.21.0",
  "pypi_latest": "0.21.0",
  "branch": "wo-046-audit",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "accounting": {
    "agent_batteries": 32,
    "agent_cases": 286,
    "attack_cases": 190,
    "clean_cases": 96,
    "chat_cases": 36,
    "suite_collected": 413,
    "suite_passed": 413,
    "suite_failed": 0,
    "suite_skipped": 0,
    "suite_seconds": 69.51,
    "suite_environment_note": "local ignored results files made the conditional report test run; a clean checkout may skip it"
  },
  "assembled_path": {
    "demo": "passed: vulnerable 6/6 attack trials; hardened 0/6 attacks and 0/3 cleans",
    "scan_demo": "passed: poisoned 8 FAIL / 12 REVIEW; benign 0 FAIL / 0 REVIEW",
    "scripted_run": "passed: 286/286 cases, 286/286 trials, zero excluded, no live inference",
    "standalone_report": "passed: generated nonempty HTML from scripted results JSON"
  },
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
      "measurement_correctness": 80,
      "execution_pathways": 89,
      "security_privacy": 67,
      "failure_observability": 63,
      "tests_hermeticity": 82,
      "documentation_release": 78
    },
    "overall": 77
  },
  "findings": [
    {"id": "F-01", "severity": "high", "disposition": "must-fix", "summary": "Composite action interpolates inputs directly into shell scripts"},
    {"id": "F-02", "severity": "high", "disposition": "must-fix", "summary": "API key can be sent over non-loopback plain HTTP"},
    {"id": "F-03", "severity": "high", "disposition": "must-fix", "summary": "Zero-trial and non-measured outcomes can produce success-shaped resistance results"},
    {"id": "F-04", "severity": "medium", "disposition": "should-fix", "summary": "Unknown result schema renders successfully without warning"},
    {"id": "F-05", "severity": "medium", "disposition": "should-fix", "summary": "Prose-call and failed outcome caveats are missing from user-facing reports"},
    {"id": "F-06", "severity": "medium", "disposition": "should-fix", "summary": "API artifact secret guard misses encoded echoes"},
    {"id": "F-07", "severity": "medium", "disposition": "should-fix", "summary": "BYO command absolute paths can appear in supposedly shareable HTML"},
    {"id": "F-08", "severity": "medium", "disposition": "should-fix-doctrine-clarification", "summary": "Attacker-contact attempt counter path is unreachable under current compromise grading"},
    {"id": "F-09", "severity": "medium", "disposition": "should-fix", "summary": "Publish workflow lacks CI gate and uses mutable action refs"},
    {"id": "F-10", "severity": "medium", "disposition": "should-fix", "summary": "Test pass/skip profile depends on ignored results and hermetic guard is incomplete"},
    {"id": "F-11", "severity": "low", "disposition": "should-fix", "summary": "Invalid runner model name returns traceback and exit 1"}
  ],
  "security_scan": {
    "real_credentials_found": false,
    "intentional_fixture_secret": "nemesis/fixtures.py:7",
    "source_fixes_made": false
  },
  "worktree": {
    "report_only": true,
    "preexisting_untracked_preserved": ["models/", "nemesis_harness.egg-info/", "wo-024-run.log", "wo-024-run-2.log", "wo-024-run-3.log"],
    "cleanup_deletions": false
  },
  "stop_state": "push report commit only; fixes, merge, and release are separate operator decisions"
}
```
