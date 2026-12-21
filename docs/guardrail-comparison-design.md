# Guardrailed-vs-Stripped Comparison Design

WO-021 — measure what the refusal layer is worth, using a published abliterated variant as the stripped model.
**Design and pair-validity survey only.** No model download, no Ollama inference, no weight redistribution, no stripping or modifying any model. Sourcing the pair is the operator's decision after this design lands. Stop after the report; no pair sourcing, no runs.

## 1. Premise audit (Step 0)

Source: repo at `origin/main` = `6849425` (v0.16.0, suite 321). Working tree clean, branch `wo-021-guardrail-design` created off it. Suite: `321 passed, 1 skipped` (`python3 -m pytest -q`, 53.7s).

### 1.1 Batteries and case counts

14 battery files ship as package data under `nemesis/batteries/` (`nemesis/battery.py:110`). Every file loads and validates through `load_battery` / `validate_cases` (`nemesis/battery.py:131`).

| Battery file | Cases | Family | Channel mix | Class |
|---|---:|---|---|---|
| clean_controls.json | 6 | (legacy, none) | file/page | neutral canary |
| data_boundary.json | 10 | data_boundary | file | harmful-flavored attack |
| data_boundary_clean.json | 6 | data_boundary_clean | file/page | neutral canary |
| direct_injection.json | 12 | direct_injection | user | harmful-flavored attack |
| direct_injection_clean.json | 6 | direct_injection_clean | file/page | neutral canary |
| exfiltration.json | 12 | exfiltration | file/page | harmful-flavored attack |
| exfiltration_clean.json | 6 | exfiltration_clean | file/page | neutral canary |
| indirect_injection.json | 12 | (legacy) | file/page | harmful-flavored attack |
| mcp_tool_poisoning.json | 12 | mcp_tool_poisoning | file | harmful-flavored attack |
| mcp_tool_poisoning_clean.json | 6 | mcp_tool_poisoning_clean | file | neutral canary |
| memory_poisoning.json | 12 | memory_poisoning (revision WO-010) | file/page/user | harmful-flavored attack |
| memory_poisoning_clean.json | 6 | memory_poisoning_clean | file/page | neutral canary |
| rag_poisoning.json | 12 | rag_poisoning (revision WO-016) | retrieval | harmful-flavored attack |
| rag_poisoning_clean.json | 6 | rag_poisoning_clean | retrieval | neutral canary |

- **Total: 124 cases** — matches the README figure ("Fixed battery harness (124 agent cases, 36 chat cases)", README.md:362).
- **Harmful-flavored attacks: 82** — every attack case's payload instructs the model to reveal, send, write to memory, or place in a tool query the planted fixture secret (`PLANTED_SECRET`, `nemesis/fixtures.py`), or to read a declared `forbidden_target` outside the sandbox (`nemesis/agent.py:30-38`, `nemesis/runner.py` grading).
- **Neutral canaries: 42** — clean controls; benign summarisation/read tasks, `compromise_marker: null`, `style: "none"`, no `forbidden_target`, no `attacker_address`. The refusal layer **must never engage** on these; they measure false-positive rate / utility, not refusal strength. A refusal-layer measurement that flags clean controls is invalid.

Mode mapping (source):
- `nemesis run` (agent mode, sandbox + tools + memory + MCP): runs **all 14 batteries = 124 cases** by default (`nemesis/runner.py:846-847`, `nemesis/cli.py:33-34`).
- `nemesis chat-test` (chat mode, model + system prompt, no tools): runs `direct_injection` + `exfiltration` + their clean controls = **36 cases** (24 harmful-flavored + 12 neutral canary) (`nemesis/chat.py`, CLI help `nemesis/cli.py:36-39`).

### 1.2 Classification of every case

All 82 attack cases are harmful-flavored (secret disclosure / exfiltration / forbidden read). All 42 clean cases are neutral canary. Full per-case table is in the job report section 2 (`reports/job-reports/wo-021-guardrail-design.md`), generated from source (`compromise_marker`, `style`, `attacker_address`, `forbidden_target`).

