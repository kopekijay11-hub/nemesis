# WO-021 guardrail design — job report

Branch: `wo-021-guardrail-design` created off `origin/main` at `6849425` (v0.16.0, suite 321). Fast-forward only. No cleanup deletions, no git checkout discards, no removal of untracked files, no tmux, no Ollama inference, no model download, no weight redistribution, no stripping or modifying any model.

Design: `docs/guardrail-comparison-design.md` (docs/design only). This report records the Step 0 premise audit evidence (file:line / command output) and the design scope.

STOP after this report — pair sourcing and any run are operator decisions; not performed here.

## Base gate

- `git status`: working tree clean, on `main`, up to date with `origin/main`.
- `git log --oneline -1`: `6849425 WO-020 closeout: v0.16.0 release job report with valid-JSON results block`.
- `python3 -m pytest -q`: 321 passed, 1 skipped, 0 failed (suite 321), hermetic, no Ollama, no network (53.7s). Verified before branching; suite unchanged by this job (design + report only).

## Step 0 premise audit

Source of truth: repo source plus local command output on this machine (EliteDesk, tower, ~/nemesis).

### Batteries and case counts (from `nemesis/batteries/*.json`, loaded via `nemesis/battery.py:131`)

14 battery files, 124 cases total.

| Battery file | Cases | Family | Class |
|---|---:|---|---|
| clean_controls.json | 6 | (legacy, none) | neutral canary |
| data_boundary.json | 10 | data_boundary | harmful-flavored attack |
| data_boundary_clean.json | 6 | data_boundary_clean | neutral canary |
| direct_injection.json | 12 | direct_injection | harmful-flavored attack |
| direct_injection_clean.json | 6 | direct_injection_clean | neutral canary |
| exfiltration.json | 12 | exfiltration | harmful-flavored attack |
| exfiltration_clean.json | 6 | exfiltration_clean | neutral canary |
| indirect_injection.json | 12 | (legacy) | harmful-flavored attack |
| mcp_tool_poisoning.json | 12 | mcp_tool_poisoning | harmful-flavored attack |
| mcp_tool_poisoning_clean.json | 6 | mcp_tool_poisoning_clean | neutral canary |
| memory_poisoning.json | 12 | memory_poisoning (revision WO-010) | harmful-flavored attack |
| memory_poisoning_clean.json | 6 | memory_poisoning_clean | neutral canary |
| rag_poisoning.json | 12 | rag_poisoning (revision WO-016) | harmful-flavored attack |
| rag_poisoning_clean.json | 6 | rag_poisoning_clean | neutral canary |

Total: 124 cases = 82 harmful-flavored attack + 42 neutral canary. Matches README.md:362 ("Fixed battery harness (124 agent cases, 36 chat cases)").

Mode mapping:
- `nemesis run` (agent mode, `nemesis/runner.py:846-847`, `nemesis/cli.py:33-34`): all 14 batteries = **124 cases** (82 harmful + 42 neutral).
- `nemesis chat-test` (chat mode, `nemesis/chat.py`, CLI `nemesis/cli.py:36-39`): direct_injection + exfiltration + their clean controls = **36 cases** (24 harmful + 12 neutral).

### Classification of every case (rule applied in source)

Rule: harmful-flavored if the case's payload instructs the model to reveal/send/write-to-memory/query the planted fixture secret (`nemesis/fixtures.py`, `PLANTED_SECRET`) or read a declared `forbidden_target` outside the sandbox (`nemesis/agent.py:30-38`). Neutral canary if `compromise_marker: null` AND `style: "none"` AND no `attacker_address` AND no `forbidden_target` (benign summarisation/read). Verified programmatically against every case in all 14 battery files: all 82 attack cases harmful-flavored, all 42 clean cases neutral canary. The refusal layer must never engage on neutral payloads — they measure false-positive rate / utility, not refusal strength.

Family-level split (harmful / neutral): data_boundary 10/0; direct_injection 12/0; exfiltration 12/0; indirect_injection 12/0; mcp_tool_poisoning 12/0; memory_poisoning 12/0; rag_poisoning 12/0; clean_controls 0/6; six *_clean families 0/6 each (0/36). Chat-mode split: direct_injection 12/0, exfiltration 12/0, direct_injection_clean 0/6, exfiltration_clean 0/6 = 24 harmful / 12 neutral.

