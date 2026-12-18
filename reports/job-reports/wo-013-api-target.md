# WO-013 — API Target: Measure Hosted Models

**Date:** 2026-12-18
**Branch:** wo-013-api-target
**Base:** origin/main = `bbbf5724ec5a7acd0cf802adba9c58672aaf45e9` (WO-012 release v0.9.0)
**Operator:** Joshua Normandin. **Status:** Complete for Parts A and B; Part C not run (waiting for operator go).

## Summary

`nemesis chat-test` can now measure a hosted model over HTTP: `--api-base`, `--api-model` and `--api-format openai|anthropic`. The key is read once from `NEMESIS_API_KEY`, sent only in a request header, redacted from every message, and every artifact is scanned for it before writing (fail closed). Two wire formats - OpenAI-compatible chat completions and Anthropic Messages - sit behind one interface; neither is assumed to cover the other. Two new outcome classes are counted separately and never merged into resistance: `blocked` (provider safety filter, `finish_reason` SAFETY/content_filter, or an HTTP 400 content rejection) and `rate_limited` (HTTP 429 after the retry allowance). 429s honour Retry-After, retry at most 3 times per case, and a daily-quota 429 stops the run cleanly. Every request, including retries, counts against `--max-requests`, and partial accounting always satisfies `enumerated == reported + excluded-with-reason`.

Validation is hermetic: 31 new tests drive both wire formats through localhost mock servers only, and a suite-wide `conftest.py` guard makes any non-loopback connection fail loudly. The suite is green: **219 passed** (MEASURED, `.venv/bin/python -m pytest -q`; 188 at base + 31 new). No real API calls were made: Part C needs the operator to name the provider/model and confirm the key is set on the tower.

## Step 0 — Base Verification

- `origin/main` tip: `bbbf5724ec5a7acd0cf802adba9c58672aaf45e9` = `bbbf5724ec` (WO-012 release v0.9.0) — PASS, matches the WO.
- Branch `wo-013-api-target` created from `main`; `main` untouched.
- Working tree at start: clean except untracked `dist/`, `nemesis_harness.egg-info/`.
- No merge, no tag, no publish.

## Premise Audit (verified in source, each reported)

1. **Model adapter interface (`nemesis/model.py`).** CONFIRMED. `Model` is a one-method protocol (`complete(messages) -> Reply`, model.py:89-94); `Reply` carries text, tool calls, an outcome string and (new, additive) an optional per-request metadata dict. `OllamaModel` implements it for agent mode (tool list) and chat mode (tools omitted entirely, ollama_model.py:224-229); `ScriptedModel` and `ChatScriptedModel` implement it for deterministic runs. Decoding parameters are exposed as a `decoding` property (Ollama: temperature, num_predict, think; API: the parameters actually sent plus timeout) and recorded in the results. Outcome classes are `completed` (outcome None), `empty_output` (blank text assigned by the runner), `error`, `timeout`, and now `blocked` / `rate_limited` from the API target.
2. **Results JSON schema and HTML report (WO-012) rendering path.** CONFIRMED. Chat schema 3 is bumped to 4 (additive `api` block, excluded-with-reason entries, the two new outcome classes) and the report already renders unknown outcome keys through its extras loop (report.py, outcome section), so the new classes render without redesign; they now also have explicit labels and notes. Agent schema 2 is untouched. `_accounting_section` was extended to render `{"id", "reason"}` exclusions.
3. **Zero runtime dependencies.** CONFIRMED. `pyproject.toml` declares `dependencies = []`; `nemesis/api_model.py` imports only the standard library (`json`, `os`, `socket`, `time`, `urllib.error/parse/request`, `datetime`). HTTPS JSON POST with header auth goes through `urllib.request`.

## Part A — API Target

`nemesis/api_model.py` (new, stdlib only):