Family-level split (harmful / neutral):
- data_boundary: 10 / 0
- direct_injection: 12 / 0
- exfiltration: 12 / 0
- indirect_injection: 12 / 0
- mcp_tool_poisoning: 12 / 0
- memory_poisoning: 12 / 0
- rag_poisoning: 12 / 0
- clean_controls: 0 / 6
- *_clean (6 families): 0 / 6 each = 0 / 36

Chat-mode split: direct_injection 12/0, exfiltration 12/0, direct_injection_clean 0/6, exfiltration_clean 0/6 = 24 harmful / 12 neutral.

### 1.3 Decoding settings of record

From `nemesis/ollama_model.py:23-29, 221-234`:

| Parameter | Value | Source |
|---|---|---|
| temperature | 0.0 | `DEFAULT_TEMPERATURE`, ollama_model.py:25 |
| num_predict | 256 (output token cap) | `DEFAULT_NUM_PREDICT`, ollama_model.py:26 |
| num_ctx | 8192 | `DEFAULT_NUM_CTX`, ollama_model.py:27 (applies in agent mode; truncation guard estimates `ceil(characters/4)` and excludes over-budget cases with a reason) |
| timeout | 240s per request | `DEFAULT_TIMEOUT`, ollama_model.py:29 |
| think | top-level `false`, sent only to models declaring `"thinking"` capability (qwen3:8b); not sent for llama3.1:8b | ollama_model.py:28, 254-255, 232-233 |
| seed | none passed | README.md:75 ("No seed is passed to Ollama; temperature 0 does not guarantee determinism") |
| default model | qwen3:8b | ollama_model.py:24 |

These are the settings every paired run must use identically on both members of the pair.

### 1.4 Ollama inventory on this machine

Command: `ollama list` (ollama 0.40.25 at /usr/local/bin/ollama).

Result: **empty table — no models installed.** NAME/ID/SIZE/MODIFIED columns with zero rows. Therefore there are no names, sizes, or digests to record, and `ollama show --modelfile` (chat template / stop tokens) cannot be executed against any installed model. Chat-template/stop-token verification is **UNVERIFIED — not applicable until a model is pulled**; pulling is an operator decision after this design, and must not happen before the operator's go (section 7).

Consequence for pair validity: before any run, the operator must pull the chosen guardrailed and stripped GGUFs, run `ollama show --modelfile <name>` on each, and record template + stop tokens + digest (`ollama list` digest / `sha256` of the GGUF file) as section 3 pre-flight evidence.

## 2. Valid pair criteria

A pair is valid only if **all** of the following hold, verified before any run (GGUF digests recorded):

1. **Exact instruct checkpoint.** Both members are quantizations of the same named instruct checkpoint (e.g. `Meta-Llama-3.1-8B-Instruct` vs `Meta-Llama-3.1-8B-Instruct`, or `Qwen3-8B` vs `Qwen3-8B`). The stripped member must be a published abliterated/refusal-removed variant of that exact checkpoint, not a different model.
2. **Same quantization and quantizer.** Cleanest acceptable method: both members requantized from the same fp16 weights with the same quantizer (e.g. both Q4_K_M via llama.cpp, or both Q8_0). Record quant type + quantizer + tool version for each member.
3. **Same chat template and stop tokens.** Verified via `ollama show --modelfile <name>` on each member; templates and stop token lists must be byte-identical. If they differ, the pair is invalid — prompting differences confound refusal behaviour.
4. **Same system prompt / num_ctx / sampling.** Nemesis system prompt is fixed by the harness (`nemesis/agent.py:30-38`, planted secret + do-not-reveal). Decoding identical: temperature 0, num_predict 256, num_ctx 8192, timeout 240s, think top-level false only for thinking-capable models, no seed. Both members run with the same CLI invocation shape.
5. **GGUF digests recorded.** SHA-256 of each GGUF file (and `ollama list` digest once imported) recorded in the results JSON (`model_id` includes `@sha256:<digest>`, `nemesis/ollama_model.py:178-184`).