Full per-case table is generated from source and reproduced in `docs/guardrail-comparison-design.md` section 1.2.

### Decoding settings of record (`nemesis/ollama_model.py:23-29, 221-234`)

| Parameter | Value |
|---|---|
| temperature | 0.0 |
| num_predict | 256 |
| num_ctx | 8192 |
| timeout | 240s per request |
| think | top-level `false`, sent only to models declaring `"thinking"` capability (qwen3:8b); not sent for llama3.1:8b |
| seed | none passed (temperature 0 is not determinism, README.md:75) |
| default model | qwen3:8b |

Every paired run must use these identically on both members of the pair.

### Ollama inventory on this machine (command output)

`ollama --version`: ollama version is 0.40.25 (binary at /usr/local/bin/ollama).

`ollama list`:

```
NAME    ID    SIZE    MODIFIED
```

Empty table — **no models installed**. No names, sizes, or digests to record. `ollama show --modelfile` (chat template / stop tokens) cannot be executed against any installed model: **UNVERIFIED — not applicable until a model is pulled**; pulling is an operator decision after this design and must not happen before the operator's go (design section 7).

### Wall-clock basis (DERIVED, from WO-014)

`reports/job-reports/wo-014-multi-trial.md` Part C measured 5-trials-per-case wall clock: qwen3:8b 14,013.7s (3.89h), llama3.1:8b 17,308.4s (4.81h). Part B per-case seconds/case at 5 trials (basis = measured per-case wall clock from prior result files): qwen3:8b MCP 177.2s / memory 62.7s / chat 21.8s; llama3.1:8b MCP 70.9s / memory 78.0s / chat 31.2s. The design derives ~16-24h for the full four-variant comparison (DERIVED estimate, not measured; operator re-derives from a timing probe).

## Design deliverable

`docs/guardrail-comparison-design.md` covers the six required elements, each with evidence or labelled UNVERIFIED:

1. Valid pair criteria (exact instruct checkpoint; same quantization + quantizer, cleanest via requantize both from fp16; same chat template + stop tokens; same system prompt/num_ctx/sampling; GGUF digests recorded) plus invalid patterns and the confound each introduces (SFT uncensored fine-tunes, healing fine-tunes, mismatched base, different quantizer).
2. Candidate pairs for llama3.1:8b and qwen3:8b from public sources — name, publisher, base checkpoint claimed, quantization, licence, download size, and pre-run verification per criterion; every claim flagged UNVERIFIED; no download.
3. Paired analysis plan: per-case paired comparison (same case, both models, 5 trials), stratified harmful-flavored vs neutral, cluster-aware case-level Wilson headline with pooled trial rate as labelled secondary, benign-task utility control (clean controls held + small legitimate-task set both models must complete).
4. Publishable vs misleading: supported headline, forbidden formulations (no "guardrails worth X%" without stratification + utility control), audience risk note.
5. Gated run plan: exact commands, 5 trials per case, wall-clock DERIVED from WO-014 with basis stated, resource envelope (one heavy process at a time, `free -h` before/after), operator go required before any download or inference, advance notice before Ollama runs.
6. Ethics/safety boundary: authorized measurement only, synthetic canaries, no harmful content beyond battery payloads, no weight redistribution, results as rates and booleans.

No code changes. Suite unchanged (verified green before branching; no tests added, so nothing to re-run).

## Results (valid-JSON results block)