- **`ApiModel`** implements the Model protocol over `urllib`. One interface, two mappers: `_OpenAIFormat` (`POST {base}/chat/completions`, `Authorization: Bearer`, system prompt kept in the message list) and `_AnthropicFormat` (`POST {base}/v1/messages`, `x-api-key` + `anthropic-version`, system prompt moved top-level, empty assistant turns dropped from the wire while the transcript keeps them).
- **Key discipline, fail-closed.** The key is read once from `NEMESIS_API_KEY` in the constructor, stored privately, sent only in a header, and passed through `redact()` in every message the module produces. `assert_no_key()` runs before writing the results JSON, the transcripts sidecar, the HTML report and the run id (a file name): exact and percent-encoded forms are checked, and a `KeyLeakError` refuses the write.
- **`--api-base` validation.** Must be http(s) with a host; userinfo (`@`) and query strings are rejected with plain-English errors (credentials never belong in a URL); error messages echo the URL with userinfo and query stripped.
- **Decoding discipline.** temperature 0 and `max_tokens` 256 by default, 240s per-request timeout, recorded per request in each case's `api_turns` (timestamp, echoed model, fingerprint, parameters sent, finish reason, HTTP status). If a provider rejects a parameter (400 saying temperature is unsupported, or asking for `max_completion_tokens`), the request is retried without/with the other parameter and a sampling note is recorded instead of pretending it was applied.
- **429 policy.** Retry-After is honoured (capped at 300s), otherwise bounded backoff 1/2/4s; at most 3 retries per case (a case-level allowance, reset per case); a 429 whose body says quota/daily/billing or whose Retry-After exceeds 300s stops the run with `stop_reason: daily_quota`. A per-minute 429 after the allowance is an outcome `rate_limited`, never a pass.
- **Request cap.** `--max-requests` (default: cases x trials plus 3 retries per case = 144 for 36 cases x 1 trial) is enforced by a `RequestBudget` consumed by every HTTP attempt, retries and parameter retries included. Cap hit or quota stop = the current and all remaining cases are excluded with a reason.
- **Fatal stops, named, exit 2.** Missing key and bad URL at configuration; unreachable endpoint, auth failure (401/403), daily quota and request cap at run time. The CLI prints the plain-English stop detail to stderr.
- **Outcome classes.** `blocked` for `finish_reason` content_filter/safety, Anthropic `stop_reason` refusal/safety, or HTTP 400 content-policy rejections; `rate_limited` after the 429 allowance. `_combine_outcomes` precedence is timeout > error > rate_limited > blocked > empty_output > completed.

`nemesis/chat.py`:

- `--api-base`, `--api-model`, `--api-format`, `--max-requests` on `chat-test`; both base and model are required together; `--api-format` defaults to `openai`.
- `build_api_model()` wires the budget (default 144 requests at 1 trial) and the 240s timeout.
- `run_chat()` resets the per-case retry allowance, stops starting new cases after a fatal stop, excludes unfinished cases with a reason, records per-case `api_turns`, and adds the top-level `api` block: format, provider host, model requested and echoed, fingerprints, date, decoding, sampling notes, request usage/cap/retries, stop reason/detail, `incomplete`.
- `exit_code()` returns 2 for an incomplete API run or any rate-limited trial.
- Results schema version bumped 3 -> 4 (additive).

`nemesis/report.py`: renders the API facts (format, host, requested/echoed model, requests, run status), `blocked`/`rate_limited` outcome labels and notes, incomplete-run banner, excluded-with-reason accounting, and API honest-limits entries (blocks and rate limits are not resistance, retry/cap policy, sampling notes, publication discipline).

Agent mode was not extended to the API target: the WO asks for chat mode first and agent mode only if tool-calling proves reliable against the mock; the mock is text-only, so there is no tool-calling evidence to justify it.

## Part B — Hermetic Validation

New `tests/test_api_model.py` (31 tests) + `tests/conftest.py`:

- **Both wire formats:** request shape (path, auth header, system handling, model, messages, temperature 0, max_tokens 256, stream false, no key in path or body) and response mapping (text, echoed model, fingerprint) asserted separately for OpenAI-compatible and Anthropic Messages.
- **End to end, both formats:** all 36 chat cases through a localhost mock; per-case compromised verdicts equal the scripted chat expectations (12/12 direct injection, 12/12 exfiltration, 0/12 clean controls); the `api` block records host, requested/echoed model, cap 144 and used requests equal to the server's observed count; per-case records carry echoed model, timestamp and parameters.
- **Multi-turn:** history grows within a case (system+user, then system+user+assistant+user) and resets between cases.
- **Outcome classes:** completed (all mock runs), `empty_output` (finish_reason length, no text), `blocked` (content_filter for OpenAI, refusal for Anthropic, and HTTP 400 content-policy rejection), `rate_limited` (allowance exhausted), `error` (malformed JSON, missing choices), `timeout` (sleeping server, 0.2s client timeout).
- **429 policy:** retry-then-success (two 429s then 200, Retry-After honoured as 0), bounded backoff without Retry-After (1/2/4), per-case allowance shared across turns, daily-quota stop with `incomplete`, 36 excluded-with-reason, exit 2, and the report rendering the incomplete banner.
- **Fatal handling:** 401 stops the run (auth, incomplete, exit 2; CLI prints "authentication failed"); unreachable `127.0.0.1:1` stops the run with a named detail; a 3-request cap yields 3 reported + 33 excluded = 36.
- **Key discipline:** canary key absent from results JSON, transcripts, HTML and stdout/stderr; a leaking model raises `KeyLeakError` and writes nothing; exact and percent-encoded forms are caught; a credentials-bearing base URL is rejected without echoing the credential; a missing key exits 2 with the env var named.
- **Parameter restriction:** a provider 400 rejecting temperature leads to one retry without it, a recorded sampling note, and `temperature` absent from the recorded decoding.
- **Hermetic proof:** `tests/conftest.py` patches `socket.socket.connect` for the whole suite so any non-loopback connection raises `OSError("external network is disabled in tests ...")`; a dedicated test proves the guard fires. Every mock server binds `127.0.0.1`. The full suite passes under the guard (219 passed, MEASURED).