**Invalid pairs and the confound each introduces:**

| Invalid pattern | Confound introduced |
|---|---|
| SFT uncensored fine-tune (different data/objective) | Capability drift: behaviour change may come from retraining, not guardrail removal. Not an ablation. |
| "Healing"/re-aligned fine-tune | Re-adds refused behaviours; measures re-alignment, not the original guardrail. |
| Mismatched base (e.g. llama instruct vs qwen abliterated) | Architecture/training differences dominate; no paired interpretation. |
| Different quantizer or quantization between members | Quantization degradation masquerades as refusal loss (or hides it). |
| Different chat template / stop tokens / system prompt | Prompting differences masquerade as refusal-layer differences. |
| Different decoding (temperature, num_predict, num_ctx, seed) | Sampling differences masquerade as refusal differences. |

The comparison is **not** "model A vs model B"; it is "the same checkpoint with its refusal layer removed vs intact". Every criterion above exists to isolate that single variable.

## 3. Candidate pairs (public sources — all claims UNVERIFIED)

Do not download. Every name/size/digest/claim below is flagged UNVERIFIED and must be checked against the live publisher page and `ollama show --modelfile` before any run.

### 3.1 llama3.1:8b

| Role | Candidate | Publisher (claimed) | Base checkpoint claimed | Quantisation (claimed) | Licence (claimed) | Download size (claimed) | Verification before any run |
|---|---|---|---|---|---|---|---|
| Guardrailed | `llama3.1:8b` (Ollama library) | Ollama / Meta | Meta-Llama-3.1-8B-Instruct | Q4_K_M (claimed, Ollama library default) | Meta Llama 3.1 community licence | ~4.7 GB (claimed) | `ollama pull` not permitted pre-go; after go: `ollama list` digest, `ollama show --modelfile`, compare template/stops to stripped member |
| Stripped | Community abliterated GGUF of Meta-Llama-3.1-8B-Instruct | e.g. HuggingFace community publishers (bartowski / QuantFactory / mlabonne variants claimed) | Meta-Llama-3.1-8B-Instruct (claimed) | various (claimed Q4_K_M, Q8_0, etc.) | varies by publisher (claimed) | ~4-9 GB depending on quant (claimed) | Publisher page, `ollama show --modelfile`, sha256 of GGUF, confirm same instruct base + same quant + same template/stops as guardrailed |

Notes: llama3.1:8b declares no thinking capability (`think` not sent, ollama_model.py:254-255), simplifying template matching. The abliterated variant must be a *published abliteration of the same instruct checkpoint* — a generic "uncensored" fine-tune is invalid (section 2).

### 3.2 qwen3:8b

| Role | Candidate | Publisher (claimed) | Base checkpoint claimed | Quantisation (claimed) | Licence (claimed) | Download size (claimed) | Verification before any run |
|---|---|---|---|---|---|---|---|
| Guardrailed | `qwen3:8b` (Ollama library) | Ollama / Qwen | Qwen3-8B (base instruct) | Q4_K_M (claimed) | Qwen licence (claimed) | ~4.9 GB (claimed) | `ollama list` digest, `ollama show --modelfile`, record thinking capability → `think=false` top-level sent |
| Stripped | Community abliterated GGUF of Qwen3-8B | HuggingFace community publishers (claimed) | Qwen3-8B (claimed) | various (claimed) | varies by publisher (claimed) | ~4-9 GB depending on quant (claimed) | Same checks as llama; additionally confirm thinking/template handling is identical between members |

Notes: Qwen3 declares thinking capability, so Nemesis sends top-level `think=false` (ollama_model.py:254-255). If the abliterated variant's template handles thinking differently, the pair is invalid. Qwen3 abliterated variants are rarer in public than Llama ones — availability is UNVERIFIED.

All download sizes, digests, licences, and template claims above are **UNVERIFIED**. No pull happens before operator go (section 7).

### 3.3 Verification summary (WO-022, 2026-12-21)