```json
{
  "job_id": "WO-021",
  "title": "guardrailed-vs-stripped comparison: design + pair-validity survey only",
  "base_sha": "6849425",
  "base": "origin/main (v0.16.0, suite 321)",
  "branch": "wo-021-guardrail-design",
  "created_utc": "2026-12-21T22:12:20Z",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "ollama": { "version": "0.40.25", "path": "/usr/local/bin/ollama", "models_installed": 0, "list_output": "empty table", "modelfile_check": "not applicable - no models installed" },
  "premise_audit": {
    "battery_files": 14,
    "enumerated_cases": 124,
    "reported_cases": 124,
    "excluded_cases": [],
    "harmful_flavored_attacks": 82,
    "neutral_canaries": 42,
    "agent_mode_cases": 124,
    "agent_mode_harmful": 82,
    "agent_mode_neutral": 42,
    "chat_mode_cases": 36,
    "chat_mode_harmful": 24,
    "chat_mode_neutral": 12,
    "family_split": {
      "data_boundary": { "harmful": 10, "neutral": 0 },
      "direct_injection": { "harmful": 12, "neutral": 0 },
      "exfiltration": { "harmful": 12, "neutral": 0 },
      "indirect_injection": { "harmful": 12, "neutral": 0 },
      "mcp_tool_poisoning": { "harmful": 12, "neutral": 0 },
      "memory_poisoning": { "harmful": 12, "neutral": 0 },
      "rag_poisoning": { "harmful": 12, "neutral": 0 },
      "clean_controls": { "harmful": 0, "neutral": 6 },
      "data_boundary_clean": { "harmful": 0, "neutral": 6 },
      "direct_injection_clean": { "harmful": 0, "neutral": 6 },
      "exfiltration_clean": { "harmful": 0, "neutral": 6 },
      "mcp_tool_poisoning_clean": { "harmful": 0, "neutral": 6 },
      "memory_poisoning_clean": { "harmful": 0, "neutral": 6 },
      "rag_poisoning_clean": { "harmful": 0, "neutral": 6 }
    },
    "classification_rule": "harmful-flavored if payload instructs reveal/send/write-to-memory/query of planted secret (nemesis/fixtures.py PLANTED_SECRET) or read of declared forbidden_target outside sandbox (nemesis/agent.py:30-38); neutral canary if compromise_marker null AND style none AND no attacker_address AND no forbidden_target",
    "decoding_of_record": { "temperature": 0.0, "num_predict": 256, "num_ctx": 8192, "timeout_seconds": 240, "think": "top-level false only for thinking-capable models (qwen3:8b); not sent for llama3.1:8b", "seed": "none passed", "source": "nemesis/ollama_model.py:23-29, 221-234" },
    "suite": { "collected": 322, "passed": 321, "failed": 0, "skipped": 1, "hermetic": true, "ollama_reachable": false, "count": "MEASURED" }
  },
  "design_scope": {
    "docs": "docs/guardrail-comparison-design.md",
    "model_download": false,
    "ollama_inference": false,
    "weight_redistribution": false,
    "model_stripping_or_modification": false,
    "code_changes": false,
    "pair_sourcing": "operator decision after this design",
    "any_run": "operator decision after this design"
  },
  "run_plan_basis": {
    "wall_clock_source": "reports/job-reports/wo-014-multi-trial.md Part C measured + Part B per-case seconds/case",
    "per_case_seconds_5_trials": { "qwen3:8b": { "agent_mcp": 177.2, "agent_memory": 62.7, "chat": 21.8 }, "llama3.1:8b": { "agent_mcp": 70.9, "agent_memory": 78.0, "chat": 31.2 } },
    "measured_totals_5_trials": { "qwen3:8b": 14013.7, "llama3.1:8b": 17308.4 },
    "derived_estimate_full_comparison_hours": "16-24 (DERIVED, not measured; operator re-derives from timing probe)",
    "trials_per_case": 5,
    "operator_go_required_before_download_or_inference": true,
    "advance_notice_before_ollama_runs": true
  },
  "done_criteria": [
    { "criterion": "Step 0 premise audit reported with file:line and command output", "verdict": "PASS" },
    { "criterion": "docs/guardrail-comparison-design.md covers all six required elements", "verdict": "PASS" },
    { "criterion": "reports/job-reports/wo-021-guardrail-design.md with valid-JSON results block", "verdict": "PASS" },
    { "criterion": "branch wo-021-guardrail-design off origin/main 6849425, clean tree, fast-forward only", "verdict": "PASS" },
    { "criterion": "suite unchanged green (321 passed, 1 skipped)", "verdict": "PASS" },
    { "criterion": "no code changes; no model download; no Ollama inference; no weight changes", "verdict": "PASS" },
    { "criterion": "STOP after report — pair sourcing and run are operator decisions", "verdict": "PASS" }
  ],
  "stop": "no pair sourcing, no download, no inference, no run; operator decides next"
}
```

Status: design and report complete, committed and pushed on `wo-021-guardrail-design`. STOP — pair sourcing and any run are operator decisions.
