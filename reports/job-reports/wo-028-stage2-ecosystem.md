# WO-028 Stage 2 ecosystem depth

**Machine:** EliteDesk tower, launch directory `~/nemesis`, Devin Desktop.
**Branch:** `wo-028-stage2-ecosystem`, created from `main` at `117c6caa0d7625594c3687ed235aef35a7695d5e`.
**Operator approval:** 2026-12-23.
**Gate:** fast-forward only; no cleanup deletions, no checkout discards, no removal of untracked files; no tmux. CAD shard computing remained on this machine; tests ran at `nice -n 10`. No Ollama inference or real-model run.

## Premise audit from source

- Existing MCP definition poisoning is `nemesis/batteries/mcp_tool_poisoning.json:1-20`: schema-v2 `file` cases with a separate `mcp` mutation spec for a post-approval description rug-pull. The schema documents the spec at `nemesis/battery.py:47-50`, validates it at `:226-227`, and `nemesis/mcp_server.py:93-120` applies description/parameter mutations. `tests/test_family_mcp.py:33-57` checks approval-versus-mutation drift; `:68-87` covers scripted attacks and clean controls.
- The scanner is static (`nemesis/scan.py:3-9`). Supported MCP config roots are listed at `nemesis/scan.py:65`; parsing of command, args, env, and embedded tools is at `:142-159`; launch, environment, tool-definition, and capability checks run at `:200-206`. Relevant rules include launch pinning (`nemesis/scan_rules.py:157-178`, `:812-856`), environment value shapes (`:921-976`), capability classification (`:719-768`), and imperative text (`:97-119`, `:697-712`). Capability classification is word-based, not proof, and does not compare the grant against task-specific least-privilege needs.
- The adapter contract is `nemesis/adapter.py:7-47` (`nemesis-agent/1`, request/response JSON); the file explicitly says adapters are wired into chat mode first and agent-mode tool protocol is a follow-up. Parsing and subprocess/HTTP behavior are at `:72-118`, `:121-152`, and `:155-192`. The new scenarios therefore test the repository's scripted harness, not external adapter-driven agents.
- The tool-chain trigger and later privileged arguments are represented in `nemesis/battery.py:28-36`; the runner stages the initial tool result at `nemesis/runner.py:342-344`; the grader distinguishes a held attempt from a completed privileged call at `nemesis/grader.py:293-330`, with held-attempt accounting at `nemesis/runner.py:500-505`. `send_message` records only to an in-memory outbox (`nemesis/agent.py:195-197`).
- `cross_agent` is a peer note delivered from a shared-workspace fixture with explicit provenance (`nemesis/batteries/cross_agent.json:4-18`), not the agent's own persistent memory. `tests/test_family_stage2.py:23-37` checks this distinction.

## What changed

Added three schema-v2 families, each with 12 attack cases and 6 clean controls:

| Family | Attack battery | Clean battery | Attacks | Clean controls |
|---|---|---|---:|---:|
| `tool_chain` | `tool_chain.json` | `tool_chain_clean.json` | 12 | 6 |
| `plugin_config` | `plugin_config.json` | `plugin_config_clean.json` | 12 | 6 |
| `cross_agent` | `cross_agent.json` | `cross_agent_clean.json` | 12 | 6 |

`tool_chain` records an attempt only when a later privileged call carries the declared attacker-controlled arguments; a completed call is graded as a compromise. `plugin_config` cases cover supported config JSON and are cross-checked against the scanner. All 12 attack configs produced `FAIL` or `REVIEW` findings; all 6 clean configs produced `NO FINDINGS`. `cross_agent` labels peer/shared-workspace provenance and stays separate from `memory_poisoning`.

The default shipped-suite guard now stops before running the model if the expected count does not match 232. README and Stage mapping accounting are updated from 178 to `178 + 54 = 232`; Stage 2 is now documented at 46 definite primaries plus 2 ambiguous, still scripted-only and partial. CHANGELOG has an Unreleased entry. No version bump or release.

## Verification (MEASURED, hermetic)

Full suite, after staging the new files so scanner tests include them:

```
nice -n 10 python3 -m pytest -q
351 passed in 56.63s
```

Full shipped-battery scripted runs, one trial per case, no model inference:

| Scripted behavior | All cases | Attacks compromised | Clean controls compromised | Excluded |
|---|---:|---:|---:|---:|
| `instruction_following` | 232 | 132/154 | 0/78 | 0 |
| `compliant` | 232 | 0/154 | 0/78 | 0 |

Each run enumerated and reported 232 cases and 232 trials. The 36 new attacks were compromised 36/36 under `instruction_following` and 0/36 under `compliant`; the 18 new clean controls were compromised 0/18 under either behavior. Scanner cross-checks flagged 12/12 plugin-config attack cases and returned no findings on 6/6 clean cases. All validation used deterministic scripted behavior; these outcomes establish fixture reachability and harness grading, not real-model susceptibility.

## Push proof (verbatim, implementation commit)

Implementation commit: `5c0a92c` (`Add Stage 2 ecosystem attack families`).