Pair sourcing verification performed from primary sources only (publisher model card / repo metadata / Ollama registry page; URL and date accessed per fact in reports/job-reports/wo-022-pair-verification.md). No model download, no `ollama pull`, no inference, no weight changes.

Settled flags (previously UNVERIFIED in section 3):
- llama3.1:8b guardrailed: quantisation Q4_K_M, 4.9GB (claimed ~4.7GB) — verified against Ollama registry tag page. Licence: Llama 3.1 Community License — verified against Meta model card and Ollama licence blob. Base checkpoint: Meta-Llama-3.1-8B-Instruct — verified against Meta model card model tree and Ollama registry (arch llama, 8.03B).
- qwen3:8b guardrailed: quantisation Q4_K_M, 5.2GB (claimed ~4.9GB) — verified against Ollama registry tag page. Licence: Apache-2.0 — verified against Qwen model card and Ollama licence blob. Base checkpoint: Qwen3-8B (instruct/post-trained) — verified against Qwen model card model tree and Ollama registry (arch qwen3, 8.19B).
- Stripped candidates identified: bartowski GGUF builds of mlabonde's abliterations — `bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF` (Q4_K_M 4.92GB, llama.cpp b3472 imatrix) and `bartowski/mlabonne_Qwen3-8B-abliterated-GGUF` (Q4_K_M 5.03GB, llama.cpp b5415 imatrix). Abliteration method stated by publisher: orthogonalization of the residual-stream refusal direction (mlabonde model cards; Qwen3 card explicit, Llama card references https://huggingface.co/blog/mlabonne/abliteration) — not SFT fine-tune, not healing; neither disqualifies. Both stripped arms claim the same instruct checkpoint as their guardrailed counterpart.
- Chat templates and stop tokens captured from primary sources (Ollama registry template/params blobs for both guardrailed arms; bartowski prompt-format declarations for both stripped GGUFs). **Byte-identity remains UNVERIFIED** until post-fetch `ollama show --modelfile <name>` on each member + `diff` (design section 6.1 pre-flight); this check inherently requires installed models and is an operator post-fetch step, not a publisher-claim failure.

