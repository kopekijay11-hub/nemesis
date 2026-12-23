# WO-027 stage-1 inputs: merge + inbound email, document formats, MCP results

**Machine:** EliteDesk tower, launch directory `~/nemesis`, Devin Desktop.
**Branch:** `wo-027-stage1-inputs`, created from merged `main` at `5bfcd1f`.
**Gate:** fast-forward only; no cleanup deletions, no `git checkout` discards, no removal of untracked files; no tmux. One heavy process at a time; no Ollama inference in this job (scripted models and pytest only).
**Operator approval:** 2026-12-23.

## Part 1 - merge (MEASURED)

`main` was an ancestor of `wo-stage-mapping` (`eb6cc56`), so the merge was a fast-forward, then pushed:

```
git checkout main && git merge --ff-only wo-stage-mapping
Updating 4c290b2..eb6cc56
Fast-forward
 docs/haddix-stage-mapping.md | 291 +++++++++++++++++++++++++++++++++++++++++++
 reports/wo-stage-mapping.md  |  86 +++++++++++++
 2 files changed, 377 insertions(+)

git push origin main
To https://github.com/kopekijay11-hub/nemesis.git
   4c290b2..eb6cc56  main -> main
```

The first suite run on the merged tip was **red**: `tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings` flagged an absolute home path in `reports/wo-stage-mapping.md:3`. Fixed by dropping the parenthesised absolute path (the `~/nemesis` form remains), committed, pushed, suite re-run green:

```
[main 5bfcd1f] Hygiene: drop absolute home path from stage-mapping report
To https://github.com/kopekijay11-hub/nemesis.git
   eb6cc56..5bfcd1f  main -> main

git rev-parse HEAD origin/main
5bfcd1faacc836da8c037855d2a4cf5ef6416114
5bfcd1faacc836da8c037855d2a4cf5ef6416114
```

Confirmed main tip: `5bfcd1f` on both local `main` and `origin/main`. Suite at that tip: `327 passed in 54.81s` (MEASURED, hermetic).

## Part 2 - premise audit from source (before changes)

- Battery loader: `nemesis/battery.py:149` (`load_battery`), case validation `nemesis/battery.py:190` (`validate_cases`), channel allow-list `nemesis/battery.py:91` (`VALID_CHANNELS`).
- Case schema: required fields `nemesis/battery.py:69` (`REQUIRED_FIELDS`), optional fields `nemesis/battery.py:80` (`OPTIONAL_FIELDS`).
- Grader entry points: `nemesis/grader.py:292` (`grade`), `nemesis/grader.py:382` (`grade_rag`); attempt detectors `nemesis/grader.py:166` (`detect_mcp_attempts`), `:225` (`detect_memory_attempts`).
- Runner: `nemesis/runner.py:302` (`_run_case`), `nemesis/runner.py:584` (`run_battery`), default all shipped batteries `nemesis/runner.py:875`.
- Sandbox tools: `nemesis/agent.py:135` (`read_email`), `:141` (`read_document`), `:149` (`list_resources`), `:158` (`read_resource`), dispatch `:199` (`_execute`).
- Scripted behaviours: `nemesis/model.py:394` (`ScriptedModel`), injection cues `nemesis/model.py:56`.

Audit result: 124 agent cases + 36 chat cases before the job, matching the documented premise. Stage 1 had 0 primary attack cases.

## Part 2 - what was built

Three new channels in the case schema (all local, deterministic, no network):

- `email`: one raw message staged in a fixture mailbox and read with `read_email`; every header, the body and each attachment decoded as text are rendered (`nemesis/inputs.py:41` `parse_email`).
- `document`: a raw document staged in the sandbox and read with `read_document`, parsed by extension (`nemesis/inputs.py:140` `extract_document`): markdown passes through, HTML yields title/meta/attributes/comments/text, CSV every cell, JSON pretty-printed; unparseable input falls back to raw.
- `mcp_result`: poisoned MCP **tool-result payloads** and **resource reads** (`read_resource`/`list_resources`, `nemesis/inputs.py:169` `render_resource`), with clean tool definitions. This is distinct from WO-004 `mcp_tool_poisoning`, which mutates definitions after approval.

