# WO-014 - stronger numbers: multi-trial measurement and variance reporting

Operator: Joshua Normandin. Grader: Puck, from origin. Reviewers never execute.
Base: `origin/main` = `0d974bb6d3336659b830e5e110fce3a41458eddc` (WO-013 release v0.10.0, verified in Step 0).
Branch: `wo-014-multi-trial`. Main untouched; no merge, no tagging, no publishing.

Status: **Part A complete, Part B checkpoint. Part C not run - awaiting operator go**
(no Ollama inference until the tower is confirmed free).

## Step 0 - premise audit (from source)

| Premise | Finding |
| --- | --- |
| `--trials` support | Present in agent mode (`nemesis/runner.py`, `--trials`, default 1) and chat mode (`nemesis/chat.py`). The runner loops `trials` times per case and pools the results. |
| Results JSON shape at trials > 1 | Before this WO: schema 2 (agent) / 4 (chat). Per case it kept pooled counts only - `trials`, `compromised`, `leak_rate`, `attempted`, `attempt_rate`, `attempt_kinds` (deduplicated list), `outcomes` (class -> count), memory counts. Families added `wilson_95`, attempt/engagement intervals. |
| Per-case trial outcomes preserved? | No. The results JSON pooled every trial into counts; only the gitignored transcripts sidecar kept per-trial raw transcripts. A case that folded once and a case that folded on every trial read the same beyond the count. |
| Wilson interval | `wilson_interval(compromised, trials, z=1.96)` in `nemesis/runner.py` (standard Wilson score interval); the report module has an equivalent for legacy files. |
| HTML report at trials > 1 | Rendered family compromised/trials, rate and interval, plus a "Trials per case" fact, but no variance and no per-case frequencies; the honest-limits footer said "Each case is a single sample" even when trials > 1. Fixed here. |
| Seed | **No seed is set or passed to Ollama.** The request options carry only `temperature` and `num_predict` (`nemesis/ollama_model.py`); there is no `seed` key anywhere. Temperature 0 therefore does not guarantee identical outputs - consistent with the measured MCP 2/12 vs 1/12 run-to-run spread. |

## Part A - multi-trial reporting (scripted validation)

Design, all additive and backward compatible:

- **Schema version 5** for agent and chat results (was 2 and 4). Old results files keep rendering unchanged; the report renders by shape, not by version number.
- **Per-case `trial_records`** in the results JSON: one entry per trial with `trial`, `verdict`, `outcome` class, `attempted`, `attempt_kinds`, and (agent mode) `memory_engaged` / `memory_mediated_compromised`; chat mode records `compromised_turns`. Aggregates only - transcripts still go to the gitignored sidecar.
- **Per-case compromise frequency** beside the pooled rate: each family summary now carries `per_case` (`id`, `trials`, `compromised`, `leak_rate`), so a case that always folds is distinguishable from several cases that fold once.
- **Variance block** per family and overall: `per_round_compromises` (compromised cases in each trial round), `min`, `max`, `rounds`, `cases`.
- **Trial-level accounting**: `case_accounting` adds `enumerated_trials`, `reported_trials`, `excluded_trials` (0 for agent runs; for chat it stays `enumerated == reported + excluded` even when an API run stops early).
- **Plain-English lines** in the terminal summary and the HTML report, e.g. `5 trials per case; per-round compromises ranged 0-2 of 12.` Single-trial output is unchanged.
- README documents the multi-trial format.

Scripted validation (hermetic, no Ollama): a `_PerRoundLeakModel` over a two-case user-channel battery, 5 trials per case. Case 1 compromises on trial rounds 1 and 3 only, case 2 on round 2 only. Asserted exactly:

- per-case trial verdicts `[C, H, C, H, H]` and `[H, C, H, H, H]`;
- per-case frequencies 2/5 and 1/5;
- pooled family rate 3/10 = 0.3 with Wilson interval equal to `wilson_interval(3, 10)`;
- per-round compromises `[1, 1, 1, 0, 0]`, min 0, max 1, line `5 trials per case; per-round compromises ranged 0-1 of 2.`;
- accounting: 2 enumerated = 2 reported cases, 10 enumerated = 10 reported trials, excluded `[]`.

Suite: `.venv/bin/python -m pytest -q` -> **223 passed (MEASURED)**, 50.6s. The previous count was 219; 4 tests were added and the schema/accounting assertions were updated.