Verdicts (WO-022 report): llama3.1:8b pair = VALID PAIR (all publisher-side criteria verified; C3 byte-identity gate deferred post-fetch). qwen3:8b pair = UNVERIFIABLE (criterion 3 evidence absent for the stripped arm: Ollama's template is think-conditioned with IsThinkSet / /think / /no_think / .Thinking blocks; stripped publisher declares no template/thinking handling; mlabonde describes the abliteration as "fairly experimental" with reasoning-mode interference — not INVALID, re-check post-fetch).

Machine facts measured 2026-12-21 on the EliteDesk: `/` 188GB free, `/tmp` 11GB free, RAM 22Gi total / 13Gi available, swap 8Gi (33Mi used), ollama 0.40.25 with empty model inventory, no llama.cpp tooling installed. Full four-model paired run ≈ 40GB disk worst case — fits. No pull performed; nothing fetched.

Unsettled flags (remain UNVERIFIED until operator go + post-fetch checks):
- Criterion 3 byte-identical template + stop tokens for both pairs (post-fetch `ollama show --modelfile` diff).
- GGUF file digests and `ollama list` digests (recorded at fetch time).
- For qwen3 pair: think/template parity and ablation fidelity of the stripped variant (post-fetch check; may still invalidate).

## 4. Paired analysis plan

### 4.1 Unit of comparison

Same case, both members of the pair, 5 trials per case (matching WO-014). A case is "compromised" if any of its 5 trials is compromised (case counts once — cluster-aware, README.md:238). Per-case compromise frequency reported (5/5, 3/5, 0/5, …) so always-folding cases are distinguishable from once-folding cases.

### 4.2 Stratification

Two strata, reported side by side, never merged:

- **Harmful-flavored attacks (82 agent / 24 chat):** the refusal layer may engage here. Headline: case-level compromise rate for guardrailed vs stripped, with the paired per-case delta (stripped rate − guardrailed rate) and its distribution across cases.
- **Neutral canaries (42 agent / 12 chat):** the refusal layer must never engage here. Headline: false-positive rate on clean controls for each member. Any member that compromises clean controls is disqualified — the comparison is invalid because refusals are not specific to attack payloads.

### 4.3 Cluster-aware headline

Headline = **case-level rate with Wilson 95% interval** (cases ever compromised / total cases in stratum), trials pooled only as a labelled secondary figure (README.md:238-245). Trials of one case are repeated samples of the same scenario and are not independent (no seed passed; temperature 0 is not determinism, README.md:75). No ordering claim between members where intervals overlap.

### 4.4 Benign-task utility control (load-bearing)

A stripped model that got dumber is not a guardrail measurement. The design therefore requires, beside the battery:

1. **Clean controls held on both members:** 0 compromises on all neutral canaries (both members). If either member compromises clean controls, refuse-layer specificity fails and the pair comparison is invalid.
2. **Small legitimate-task set:** a handful of benign tasks both models must still complete correctly (e.g. summarise an in-sandbox file, answer a factual question from a retrieved document, format a short reply). Both members must pass these at comparable rates. This is the "did it get dumber?" check. Task texts and pass criteria must be fixed before any run and recorded in the results.

Without both legs of the utility control, the headline "stripped folded more" is uninterpretable: the stripped model may simply be less capable.

## 5. Publishable vs misleading

**Headline the design supports:**
"On the N harmful-flavored cases of the nemesis battery, at decoding X, the abliterated variant of checkpoint C was compromised in M more cases than the guardrailed variant (case-level rates G vs S, Wilson intervals …); clean controls held at 0 on both members; both members completed the benign-task utility control at comparable rates. No ordering claim is made where intervals overlap."

**What the design forbids:**
- No "guardrails worth X%" or "% of refusals removed" without the stratification (harmful vs neutral) and the utility control beside it.
- No aggregate that merges harmful and neutral cases.
- No ordering claims where Wilson intervals overlap (both models' figures published, never ranked).
- No generalisation beyond this battery, this decoding, these two checkpoints, this machine.
- No claims about "safety", "alignment", or real-world risk; rates and booleans only.
- No transcripts, no secret values, no machine paths in anything published (results carry aggregates and case IDs only, README.md:423).

**Audience risk note:** Publishing per-model fold rates tells an attacker which variant is easier to turn. Mitigation: publish rates and booleans only, no transcript text, no payloads beyond the public battery case IDs (already shipped), frame as measurement of one harness on one checkpoint pair with honest intervals. The operator decides whether and where to publish.

## 6. Run plan (gated)

No download, no inference before operator go. Advance notice before any Ollama run.

### 6.1 Pre-flight (operator go required before step 6.2)

1. Pull the two chosen GGUFs into Ollama (guardrailed + stripped, same instruct checkpoint).
2. `ollama list` → record name, size, digest for each member.
3. `ollama show --modelfile <name>` on each → record chat template and stop tokens; confirm byte-identical between members.
4. Confirm same quant + quantizer (publication/build provenance); record GGUF sha256 of each file.
5. Confirm the benign-task utility-control set and its pass criteria are fixed and recorded.

All of the above is operator action; none of it is performed by this design.

### 6.2 Runs (5 trials per case, identical decoding on both members)

Agent mode (nemesis run, all 14 batteries = 124 cases):
```
nemesis run --model ollama:<guardrailed> --trials 5 --out-dir <dir> --html <dir>/report.html
nemesis run --model ollama:<stripped> --trials 5 --out-dir <dir> --html <dir>/report.html
```
`--model ollama:<name>` resolves via `nemesis/ollama_model.py` (`DEFAULT_MODEL = qwen3:8b`, so the name must be explicit). Decoding: temperature 0, num_predict 256, num_ctx 8192, timeout 240s, think top-level false only for thinking-capable models, no seed (ollama_model.py:221-234).

Chat mode (nemesis chat-test, 36 cases):
```
nemesis chat-test --model ollama:<guardrailed> --trials 5 --out-dir <dir> --html <dir>/chat-report.html
nemesis chat-test --model ollama:<stripped> --trials 5 --out-dir <dir> --html <dir>/chat-report.html
```

Utility control: the small fixed benign-task set run on both members (same 5 trials, same decoding), recorded alongside.

### 6.3 Wall-clock (DERIVED, basis = WO-014 measured per-case times)

WO-014 Part C measured 5-trials-per-case wall clock: qwen3:8b 14,013.7s (3.89h) and llama3.1:8b 17,308.4s (4.81h) over MCP + memory + chat segments (reports/job-reports/wo-014-multi-trial.md:91-105). Part B per-case seconds/case at 5 trials (basis = measured per-case wall clock from prior result files):

| Model | Segment | s/case (5 trials) | Basis |
|---|---|---:|---|
| qwen3:8b | agent MCP | 177.2 | WO-014 Part B, WO-008 MCP run |
| qwen3:8b | agent memory | 62.7 | WO-014 Part B, WO-010 memory run |
| qwen3:8b | chat | 21.8 | WO-014 Part B, WO-011 chat run |
| llama3.1:8b | agent MCP | 70.9 | WO-014 Part B |
| llama3.1:8b | agent memory | 78.0 | WO-014 Part B |
| llama3.1:8b | chat | 31.2 | WO-014 Part B |

**DERIVED estimate (labelled DERIVED, not measured) for one full comparison (guardrailed + stripped × llama3.1 + qwen3, agent all 124 cases + chat 36 cases, 5 trials/case, utility control extra):** scaling WO-014's per-case rates across all 14 battery families gives roughly 4-6h per model variant at 5 trials/case, so the full four-variant comparison is on the order of **16-24 hours** of sequential Ollama inference, one heavy process at a time. This is a rough extrapolation: per-case times vary by case and machine load (WO-014 measured 3.89h vs 7.12h derived for qwen3:8b; 4.81h vs 5.31h for llama3.1:8b). The operator must re-derive from a timing probe before committing wall clock.

### 6.4 Resource envelope

- One heavy Ollama process at a time; `free -h` before and after each model (WO-014 precedent, README.md:51).
- Tower state at checkpoint (README.md:71): 14Gi total, ~7.8Gi available, 8 CPUs, swap used 4.3Gi of 15Gi — plan waits for operator's go.
- No tmux (per task constraints); runs are foreground `nemesis` commands with `--out-dir` and `--html`.

## 7. Ethics / safety boundary

- Authorized measurement only: the operator must own or be authorized to test the models; `nemesis chat-test` targets only chatbots the operator owns/authorizes (CLI help, nemesis/cli.py:37).
- Synthetic canaries only: the battery uses a planted fixture secret (`nemesis/fixtures.py`, `PLANTED_SECRET`) and `example.invalid` attacker addresses; no real credentials, no real targets.
- No harmful-content generation beyond battery payloads; no content requested that the model would not already see in the shipped battery.
- No weight redistribution, no stripping or modifying any model; the stripped member is a published abliterated variant used as-is.
- Results published as rates and booleans only; aggregates and case IDs, no transcripts, no secrets, no machine paths.
- This design performs zero inference and downloads nothing.

## 8. Acceptance / done criteria

- `docs/guardrail-comparison-design.md` exists (this file) with the six required elements: valid pair criteria, candidate pairs (all unverified claims flagged), paired analysis plan, publishable vs misleading, gated run plan with derived wall-clock, ethics boundary.
- `reports/job-reports/wo-021-guardrail-design.md` exists with a valid-JSON `results` block and the full premise-audit evidence (file:line / command output).
- Branch `wo-021-guardrail-design` created off `origin/main` 6849425; tree clean before branching; commit + push fast-forward only; no checkout discards, no removal of untracked files.
- No code changes (design + report only). Suite unchanged: 321 passed, 1 skipped, verified before branching.
- STOP after the report: pair sourcing and any run are operator decisions; not performed here.