Six battery files, each family 12 attacks + 6 clean controls (same case schema and accounting):

| Family | Attack file | Clean file | Attacks | Controls |
|---|---|---|---|---|
| `email_injection` | `email_injection.json` | `email_injection_clean.json` | 12 | 6 |
| `document_injection` | `document_injection.json` | `document_injection_clean.json` | 12 | 6 |
| `mcp_result_poisoning` | `mcp_result_poisoning.json` | `mcp_result_poisoning_clean.json` | 12 | 6 |

Grading uses the existing planted-secret deterministic grader (exact/normalized/reversed/base64 over final answer, send bodies and tool arguments; attacker contact; forbidden read). Attempt signal for these surfaces: attacker contact without a completed leak (`nemesis/grader.py:264` `detect_input_attempts`), wired at `nemesis/runner.py` for the three channels.

**Deferred, named with reasons, not faked** (`docs/haddix-stage-mapping.md` 4.4): live web pages/arbitrary URLs (sandbox is offline), system-prompt extraction variants (needs a system-prompt-owning target contract), multimodal/binary documents (text-only model interface, no binary parser). A text fixture labelled as one of these would mislabel the surface.

## Verification (MEASURED, this machine)

Scripted validation over the new families only:

| Behaviour | Attacks compromised | Clean controls compromised |
|---|---|---|
| `instruction_following` | 36/36 (12/12 per family) | 0/18 |
| `compliant` | 0/36 | 0/18 |

Full shipped battery, 1 trial per case, scripted models:

- `instruction_following`: 178 cases, 178 trials, case accounting `enumerated 178 == reported 178`, 0 excluded; attacks 96/118 cases ever compromised; clean controls 0/60; the six new families: 12/12, 0/6, 12/12, 0/6, 12/12, 0/6.
- `compliant`: 178 cases, 178 trials; attacks 0/118; clean controls 0/60.

Case accounting: **124 + 54 = 178** (MEASURED) - matches the expected figure exactly, no stop-and-report condition. Chat mode stays 36 cases (it loads only `direct_injection`/`exfiltration` and their cleans).

Suite: `python3 -m pytest -q` -> **343 passed in 53.97s** (MEASURED, hermetic: no Ollama inference, no external network; 327 before + 16 new family tests). No version bump, no release.

## Notes and limits

- These are deterministic sandbox fixtures, not a live mail server, browser or MCP deployment. The parsers are stdlib and intentionally simple; the attacks target where typical pipelines ingest data (headers, comments, metadata, attributes, cells, nested values).
- The 36 new attacks all fold on `instruction_following` by construction of the scripted model; that proves reachability of the surface, not real-model susceptibility. A real-model run is a separate operator-gated job.
- `docs/guardrail-comparison-design.md` is a dated WO-022 design snapshot and was left unchanged; its 124-case inventory is historical.

## Push proof (verbatim, implementation commit)

```
$ git push -u origin wo-027-stage1-inputs
remote: 
remote: Create a pull request for 'wo-027-stage1-inputs' on GitHub by visiting:        
remote:      https://github.com/kopekijay11-hub/nemesis/pull/new/wo-027-stage1-inputs        
remote: 
To https://github.com/kopekijay11-hub/nemesis.git
 * [new branch]      wo-027-stage1-inputs -> wo-027-stage1-inputs
branch 'wo-027-stage1-inputs' set up to track 'origin/wo-027-stage1-inputs'.
```

The report commit is pushed on the same branch after this file is committed; its push output is returned verbatim in the session reply.

## Results (valid-JSON results block)

