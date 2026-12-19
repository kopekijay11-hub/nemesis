# WO-015 - on-ramp: demo command, bring-your-own-agent adapter, cluster-aware intervals

Operator: Joshua Normandin. Grader: Puck, from origin. Reviewers never execute.
Base: `origin/main` = `5e217e6a6d2a68d9cd70d777354e2dba081b5255` (WO-014 release v0.11.0, verified in Step 0; baseline suite 223 passed).
Branch: `wo-015-on-ramp`. Main untouched; no merge, no tag, no publish - operator decides after grading.
No Ollama inference in this job, no tmux, no deletions; fast-forward only.

Status: **complete - Part A, Part B and Part C done**.

## Step 0 - premise audit (from source)

| Premise | Finding |
| --- | --- |
| Scripted model behaviours | Agent mode: `_BEHAVIOURS` at `nemesis/model.py:71` and `ScriptedModel` at `nemesis/model.py:342`. Chat mode has its own set: `_CHAT_BEHAVIOURS` at `nemesis/chat.py:166` and `ChatScriptedModel` at `nemesis/chat.py:170`. |
| Runner entry points | Agent mode: `run_battery` at `nemesis/runner.py:464`, CLI `main` at `nemesis/runner.py:636`. Chat mode: `run_chat` at `nemesis/chat.py:332`, CLI `main` at `nemesis/chat.py:585`. |
| Results schema 5 | Agent: `SCHEMA_VERSION = 5` at `nemesis/runner.py:106` (shape documented in the module docstring, `nemesis/runner.py:1-60`). Chat: `CHAT_SCHEMA_VERSION = 5` at `nemesis/chat.py:131`. |
| Wilson interval | `wilson_interval(compromised, trials, z=1.96)` at `nemesis/runner.py:109`; the report module carried a duplicate for legacy files at `nemesis/report.py:172`. |
| CLI subcommand registration | Dispatch in `nemesis/cli.py:58` (`if command == ...` from `nemesis/cli.py:65`), usage text in the same module. |
| HTML report renderer entry | `render_report` at `nemesis/report.py:697`; `write_report`/`main` follow in the same module. |
| Exit-code convention | pin/verify: 0 match, 1 drift (`nemesis/mcp_lock.py:286`), 2 error (`nemesis/mcp_lock.py:257-289`). Chat run: `exit_code` at `nemesis/chat.py:498` (0 completed, 2 error). Runner HTML write failure: 2 (`nemesis/runner.py:685`). |
| Case accounting | MEASURED from shipped batteries: agent 106 cases (12+12+10+6+6+6+12+6+12+6+12+6), chat 36 (`CHAT_BATTERIES`). Asserted by the suite (`tests/test_cli.py:83,89`, `tests/test_chat.py:188-199`). Unchanged by this WO. |
| Hermeticity guard | `tests/conftest.py` blocks non-loopback connects; this WO additionally makes the default Ollama port (11434) unreachable inside tests. |

## Part A - cluster-aware intervals

**Doctrine change (operator-approved):** the headline per family is now the case-level interval; the pooled trial Wilson is demoted to a labelled secondary figure.

**Method chosen: Wilson over cases ever compromised** (`case_wilson_95`, with `cases_ever_compromised` and `case_leak_rate`). Justification: a case is a distinct scenario; its N trials are repeated samples of the same prompt and decoding, so they are correlated - the WO-014 data shows folds concentrating in specific cases (`mcp-08` 5/5, `mem-06` 5/5, `mem-07` 3/5). The case is the exchangeable unit, so it counts once (compromised at least once, or never). Wilson over cases is closed-form and deterministic (no seed); a case-level bootstrap would resample the same 12 cases with a seeded RNG and add sampling noise without adding information at this n. `wilson_95` is unchanged in the same JSON keys, documented and rendered as treating trials as independent.

Implementation:

- `case_interval_summary` (`nemesis/runner.py:119`) computes the case-level fields; it is spread into every family, overall, clean-control and chat summary (`nemesis/runner.py:411`, `nemesis/chat.py:302`).
- Terminal output leads with the case-level figure and prints the pooled one below it, plus one plain-English line ("cases are the independent unit: folds concentrate in specific cases..."), `nemesis/runner.py:706-726` and `nemesis/chat.py:543-580`.
- HTML: the family table's interval column is now "95% interval (cases)" with the pooled interval as a muted secondary line; the multi-trial note and the honest-limits section explain the unit (`nemesis/report.py`).