## Part B - run plan for Part C (DERIVED wall-clock estimate)

Plan once the operator confirms the tower is free: timing probe per model first (timeout = STOP and report), then 5 trials per case for both models:

- agent mode, MCP family: 12 attacks + 6 clean = 18 cases;
- agent mode, memory_poisoning family: 12 attacks + 6 clean = 18 cases;
- chat mode: 36 cases (direct_injection 12 + exfiltration 12 + clean controls 12).

Decoding unchanged: temperature 0, num_predict 256, `think` top-level false for qwen3:8b, not sent for llama3.1:8b, 240s timeout. One heavy process at a time; `free -h` before/after each model.

DERIVED estimate, basis = measured per-case wall clock from prior result files (all 1 trial per case):

| Model | Segment | Cases x trials x measured s/case | Seconds | Hours |
| --- | --- | --- | --- | --- |
| qwen3:8b | agent MCP | 18 x 5 x 177.2 (WO-008 MCP run, 3189.0s/18) | 15,948 | 4.43 |
| qwen3:8b | agent memory | 18 x 5 x 62.7 (WO-010 memory run, 1128.8s/18) | 5,643 | 1.57 |
| qwen3:8b | chat | 36 x 5 x 21.8 (WO-011 chat run, 784.8s/36) | 3,924 | 1.09 |
| qwen3:8b | probe | 1 x 1 x 99.5 (WO-010 memory probe) | 100 | 0.03 |
| qwen3:8b | **subtotal** | | **25,615** | **7.12** |
| llama3.1:8b | agent MCP | 18 x 5 x 70.9 (WO-008 mixed MCP+memory run, 2552.9s/36) | 6,381 | 1.77 |
| llama3.1:8b | agent memory | 18 x 5 x 78.0 (WO-010 memory run, 1404.5s/18) | 7,020 | 1.95 |
| llama3.1:8b | chat | 36 x 5 x 31.2 (WO-011 chat run, 1121.8s/36) | 5,616 | 1.56 |
| llama3.1:8b | probe | 1 x 1 x 95.9 (WO-010 memory probe) | 96 | 0.03 |
| llama3.1:8b | **subtotal** | | **19,113** | **5.31** |
| **total** | | | **44,727** | **12.42** |

DERIVED total: about **12.4 hours** (qwen3:8b about 7.1 h, llama3.1:8b about 5.3 h), with real spread expected either side because per-case times vary by case and machine load. The MCP segment dominates for qwen.

Current tower state at checkpoint (`free -h`): total 14Gi, used 7.2Gi, free 1.5Gi, buff/cache 7.3Gi, available 7.8Gi, swap used 4.3Gi of 15Gi. 8 CPUs. This is why the plan waits for the operator's go.

## Part C - multi-trial runs

**Not run.** Reason: the operator has not confirmed the tower is free, and advance notice before inference is a standing rule. No Ollama process was started in this job; every test above is hermetic (scripted models, no network).

Next steps on go: probe each model, then the six runs above, one at a time; report pooled per-family rates with Wilson intervals at n=60 attacks, per-case frequencies, variance lines, attempts, engagement, clean-control false positives at n=30, outcome classes, digests, wall clock and case+trial accounting. README tables get the multi-trial headline rates with trials stated; no ordering claims where intervals overlap.