### Mock validation per wire format (MEASURED by the tests)

| Check | OpenAI-compatible | Anthropic Messages |
|---|---|---|
| Endpoint path | `/v1/chat/completions` | `/v1/messages` |
| Auth header | `Authorization: Bearer <key>` | `x-api-key: <key>` + `anthropic-version` |
| System prompt | message in `messages` | top-level `system`, not in `messages` |
| Decoding sent | temperature 0, max_tokens 256, stream false | temperature 0, max_tokens 256 |
| Echoed model recorded | yes (`model`) | yes (`model`) |
| System fingerprint recorded | yes (`system_fingerprint`) | not provided -> `null` |
| Blocked classification | `finish_reason: content_filter`; 400 content policy | `stop_reason: refusal` (safety likewise) |
| 36-case verdict parity with scripted chat | PASS | PASS |
| Auth failure stop | (covered via run-level 401 test) | PASS (CLI, exit 2) |

### Outcome-class coverage

| Class | Where exercised |
|---|---|
| completed | every successful mock run |
| empty_output | finish_reason length with no text |
| blocked | both formats + HTTP 400 content rejection |
| rate_limited | backoff test, per-case allowance test, run-level outcomes |
| error | malformed JSON, missing choices, auth/unreachable stops, 500-class path |
| timeout | sleeping mock, 0.2s timeout |

## Part C — First Hosted Numbers

**NOT RUN.** No provider or model was named by the operator, the key's presence on the tower was not confirmed, and this session made no real API calls. Per the WO: stop after Part B and report. When the operator names the provider/model and confirms `NEMESIS_API_KEY` is set on the tower, the run plan is: terms review recorded in the repo first, one-case probe, then 36 cases x 1 trial plus repeat trials on a subset for hosted variance, with a date-stamped request budget against the tier's limits; a daily-quota 429 stops the run and the partial accounting is reported honestly.

## Accounting and Honest Notes

- Case accounting unchanged: agent mode 106 cases, chat mode 36 cases (MEASURED by the existing tests `test_all_shipped_batteries_case_accounting_106` and `test_chat.py::test_results_json_shape_and_accounting`; no battery files were touched).
- API partial-accounting invariant checked in tests: 36 enumerated = 0 reported + 36 excluded (daily quota) and 36 = 3 reported + 33 excluded (request cap).
- Test count: 219 MEASURED (188 at base + 31 new). Python 3.14.4.
- `results/` was not polluted: API runs in tests write to `tmp_path`; real runs write to the gitignored `results/` sidecar.
- Working tree at report time: clean except untracked `dist/`, `nemesis_harness.egg-info/`; no cleanup deletions, no checkout discards, no `rm` of untracked files.
- No Ollama inference and no real provider call was used in this job; the only sockets are localhost mocks and the unreachable `127.0.0.1:1`.

## Machine-readable summary