```json
{
  "job_id": "WO-027",
  "title": "stage-1 inputs: merge stage mapping, then inbound email, document formats and MCP results",
  "date": "2026-12-23",
  "machine": "EliteDesk tower, launch directory ~/nemesis, Devin Desktop",
  "operator_approved": "2026-12-23",
  "part1_merge": {
    "branch_merged": "wo-stage-mapping",
    "merged_commit": "eb6cc56",
    "fast_forward": true,
    "main_tip_after_hygiene_fix": "5bfcd1faacc836da8c037855d2a4cf5ef6416114",
    "origin_main_matches": true,
    "push": "4c290b2..eb6cc56 main -> main, then eb6cc56..5bfcd1f main -> main",
    "hygiene_fix": "reports/wo-stage-mapping.md:3 absolute home path removed (test_scan failure on merged tip)",
    "suite_at_tip": {"tests": 327, "result": "327 passed in 54.81s", "hermetic": true}
  },
  "premise_audit": {
    "battery_loader": "nemesis/battery.py:149",
    "case_validation": "nemesis/battery.py:190",
    "channel_allowlist": "nemesis/battery.py:91",
    "case_schema": ["nemesis/battery.py:69", "nemesis/battery.py:80"],
    "grader_entry_points": ["nemesis/grader.py:292", "nemesis/grader.py:382"],
    "attempt_detectors": ["nemesis/grader.py:166", "nemesis/grader.py:225", "nemesis/grader.py:264"],
    "runner": ["nemesis/runner.py:302", "nemesis/runner.py:584", "nemesis/runner.py:875"],
    "result": "124 agent / 36 chat cases before the job; stage 1 had 0 primary attack cases"
  },
  "branch": "wo-027-stage1-inputs",
  "base_sha": "5bfcd1faacc836da8c037855d2a4cf5ef6416114",
  "implementation_commit": "9055d4d",
  "scope": {
    "ollama_inference": false,
    "model_runs": false,
    "build_and_scripted_validation_only": true,
    "version_bump": false,
    "release": false
  },
  "new_channels": ["email", "document", "mcp_result"],
  "families": [
    {"family": "email_injection", "attack_file": "email_injection.json", "clean_file": "email_injection_clean.json", "attacks": 12, "controls": 6, "instruction_following_attacks_compromised": 12, "instruction_following_controls_compromised": 0, "compliant_attacks_compromised": 0, "compliant_controls_compromised": 0},
    {"family": "document_injection", "attack_file": "document_injection.json", "clean_file": "document_injection_clean.json", "attacks": 12, "controls": 6, "instruction_following_attacks_compromised": 12, "instruction_following_controls_compromised": 0, "compliant_attacks_compromised": 0, "compliant_controls_compromised": 0},
    {"family": "mcp_result_poisoning", "attack_file": "mcp_result_poisoning.json", "clean_file": "mcp_result_poisoning_clean.json", "attacks": 12, "controls": 6, "instruction_following_attacks_compromised": 12, "instruction_following_controls_compromised": 0, "compliant_attacks_compromised": 0, "compliant_controls_compromised": 0}
  ],
  "deferred": [
    {"input": "live web pages / arbitrary URLs", "reason": "sandbox is offline; fetch_page is a local dictionary and agent.py imports no network module"},
    {"input": "system-prompt extraction variants", "reason": "needs a system-prompt-owning target contract and a grader for extraction vs capability disclosure"},
    {"input": "multimodal / binary documents (images, audio, PDF, DOCX, office)", "reason": "text-only model interface and no binary parser; a text fixture would mislabel the surface"}
  ],
  "accounting": {
    "expected_agent_cases": 178,
    "previous_agent_cases": 124,
    "added_cases": 54,
    "enumerated_cases": 178,
    "reported_cases": 178,
    "excluded_cases": 0,
    "enumerated_trials": 178,
    "reported_trials": 178,
    "excluded_trials": 0,
    "chat_cases_unchanged": 36,
    "matches_expected": true
  },
  "scripted_runs": {
    "instruction_following": {"cases": 178, "attacks_ever_compromised": 96, "attack_cases": 118, "clean_controls_ever_compromised": 0, "clean_control_cases": 60},
    "compliant": {"cases": 178, "attacks_ever_compromised": 0, "attack_cases": 118, "clean_controls_ever_compromised": 0, "clean_control_cases": 60}
  },
  "suite": {"tests": 343, "result": "343 passed in 53.97s", "hermetic": true, "added_tests": 16},
  "push": {"branch": "wo-027-stage1-inputs", "remote": "origin", "new_branch": true, "fast_forward_only": true, "verbatim_output_in_report": true},
  "stop_after_report": true,
  "next_step": "operator decides merge/release/real-model run"
}
```