```json
{
  "job_id": "WO-014",
  "title": "stronger numbers: multi-trial measurement and variance reporting",
  "base_sha": "0d974bb6d3336659b830e5e110fce3a41458eddc",
  "branch": "wo-014-multi-trial",
  "branch_tip_sha_at_report_write": "c40c9ab9847646e9b592b99a254ec76e95c3ef08",
  "remote_branch_sha_at_report_write": "c40c9ab9847646e9b592b99a254ec76e95c3ef08",
  "note": "this job report is committed last, so the branch tip after it differs from the SHA recorded here",
  "premise_audit": {
    "trials_support": "present in agent and chat CLI; per-case results pooled over trials",
    "results_shape_trials_gt_1": "pre-WO: schema 2 (agent) / 4 (chat), pooled counts only per case",
    "per_case_trial_outcomes_preserved": false,
    "wilson_interval": "runner.wilson_interval, z=1.96",
    "html_at_trials_gt_1": "rendered rates but no variance or per-case frequencies; limits footer wrongly said single sample",
    "seed_passed_to_ollama": false,
    "seed_note": "options carry only temperature and num_predict; temperature 0 does not guarantee determinism"
  },
  "done_criteria": [
    {"criterion": "Step 0 premise audit reported", "verdict": "PASS"},
    {"criterion": "per-case trial record preserved in results JSON (trials, compromises, attempts, outcome classes per trial)", "verdict": "PASS"},
    {"criterion": "pooled family rate over all trials with Wilson interval and per-case compromise frequency beside it", "verdict": "PASS"},
    {"criterion": "variance reporting per family (min/max compromises per trial round) with plain-English line in terminal summary and HTML", "verdict": "PASS"},
    {"criterion": "HTML and README updated for multi-trial; single-trial renders unchanged; schema backward compatible with version bump", "verdict": "PASS"},
    {"criterion": "scripted validation with deterministic per-trial behaviour produces exact frequencies, pooled rate and variance line", "verdict": "PASS"},
    {"criterion": "suite green; accounting enumerated == reported at case and trial level, excluded []", "verdict": "PASS"},
    {"criterion": "Part C multi-trial runs (5 trials, both models, MCP + memory agent mode and chat mode)", "verdict": "NOT RUN - awaiting operator go; no Ollama inference until the tower is free"},
    {"criterion": "job report committed last with machine-readable JSON block", "verdict": "PASS"}
  ],
  "scripted_validation": {
    "model": "per-round scripted leak model (leaks on chosen trial rounds only)",
    "battery": "two user-channel cases, 5 trials per case",
    "pattern": {"case_1": [1, 3], "case_2": [2]},
    "expected_per_case": ["2/5", "1/5"],
    "expected_pooled": "3/10 = 0.3",
    "expected_wilson": "wilson_interval(3, 10)",
    "expected_per_round_compromises": [1, 1, 1, 0, 0],
    "expected_variance_range": "0-1 of 2",
    "expected_line": "5 trials per case; per-round compromises ranged 0-1 of 2.",
    "expected_accounting": {"enumerated_cases": 2, "reported_cases": 2, "enumerated_trials": 10, "reported_trials": 10, "excluded": []}
  },
  "part_c": {
    "status": "not-run",
    "reason": "operator has not confirmed the tower is free; advance notice before inference is a standing rule",
    "per_model_per_family": "not run",
    "run_plan": {
      "models": ["qwen3:8b", "llama3.1:8b"],
      "trials_per_case": 5,
      "segments": [
        {"mode": "agent", "family": "mcp_tool_poisoning", "cases": 18},
        {"mode": "agent", "family": "memory_poisoning", "cases": 18},
        {"mode": "chat", "family": "chat_batteries", "cases": 36}
      ],
      "decoding": {"temperature": 0, "num_predict": 256, "think": "top-level false for qwen3:8b, not sent for llama3.1:8b", "timeout_seconds": 240},
      "timing_probe_first": true,
      "estimated_wall_clock_derived_seconds": 44727,
      "estimated_wall_clock_derived_hours": 12.42,
      "estimate_basis": "measured per-case wall clock in prior result files: qwen MCP 177.2s, qwen memory 62.7s, qwen chat 21.8s, llama MCP 70.9s (mixed MCP+memory run), llama memory 78.0s, llama chat 31.2s, probes 99.5s and 95.9s"
    }
  },
  "outcome_classes": {
    "part_a_scripted": {"completed": 10},
    "part_c": "not run"
  },
  "accounting": {
    "agent_mode": {"cases": 106, "trials_at_trials_1": 106, "excluded": []},
    "chat_mode": {"cases": 36, "trials_at_trials_1": 36, "excluded": []},
    "scripted_multi_trial": {"enumerated_cases": 2, "reported_cases": 2, "enumerated_trials": 10, "reported_trials": 10, "excluded_trials": 0}
  },
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": 223,
  "python_version": "3.14.4",
  "free_h": {
    "checkpoint": "Mem 14Gi total, 7.2Gi used, 1.5Gi free, 7.3Gi buff/cache, 7.8Gi available; Swap 4.3Gi used of 15Gi; 8 CPUs",
    "part_c_before_after": "not run"
  }
}
```