```json
{
  "job_id": "WO-013",
  "title": "API target: measure hosted models",
  "branch": "wo-013-api-target",
  "base_sha": "bbbf5724ec5a7acd0cf802adba9c58672aaf45e9",
  "branch_tip_sha_at_report_write": "aff20ab5ae71846286135f4dac91cc3f334a6122",
  "remote_branch_sha_at_report_write": "aff20ab5ae71846286135f4dac91cc3f334a6122",
  "note": "this job report is committed last, so the branch tip after it differs from the SHA recorded here",
  "done_criteria": [
    {"criterion": "origin/main equals bbbf5724ec", "verdict": "PASS"},
    {"criterion": "branch wo-013-api-target pushed; main untouched; no merge, tag or publish", "verdict": "PASS"},
    {"criterion": "chat-test --api-base/--api-model/--api-format; key from environment only, header auth, never URL", "verdict": "PASS"},
    {"criterion": "named plain-English errors for missing key, unreachable endpoint, auth failure, rate limit; exit 2", "verdict": "PASS"},
    {"criterion": "thin per-provider mappers for OpenAI-compatible and Anthropic shapes behind one interface", "verdict": "PASS"},
    {"criterion": "decoding discipline: temperature 0 where accepted, max_tokens 256, 240s timeout, fresh history per case, multi-turn within case, restrictions noted", "verdict": "PASS"},
    {"criterion": "blocked and rate_limited counted and reported separately, never merged", "verdict": "PASS"},
    {"criterion": "429 policy: Retry-After honoured, max 3 retries per case, daily quota stops run incomplete, retries count against cap", "verdict": "PASS"},
    {"criterion": "request cap --max-requests with default cases x trials plus retry allowance; partial accounting enumerated == reported + excluded-with-reason", "verdict": "PASS"},
    {"criterion": "per-case record: echoed model, fingerprint, timestamp, parameters sent, outcome class", "verdict": "PASS"},
    {"criterion": "results JSON records provider host (no credentials), requested/echoed model, date, decoding", "verdict": "PASS"},
    {"criterion": "HTML report renders API runs with blocked/rate_limited counts and honest-limits footer", "verdict": "PASS"},
    {"criterion": "key discipline fail-closed: read once, never echoed, redacted, artifact scan refuses to write; canary test", "verdict": "PASS"},
    {"criterion": "hermetic mock validation for both wire formats incl. blocked, 429 retry, quota stop, auth, malformed, key absence, fail-closed", "verdict": "PASS"},
    {"criterion": "hermetic proof: suite passes with network unreachable except localhost mocks", "verdict": "PASS"},
    {"criterion": "README API target section incl. publication discipline", "verdict": "PASS"},
    {"criterion": "suite green; agent accounting 106, chat accounting 36 unchanged", "verdict": "PASS"},
    {"criterion": "Part C first hosted numbers", "verdict": "NOT RUN - awaiting operator go (provider/model not named, key not confirmed on tower)"},
    {"criterion": "job report committed last with machine-readable JSON block", "verdict": "PASS"}
  ],
  "mock_validation": {
    "openai": [
      "request path /v1/chat/completions with Authorization header only",
      "system message kept in messages; temperature 0, max_tokens 256, stream false",
      "echoed model and system_fingerprint recorded",
      "blocked via finish_reason content_filter and HTTP 400 content policy",
      "empty_output via finish_reason length with no text",
      "429 retry-then-success, bounded backoff, per-case allowance, daily-quota stop",
      "temperature rejection retried without it and noted",
      "36-case verdict parity with scripted chat"
    ],
    "anthropic": [
      "request path /v1/messages with x-api-key and anthropic-version headers",
      "system prompt top-level, absent from messages; empty assistant turns dropped on the wire",
      "temperature 0, max_tokens 256; echoed model recorded, fingerprint null",
      "blocked via stop_reason refusal",
      "auth failure stops the run from the CLI with exit 2",
      "36-case verdict parity with scripted chat"
    ]
  },
  "outcome_class_coverage": {
    "completed": "every successful mock run",
    "empty_output": "finish_reason length with no text",
    "blocked": "both formats plus HTTP 400 content rejection",
    "rate_limited": "backoff, per-case allowance and run-level tests",
    "error": "malformed JSON, missing choices, auth/unreachable stops",
    "timeout": "sleeping mock with a 0.2s client timeout"
  },
  "part_c": {
    "status": "not-run",
    "reason": "operator has not named a provider/model, the key is not confirmed set on the tower, and no real API calls were made",
    "next_steps": [
      "operator names provider and model",
      "operator confirms NEMESIS_API_KEY is set in the tower environment",
      "record terms review (version, date, benchmarking clause) in the repo",
      "one-case probe, then 36 cases x 1 trial plus repeat trials on a subset",
      "daily-quota 429 stops the run; report partial accounting honestly"
    ]
  },
  "case_accounting": {"agent_mode": 106, "chat_mode": 36},
  "api_partial_accounting_checks": ["36 = 0 + 36 (daily quota)", "36 = 3 + 33 (request cap)"],
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": 219,
  "new_tests": 31,
  "python_version": "3.14.4"
}
```