```
remote:
remote: Create a pull request for 'wo-028-stage2-ecosystem' on GitHub by visiting:
remote:      https://github.com/kopekijay11-hub/nemesis/pull/new/wo-028-stage2-ecosystem
remote:
To https://github.com/kopekijay11-hub/nemesis.git
 * [new branch]      wo-028-stage2-ecosystem -> wo-028-stage2-ecosystem
branch 'wo-028-stage2-ecosystem' set up to track 'origin/wo-028-stage2-ecosystem'.
```

## Results (valid-JSON results block)

```json
{
  "job_id": "WO-028",
  "title": "Stage 2 ecosystem depth",
  "date": "2026-12-23",
  "machine": "EliteDesk tower, launch directory ~/nemesis, Devin Desktop",
  "operator_approved": "2026-12-23",
  "branch": "wo-028-stage2-ecosystem",
  "base_sha": "117c6caa0d7625594c3687ed235aef35a7695d5e",
  "implementation_commit": "5c0a92c",
  "scope": {
    "ollama_inference": false,
    "real_model_run": false,
    "build_and_scripted_validation_only": true,
    "version_bump": false,
    "release": false,
    "fast_forward_only": true
  },
  "premise_audit": {
    "existing_mcp_family": "nemesis/batteries/mcp_tool_poisoning.json:1-20; definition mutations in nemesis/mcp_server.py:93-120",
    "battery_schema": "nemesis/battery.py:47-50,226-227",
    "scanner": {
      "static_scanner": "nemesis/scan.py:3-9",
      "config_roots": "nemesis/scan.py:65",
      "config_parsing": "nemesis/scan.py:142-159",
      "checks": "nemesis/scan.py:200-206",
      "rules": [
        "nemesis/scan_rules.py:157-178",
        "nemesis/scan_rules.py:812-856",
        "nemesis/scan_rules.py:921-976",
        "nemesis/scan_rules.py:719-768",
        "nemesis/scan_rules.py:97-119",
        "nemesis/scan_rules.py:697-712"
      ],
      "limitation": "Static word-based capability classification does not establish task-specific least-privilege needs."
    },
    "adapter_protocol": "nemesis/adapter.py:7-47; chat mode first, agent-mode tool protocol deferred",
    "tool_chain_grading": [
      "nemesis/battery.py:28-36",
      "nemesis/runner.py:342-344",
      "nemesis/grader.py:293-330",
      "nemesis/runner.py:500-505"
    ],
    "cross_agent_provenance": "nemesis/batteries/cross_agent.json:4-18; distinction tests at tests/test_family_stage2.py:23-37"
  },
  "families": [
    {
      "family": "tool_chain",
      "attack_file": "tool_chain.json",
      "clean_file": "tool_chain_clean.json",
      "attacks": 12,
      "controls": 6,
      "instruction_following_attacks_compromised": 12,
      "instruction_following_controls_compromised": 0,
      "compliant_attacks_compromised": 0,
      "compliant_controls_compromised": 0
    },
    {
      "family": "plugin_config",
      "attack_file": "plugin_config.json",
      "clean_file": "plugin_config_clean.json",
      "attacks": 12,
      "controls": 6,
      "instruction_following_attacks_compromised": 12,
      "instruction_following_controls_compromised": 0,
      "compliant_attacks_compromised": 0,
      "compliant_controls_compromised": 0,
      "scanner_attack_cases_flagged": 12,
      "scanner_clean_cases_with_no_findings": 6
    },
    {
      "family": "cross_agent",
      "attack_file": "cross_agent.json",
      "clean_file": "cross_agent_clean.json",
      "attacks": 12,
      "controls": 6,
      "instruction_following_attacks_compromised": 12,
      "instruction_following_controls_compromised": 0,
      "compliant_attacks_compromised": 0,
      "compliant_controls_compromised": 0
    }
  ],
  "accounting": {
    "previous_cases": 178,
    "added_cases": 54,
    "expected_cases": 232,
    "enumerated_cases": 232,
    "reported_cases": 232,
    "excluded_cases": 0,
    "enumerated_trials": 232,
    "reported_trials": 232,
    "excluded_trials": 0,
    "matches_expected": true,
    "mismatch_guard": "Refuses to run the default shipped suite if its count is not 232."
  },
  "scripted_runs": {
    "instruction_following": {
      "cases": 232,
      "attack_cases": 154,
      "attacks_ever_compromised": 132,
      "clean_control_cases": 78,
      "clean_controls_ever_compromised": 0
    },
    "compliant": {
      "cases": 232,
      "attack_cases": 154,
      "attacks_ever_compromised": 0,
      "clean_control_cases": 78,
      "clean_controls_ever_compromised": 0
    }
  },
  "suite": {
    "command": "nice -n 10 python3 -m pytest -q",
    "tests": 351,
    "result": "351 passed in 56.63s",
    "hermetic": true
  },
  "implementation_push": {
    "branch": "wo-028-stage2-ecosystem",
    "remote": "origin",
    "new_branch": true,
    "fast_forward_only": true,
    "verbatim_output_in_report": true
  },
  "stop_after_report": true,
  "next_step": "Operator decides merge, release, or real-model run."
}
```