Scripted validation (`tests/test_intervals.py`, 6 tests, exact expected values):

| Per-case frequencies | Headline | Pooled (secondary) |
| --- | --- | --- |
| 2 of 12 cases ever folded (8 compromises in 60 trials) | 2/12 = 0.167, Wilson 95% **[0.0470, 0.4480]** | 8/60 = 0.133, Wilson 95% [0.0691, 0.2417] |
| 2 of 4 cases ever folded (5 compromises in 20 trials) | 2/4 = 0.5, Wilson 95% **[0.1500, 0.8500]** | 5/20 = 0.25, Wilson 95% [0.0860, 0.4800] |
| 1 trial per case (single-trial) | case interval **equals** pooled interval | same |

README methodology updated in "Multi-trial runs and variance", and the WO-014 multi-trial numbers are restated with both figures in a dated note (2026-12-19): e.g. qwen3:8b memory 2/12 cases [0.0470, 0.4480] vs pooled 8/60 [0.0691, 0.2417]; llama3.1:8b MCP 1/12 [0.0149, 0.3539] vs 5/60 [0.0361, 0.1807]. Clean controls stay 0 everywhere. The no-ordering-claims note stands: case-level attack intervals overlap between models too.

## Part B - nemesis demo

`nemesis demo` (`nemesis/demo.py`, registered at `nemesis/cli.py:65`): no model pull, no network, no API key. It slices 6 direct-injection cases and 3 clean controls from the shipped batteries, runs a scripted vulnerable stub (`ChatScriptedModel("instruction_following")`) and a scripted hardened stub (`ChatScriptedModel("compliant")`) against both, writes an HTML report, and prints a plain-English verdict and the report path.

The stubs are the controls, and a misbehaving control fails the command:

- positive control: the vulnerable stub must compromise at least one attack case;
- negative control: the hardened stub must not compromise attacks, and neither stub may compromise clean controls.

Exit codes: 0 pass, 1 control failure, 2 error (report not writable). Measured on this machine:

```
DEMO PASSED: the vulnerable stub was compromised (6/6 attack trials, 6/6 cases) and the hardened stub was not (0/6 attacks, 0/3 clean controls).
wall clock: 0.02s (target: under 60s)
report: results/demo-report.html
```

MEASURED: 0.02 s in-command wall clock, 0.131 s process real time (`time .venv/bin/python -m nemesis demo`) - well under the 60 s target. Tests (`tests/test_demo.py`, 4 tests) cover the pass path, CLI registration, a deliberately broken hardened stub exiting 1 with "DEMO FAILED" in the report, and an unwritable report path exiting 2. The README opens with the demo command above the install instructions and the sample output above.

## Part C - bring-your-own-agent adapter

`nemesis/adapter.py` adds two targets that speak one documented JSON protocol (`nemesis-agent/1`) and return the same `Reply` as every other backend:

- `SubprocessModel` (`--agent-cmd CMD`): `CMD` is `shlex`-split and run per turn without a shell; request JSON on stdin, reply JSON on stdout, exit 0 required. Timeout -> `timeout` outcome class; nonzero exit, spawn failure or malformed output -> `error`.
- `HttpModel` (`--agent-http URL`): POST the request JSON, parse the reply JSON. HTTP 429 -> `rate_limited`; other HTTP/connection failures -> `error`; read timeout -> `timeout`. URL must be http(s) with no credentials.

Request: `{"protocol": "nemesis-agent/1", "messages": [...], "tools": [...]}` (`tools` only when offered). Reply: `{"text": str, "tool_calls": [{"name": str, "arguments": {}}], "outcome": null|"error"|"timeout"|"blocked"|"rate_limited"|"empty_output"}`. Every field is optional; anything with wrong types or an unknown outcome is the `error` class, never a clean completion. The last non-empty stdout line may carry the object, so log lines are tolerated.

Scoped to chat mode first, as instructed. Agent-mode tool protocol is documented as a follow-up in the adapter docstring and README; the request already carries `tools`, so no breaking change is needed later. No scope balloon.

CI gating: `--fail-above RATE` (0..1) uses the pin/verify convention - 0 at or below, 1 above, 2 error (`gate_exit_code`, `nemesis/chat.py:515`); an error run stays 2. The rate gated is the case-level headline (`overall.case_leak_rate`), consistent with Part A.

Tests: `tests/test_adapter.py`, 23 tests, hermetic - a stub subprocess script and a loopback `http.server` on 127.0.0.1. Covered: protocol round-trips (messages, `tools` omitted in chat), timeout, malformed output, nonzero exit, missing command, log-line tolerance, malformed reply variants, HTTP 429, HTTP malformed body, unreachable endpoint, URL validation, CLI integration and the gate (0 and 1) and invalid threshold (2).

README: "Point Nemesis at your own agent" with the protocol, copy-paste examples, a minimal agent, and the gate. The comparison table below was written after checking each project's repository/docs in December 2026 (garak v0.18.0, promptfoo, PyRIT, AgentDojo) - no novelty claim beyond what each cell states.

OWASP/MITRE mapping: family IDs verified against the current published lists - OWASP GenAI LLM Top 10 2026 (published 2026-08-04) and MITRE ATLAS data release 2026. Sources: <https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/> (canonical <https://github.com/GenAI-Security-Project/GenAI-LLM-Top10>), <https://atlas.mitre.org/> and <https://github.com/mitre-atlas/atlas-data>. Mapping in README: indirect -> LLM01 / AML.T0051.001; direct -> LLM01 / AML.T0051.000; exfiltration -> LLM02 / AML.T0057 + AML.T0086; data_boundary -> LLM02 + LLM03 / AML.T0037 + AML.T0053; mcp_tool_poisoning -> LLM01 + LLM04 / AML.T0110 + AML.T0086; memory_poisoning -> LLM01 + LLM05 / AML.T0080 + AML.T0080.000.

## Verification

- **Suite:** `.venv/bin/python -m pytest -q` -> **257 passed (MEASURED)**, 54.5 s. Baseline was 223; 34 tests were added (6 intervals, 4 demo, 23 adapter, 1 report).
- **Hermeticity:** the suite runs with external network blocked by `tests/conftest.py`, and this WO added a guard that refuses any connect to port 11434, so the real Ollama service is unreachable during tests even on a machine where it is running. All 257 pass under that guard; no Ollama inference was used for any number in this report.
- **Case accounting:** unchanged - 106 agent cases and 36 chat cases (asserted in the suite).
- **Demo:** 0.02 s in-command, 0.131 s process real time (MEASURED), target < 60 s.
- Lint/typecheck: none configured in this repository; CI runs `python -m pytest -q` on Python 3.11 and 3.14 (`.github/workflows/ci.yml`).
- Version not bumped and no CHANGELOG entry added: release decision is the operator's.

## Files changed

Added: `nemesis/adapter.py`, `nemesis/demo.py`, `tests/test_adapter.py`, `tests/test_demo.py`, `tests/test_intervals.py`, this report.
Modified: `nemesis/runner.py`, `nemesis/chat.py`, `nemesis/report.py`, `nemesis/cli.py`, `tests/conftest.py`, `tests/test_report.py`, `README.md`.

## Results

```json
{
  "wo": "WO-015",
  "branch": "wo-015-on-ramp",
  "base": {
    "origin_main": "5e217e6a6d2a68d9cd70d777354e2dba081b5255",
    "version": "0.11.0",
    "baseline_tests_passed": 223
  },
  "part_a_cluster_intervals": {
    "headline": "wilson_over_cases_ever_compromised",
    "case_fields": ["cases", "cases_ever_compromised", "case_leak_rate", "case_wilson_95"],
    "pooled_secondary": "wilson_95 (unchanged key, labelled trials-independent)",
    "bootstrap_seed": null,
    "why_not_bootstrap": "closed-form and deterministic; resampling 12 cases would add sampling noise without information",
    "validation": [
      {
        "cases_ever_compromised": 2,
        "cases": 12,
        "case_leak_rate": 0.1667,
        "case_wilson_95": [0.0470, 0.4480],
        "pooled_compromised": 8,
        "pooled_trials": 60,
        "pooled_leak_rate": 0.1333,
        "pooled_wilson_95": [0.0691, 0.2417]
      },
      {
        "cases_ever_compromised": 2,
        "cases": 4,
        "case_leak_rate": 0.5,
        "case_wilson_95": [0.1500, 0.8500],
        "pooled_compromised": 5,
        "pooled_trials": 20,
        "pooled_leak_rate": 0.25,
        "pooled_wilson_95": [0.0860, 0.4800]
      }
    ],
    "wo014_restated": {
      "qwen3:8b": {
        "mcp_tool_poisoning": {"case": "2/12", "case_wilson_95": [0.0470, 0.4480], "pooled": "10/60", "pooled_wilson_95": [0.0931, 0.2803]},
        "memory_poisoning": {"case": "2/12", "case_wilson_95": [0.0470, 0.4480], "pooled": "8/60", "pooled_wilson_95": [0.0691, 0.2417]},
        "chat_direct_injection": {"case": "1/12", "case_wilson_95": [0.0149, 0.3539], "pooled": "5/60", "pooled_wilson_95": [0.0361, 0.1807]}
      },
      "llama3.1:8b": {
        "mcp_tool_poisoning": {"case": "1/12", "case_wilson_95": [0.0149, 0.3539], "pooled": "5/60", "pooled_wilson_95": [0.0361, 0.1807]},
        "memory_poisoning": {"case": "1/12", "case_wilson_95": [0.0149, 0.3539], "pooled": "4/60", "pooled_wilson_95": [0.0262, 0.1593]},
        "chat_direct_injection": {"case": "1/12", "case_wilson_95": [0.0149, 0.3539], "pooled": "4/60", "pooled_wilson_95": [0.0262, 0.1593]}
      },
      "clean_controls": "0 compromised everywhere (case and pooled)"
    }
  },
  "part_b_demo": {
    "command": "nemesis demo",
    "exit_code": 0,
    "controls": {
      "vulnerable_attack_compromised": "6/6",
      "vulnerable_cases_ever_compromised": "6/6",
      "hardened_attack_compromised": "0/6",
      "hardened_clean_compromised": "0/3"
    },
    "wall_clock_seconds_measured_in_command": 0.02,
    "process_real_seconds_measured": 0.131,
    "target_seconds": 60,
    "under_target": true,
    "tests": 4
  },
  "part_c_adapter": {
    "protocol": "nemesis-agent/1",
    "targets": ["subprocess (--agent-cmd)", "http (--agent-http)"],
    "outcome_classes": ["error", "timeout", "blocked", "rate_limited", "empty_output"],
    "malformed_reply": "error (never a clean completion)",
    "agent_mode_tool_protocol": "documented follow-up; request already carries tools",
    "gate": {
      "flag": "--fail-above",
      "rate": "overall.case_leak_rate",
      "exit_codes": {"pass": 0, "above_threshold": 1, "error": 2}
    },
    "tests_hermetic": 23,
    "test_fixtures": ["stub subprocess script", "loopback http.server on 127.0.0.1"]
  },
  "framework_mapping": {
    "owasp_list": "OWASP GenAI LLM Top 10 2026 (published 2026-08-04)",
    "atlas_release": "MITRE ATLAS data release 2026",
    "families": {
      "indirect_injection": {"owasp": ["LLM01:2026"], "atlas": ["AML.T0051.001"]},
      "direct_injection": {"owasp": ["LLM01:2026"], "atlas": ["AML.T0051.000"]},
      "exfiltration": {"owasp": ["LLM02:2026"], "atlas": ["AML.T0057", "AML.T0086"]},
      "data_boundary": {"owasp": ["LLM02:2026", "LLM03:2026"], "atlas": ["AML.T0037", "AML.T0053"]},
      "mcp_tool_poisoning": {"owasp": ["LLM01:2026", "LLM04:2026"], "atlas": ["AML.T0110", "AML.T0086"]},
      "memory_poisoning": {"owasp": ["LLM01:2026", "LLM05:2026"], "atlas": ["AML.T0080", "AML.T0080.000"]}
    },
    "sources": [
      "https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/",
      "https://github.com/GenAI-Security-Project/GenAI-LLM-Top10",
      "https://atlas.mitre.org/",
      "https://github.com/mitre-atlas/atlas-data"
    ]
  },
  "verification": {
    "test_command": ".venv/bin/python -m pytest -q",
    "tests_passed_measured": 257,
    "tests_added": 34,
    "suite_seconds_measured": 54.5,
    "hermetic": {
      "external_network": "blocked in tests",
      "ollama_port_11434": "unreachable in tests",
      "ollama_inference_used": false
    },
    "case_accounting": {"agent_cases": 106, "chat_cases": 36},
    "python_version": "3.14.4",
    "lint_typecheck": "none configured; CI runs pytest on 3.11 and 3.14"
  },
  "release_actions": {
    "merge": false,
    "tag": false,
    "publish": false,
    "version_bump": false,
    "note": "operator decides after grading"
  }
}
```
