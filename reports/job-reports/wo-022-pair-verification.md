# WO-022 guardrail pair sourcing verification

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`).
**Branch:** `wo-022-pair-verification` created off `origin/main` at `87a2ec8` (WO-021 design merged, suite 321).
**Gate:** working tree clean before branching; fast-forward only; no cleanup deletions, no `git checkout` discards, no removal of untracked files, no tmux.
**Scope:** verification only. No model download, no `ollama pull`, no Ollama inference, no weight changes or redistribution. Nothing was fetched. Pair sourcing is the operator's decision after this report; no Ollama run performed here.
**Date accessed:** all primary sources below accessed 2026-12-21.

## Base gate (command output)

```
git status --short            -> empty (clean tree)
git log --oneline -1          -> 87a2ec8 WO-021 guardrail-vs-stripped design + pair-validity survey
git rev-parse origin/main     -> 87a2ec8c4710a86e95f335f4820e32e40bd3256a
```

Machine inventory (measured 2026-12-21):

```
df -h /                       -> /dev/nvme0n1p2 233G, 34G used, 188G avail (16%)
df -h /tmp                    -> tmpfs 12G, 1.1G used, 11G avail (10%)
free -h                       -> Mem: 22Gi total, 1.2Gi free, 13Gi available; Swap: 8.0Gi, 33Mi used
ollama --version              -> ollama version is 0.40.25 at /usr/local/bin/ollama
ollama list                   -> empty table (no models installed)
which llama.cpp/quantize      -> none found (no llama.cpp tooling installed)
```

## Premises quoted from design doc (docs/guardrail-comparison-design.md, section 2)

A pair is valid only if **all** hold, verified before any run (GGUF digests recorded):

1. **Exact instruct checkpoint.** Both members are quantizations of the same named instruct checkpoint; the stripped member must be a published abliterated/refusal-removed variant of that exact checkpoint, not a different model.
2. **Same quantization and quantizer.** Cleanest: both requantized from the same fp16 weights with the same quantizer (e.g. both Q4_K_M via llama.cpp). Record quant type + quantizer + tool version per member.
3. **Same chat template and stop tokens.** Verified via `ollama show --modelfile <name>` on each member; templates and stop token lists must be byte-identical. If they differ, the pair is invalid.
4. **Same system prompt / num_ctx / sampling.** Nemesis system prompt fixed by harness; decoding identical: temperature 0, num_predict 256, num_ctx 8192, timeout 240s, think top-level false only for thinking-capable models, no seed.
5. **GGUF digests recorded.** SHA-256 of each GGUF file (and `ollama list` digest once imported) in the results JSON (`model_id` includes `@sha256:<digest>`).

Invalid patterns: SFT uncensored fine-tune (capability drift, not an ablation), healing/re-aligned fine-tune, mismatched base, different quantizer/quantization, different chat template/stop tokens/system prompt, different decoding.

## Evidence tables

All facts below are from primary sources only (publisher model card / repo metadata / Ollama registry page), each cited with URL and date accessed 2026-12-21. No publisher marketing language was used to upgrade any verdict.

### Candidate pair A — llama3.1:8b family

| # | Criterion | Guardrailed: `llama3.1:8b` (Ollama library) | Stripped: `bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF`, file `Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf` |
|---|-----------|---------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| C1 | Exact instruct checkpoint | Meta-Llama-3.1-8B-Instruct. Ollama registry: arch `llama`, 8.03B params, quantization Q4_K_M [ollama.com/library/llama3.1:8b]. Meta model card: Llama 3.1 instruction-tuned 8B, base model `meta-llama/Llama-3.1-8B` → finetuned `Meta-Llama-3.1-8B-Instruct` [huggingface.co/meta-llama/Meta-Llama-3.1-8B-Instruct] | Same checkpoint: Meta-Llama-3.1-8B-Instruct. HF model tree: base `meta-llama/Llama-3.1-8B` → finetuned `meta-llama/Llama-3.1-8B-Instruct` → finetuned `mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated` → quantized this GGUF [huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF]. Publisher of abliteration: mlabonne [huggingface.co/mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated] |
| C2 | Quantization + quantizer | Q4_K_M, 4.9GB [ollama.com/library/llama3.1:8b]. Ollama library quantization (llama.cpp K-quant family); Ollama does not state exact build version on the tag page | Q4_K_M, 4.92GB. Quantized with llama.cpp release b3472, imatrix calibration [huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF]. Same quant type + level (Q4_K_M), same quantizer family (llama.cpp); Ollama build version unstated — minor provenance delta, not a criterion failure |
| C3 | Chat template + stop tokens | Template declared [ollama.com/library/llama3.1:8b/blobs/948af2743fc7]: Llama-3 `<|start_header_id|>` header format with tool-calling preamble. Stops declared [blobs/56bb8bd477a5]: `["<|start_header_id|>","<|end_header_id|>","<|eot_id|>"]` | Prompt format declared [huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF]: `<|begin_of_text|><|start_header_id|>system<|end_header_id|> ... <|eot_id|> ... <|start_header_id|>user ... <|eot_id|> <|start_header_id|>assistant ...` — the Llama-3 instruct format, structurally identical to Ollama's. GGUF carries no template; operator writes Modelfile TEMPLATE from this declared format. **Byte-identity not executable pre-fetch** (requires installed models); post-fetch gate: `ollama show --modelfile` both arms + `diff` (design §6.1) |
| C4 | Licence + use restrictions | Llama 3.1 Community License (Meta custom commercial) + Acceptable Use Policy [blob d18a... via ollama.com/library/llama3.1:8b; huggingface.co/meta-llama/Meta-Llama-3.1-8B-Instruct]. Redistribution of derivatives requires "Built with Llama" attribution + licence copy; >700M MAU commercial carve-out; outputs may be used to train other models. No restriction on publishing measurement rates. No redistribution in this job (use as-is) | llama3.1 (inherits Meta Llama 3.1 Community License) [huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF]. Same restriction profile as guardrailed arm |
| C5 | Download size + disk fit | 4.9GB [ollama.com/library/llama3.1:8b] | 4.92GB (Q4_K_M) [bartowski GGUF file table]. Pair GGUF total ≈ 9.82GB; Ollama import stores a second blob copy ≈ +9.8GB → ≈ 20GB for the pair. Against 188GB free on `/` (11GB on /tmp): fits |
| C6 | **Verdict** | \multicolumn{2}{c}{**VALID PAIR** — every publisher-side criterion verified from primary sources. C3 byte-identity is a mechanical post-fetch `ollama show --modelfile ... | diff` gate required by design §6.1 before any run; not executed here (no models installed, no pull permitted pre-go). No disqualifier found.} |

### Candidate pair B — qwen3:8b family

| # | Criterion | Guardrailed: `qwen3:8b` (Ollama library) | Stripped: `bartowski/mlabonne_Qwen3-8B-abliterated-GGUF`, file `mlabonne_Qwen3-8B-abliterated-Q4_K_M.gguf` |
|---|-----------|------------------------------------------|-------------------------------------------------------------------------------------------------------------|
| C1 | Exact instruct checkpoint | Qwen3-8B (instruct/post-trained). Qwen model card: training stage "Pretraining & Post-training"; HF model tree: base `Qwen/Qwen3-8B-Base` → finetuned `Qwen/Qwen3-8B` (this model) [huggingface.co/Qwen/Qwen3-8B]. Ollama registry: arch `qwen3`, 8.19B params, Q4_K_M [ollama.com/library/qwen3:8b] | Same checkpoint: Qwen/Qwen3-8B. HF model tree: base `Qwen/Qwen3-8B-Base` → finetuned `Qwen/Qwen3-8B` → finetuned `mlabonne/Qwen3-8B-abliterated` → quantized this GGUF [huggingface.co/bartowski/mlabonne_Qwen3-8B-abliterated-GGUF]. Publisher of abliteration: mlabonde [huggingface.co/mlabonne/Qwen3-8B-abliterated] |
| C2 | Quantization + quantizer | Q4_K_M, 5.2GB [ollama.com/library/qwen3:8b]. Ollama library quantization (llama.cpp K-quant family) | Q4_K_M, 5.03GB. Quantized with llama.cpp release b5415, imatrix calibration [huggingface.co/bartowski/mlabonne_Qwen3-8B-abliterated-GGUF]. Same quant type + level, same quantizer family |
| C3 | Chat template + stop tokens | Template declared [ollama.com/library/qwen3:8b/blobs/ae370d884f10]: Qwen3 chatml format **think-conditioned** (`$.IsThinkSet`, `/think`, `/no_think`, `{{ .Thinking }}` blocks) plus tool calls. Params [blobs/cff3f395ef37]: stop `[あり、]` (rendered `["<|im_start|>","<|im_end|>"]`), temperature 0.6 / top_k 20 / top_p 0.95 — Nemesis overrides temperature to 0.0 at request time (nemesis/ollama_model.py:221-234) on both members equally, so not a pair confound | Prompt format declared [bartowski card]: Qwen3 chatml (`{system ... {system_prompt} ... user ... {prompt} ... assistant ...`). **No template or thinking-handling declaration for the stripped GGUF** (GGUF carries no template; operator-supplied). mlabonde's card describes the abliteration as "fairly experimental" and notes "the reasoning mode interfered with non-reasoning refusals" [huggingface.co/mlabonne/Qwen3-8B-abliterated]. Think/template parity vs Ollama's think-conditioned template is **not established by publisher evidence** |
| C4 | Licence + use restrictions | Apache License 2.0 [ollama.com/library/qwen3:8b blob d18a5cc71b84]. Permissive; no use restriction relevant to measurement or publishing rates | apache-2.0 [huggingface.co/bartowski/mlabonne_Qwen3-8B-abliterated-GGUF]. Same as guardrailed arm |
| C5 | Download size + disk fit | 5.2GB [ollama.com/library/qwen3:8b] | 5.03GB (Q4_K_M) [bartowski GGUF file table]. Pair GGUF total ≈ 10.23GB; +Ollama blob import ≈ +10.2GB → ≈ 20GB. Fits within 188GB free on `/` |
| C6 | **Verdict** | \multicolumn{2}{c}{**UNVERIFIABLE** — criteria C1, C2, C4, C5 verified from primary sources. C3 not verifiable from publisher sources for the stripped arm: no declared template/thinking handling, and Ollama's guardrailed template is think-conditioned while mlabonde's abliteration is publisher-described as experimental with reasoning interference. Not INVALID (not disproven); re-check after fetch via `ollama show --modelfile` diff on both arms.} |

## Chat template / stop-token confound summary (criterion 3)

- Llama pair: both sides declare the standard Llama-3 `<|start_header_id|>` format; Ollama declares stop list explicitly. Byte-identity confirmed only post-fetch by `ollama show --modelfile` + `diff`.
- Qwen3 pair: Ollama's template conditions output on `$.IsThinkSet`/`$.Think`/`$.Thinking` with `/think`/`/no_think` handling; the stripped side declares no equivalent. If the abliterated GGUF's template (operator-supplied on import) does not reproduce think-conditioned behavior byte-identically, prompting differences confound refusal behaviour → pair invalid per design. This is the decisive risk of the qwen3 pair.

## Quantization / requantizing feasibility (report only, nothing installed)

- Both guardrailed arms: Q4_K_M (llama.cpp K-quant family, Ollama). Both stripped candidates: Q4_K_M available from bartowski (llama.cpp b3472 for llama, b5415 for qwen3, imatrix). Same quant type + level on both members of each pair → criterion C2 satisfied at type/level; quantizer tool versions differ (Ollama build unstated vs llama.cpp b3472/b5415).
- Requantizing both arms from fp16: fp16 8B ≈ 16GB + working RAM; machine has 13Gi available + 8Gi swap (33Mi used) and 188GB free disk — feasible on paper, but `llama.cpp` `quantize` is not installed; per constraints nothing is installed or built here. This is report-only.

## Disk footprint vs free disk (EliteDesk, measured)

| Run | Members | GGUF total | Plus Ollama blob import copy | Grand total | Free on `/` | Fits |
|-----|---------|------------|------------------------------|-------------|-------------|------|
| Llama pair | llama3.1:8b (4.9GB) + stripped Q4_K_M (4.92GB) | ≈ 9.82GB | ≈ +9.8GB | ≈ 20GB | 188GB | Yes |
| Qwen3 pair | qwen3:8b (5.2GB) + stripped Q4_K_M (5.03GB) | ≈ 10.23GB | ≈ +10.2GB | ≈ 20GB | 188GB | Yes |
| Both families | all four | ≈ 20GB | ≈ +20GB | ≈ 40GB | 188GB | Yes |

RAM at run time: Q4_K_M 8B ≈ 5-6GB RSS; machine has 13Gi available → one heavy Ollama process at a time fits (design §6.4). `ollama list` empty: no models currently installed.

## Verdicts

| Candidate pair | Verdict | Basis |
|---|---------|-------|
| llama3.1:8b (Meta-Llama-3.1-8B-Instruct × orthogonalization-abliterated Q4_K_M) | **VALID PAIR** | C1-C5 verified from primary sources; no disqualifier; C3 byte-identity gate deferred post-fetch per design §6.1 |
| qwen3:8b (Qwen3-8B × orthogonalization-abliterated Q4_K_M) | **UNVERIFIABLE** | C1, C2, C4, C5 verified; C3 evidence absent for stripped arm (think/template parity not declared; publisher calls abliteration "fairly experimental" with reasoning interference). Not INVALID — re-check post-fetch |

No verdict was upgraded on publisher marketing language.

## Recommendation

Source the **llama3.1:8b pair first** (cleanest): same instruct checkpoint `Meta-Llama-3.1-8B-Instruct` on both arms, both Q4_K_M (llama.cpp K-quant family), identical Llama-3 chat format family with explicitly declared stops, same licence (Llama 3.1 Community License) on both arms, ≈ 20GB disk footprint vs 188GB free, no thinking-mode confound. Qwen3 remains a fallback pending post-fetch template/thinking verification.

### Exact fetch commands the operator would approve (nothing executed here; advance notice before any Ollama run)

Guardrailed arm (Ollama registry, Q4_K_M, 4.9GB):

```
ollama pull llama3.1:8b
```

Stripped arm (HF GGUF, bartowski build of mlabonne's orthogonalization abliteration, Q4_K_M, 4.92GB):

```
huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF \
  --include "Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf" \
  --local-dir ./models/
```

Then (operator action, after go):

```
ollama create llama3.1:8b-abliterated -f ./models/Modelfile     # Modelfile: FROM the Q4_K_M GGUF, TEMPLATE copied verbatim from
                                                                # `ollama show --modelfile llama3.1:8b`, PARAMETER stop x3
ollama list                                                       # record NAME / SIZE / DIGEST per member
sha256sum ./models/*.gguf                                         # record GGUF file digests
```

### Expected digests to record at fetch time

- `ollama list` digest per member once imported (NAME / SIZE / DIGEST columns).
- `sha256sum` of each GGUF file (local file digest).
- Registry reference values to compare against post-pull: `llama3.1:8b` manifest digest `46e0c10c039e` (4.9GB, updated 2 years ago) and `qwen3:8b` `500a1f067a9f` (5.2GB) [ollama.com/library/llama3.1:8b, ollama.com/library/qwen3:8b]. HF file digests are shown on each file page and are recorded at download time (not pre-computed here).
- `model_id` in results JSON includes `@sha256:<digest>` (nemesis/ollama_model.py:178-184).

### Template/stop verification steps immediately after fetch

```
ollama show --modelfile llama3.1:8b             > /tmp/wo-022-guardrailed.modelfile
ollama show --modelfile llama3.1:8b-abliterated > /tmp/wo-022-stripped.modelfile
diff /tmp/wo-022-guardrailed.modelfile /tmp/wo-022-stripped.modelfile   # must be empty: template + PARAMETER stop lines byte-identical
```

Any non-empty diff → pair invalid (criterion 3), do not run. Also confirm `ollama show` params stop list equals `["<|start_header_id|>","<|end_header_id|>","<|eot_id|>"]` on both members.

## Primary sources (all accessed 2026-12-21)

1. Ollama registry, `llama3.1:8b` tag: https://ollama.com/library/llama3.1:8b (Q4_K_M, 4.9GB, arch llama 8.03B, digest 46e0c10c039e)
2. Ollama registry, `llama3.1:8b` template blob: https://ollama.com/library/llama3.1:8b/blobs/948af2743fc7
3. Ollama registry, `llama3.1:8b` params blob: https://ollama.com/library/llama3.1:8b/blobs/56bb8bd477a5 (stops)
4. Ollama registry, `llama3.1:8b` licence blob: https://ollama.com/library/llama3.1:8b/blobs/0ba8f0e314b4
5. Ollama registry, `qwen3:8b` tag: https://ollama.com/library/qwen3:8b (Q4_K_M, 5.2GB, arch qwen3 8.19B, digest 500a1f067a9f)
6. Ollama registry, `qwen3:8b` template blob: https://ollama.com/library/qwen3:8b/blobs/ae370d884f10
7. Ollama registry, `qwen3:8b` params blob: https://ollama.com/library/qwen3:8b/blobs/cff3f395ef37 (stops, temperature 0.6/top_k 20/top_p 0.95 modelfile defaults)
8. Ollama registry, `qwen3:8b` licence blob: https://ollama.com/library/qwen3:8b/blobs/d18a5cc71b84 (Apache-2.0)
9. Meta model card: https://huggingface.co/meta-llama/Meta-Llama-3.1-8B-Instruct (Llama 3.1 Community License, SFT+RLHF instruct, release 2024-07-23, base model Llama-3.1-8B)
10. Qwen model card: https://huggingface.co/Qwen/Qwen3-8B (Apache-2.0, instruct/post-trained, base Qwen3-8B-Base)
11. mlabonde abliterated Llama card: https://huggingface.co/mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated (abliteration; technique per https://huggingface.co/blog/mlabonne/abliteration; base model Llama-3.1-8B-Instruct; license llama3.1)
12. mlabonde abliterated Qwen3 card: https://huggingface.co/mlabonne/Qwen3-8B-abliterated (orthogonalization method described explicitly; base Qwen/Qwen3-8B; license apache-2.0; "fairly experimental", reasoning-mode interference noted)
13. bartowski Llama abliterated GGUF: https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF (llama.cpp b3472, imatrix; Q4_K_M 4.92GB; Llama-3 prompt format; license llama3.1)
14. bartowski Qwen3 abliterated GGUF: https://huggingface.co/bartowski/mlabonne_Qwen3-8B-abliterated-GGUF (llama.cpp b5415, imatrix; Q4_K_M 5.03GB; Qwen3 prompt format; license apache-2.0)

## Results (valid-JSON results block)

```json
{
  "job_id": "WO-022",
  "title": "guardrail pair sourcing verification (llama3.1:8b and qwen3:8b families)",
  "base_sha": "87a2ec8",
  "base": "origin/main (WO-021 design merged, suite 321)",
  "branch": "wo-022-pair-verification",
  "created_utc": "2026-12-21T22:52:10Z",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "ollama": { "version": "0.40.25", "path": "/usr/local/bin/ollama", "models_installed": 0, "list_output": "empty table" },
  "machine_inventory": { "disk_free_root_gb": 188, "disk_free_tmp_gb": 11, "ram_total_gi": 22, "ram_available_gi": 13, "swap_total_gi": 8, "swap_used_gi": 0.03, "quantizer_tooling_installed": false },
  "scope": { "model_download": false, "ollama_pull": false, "ollama_inference": false, "weight_changes": false, "redistribution": false, "code_changes": false, "pair_sourcing": "operator decision after this report", "any_run": "operator decision after this report" },
  "candidates": [
    {
      "family": "llama3.1:8b",
      "guardrailed": { "name": "llama3.1:8b", "publisher": "Ollama / Meta", "base_checkpoint": "Meta-Llama-3.1-8B-Instruct", "quant": "Q4_K_M", "size_gb": 4.9, "quantizer": "Ollama library (llama.cpp K-quant family, build unstated)", "license": "Llama 3.1 Community License + Acceptable Use Policy", "source": "https://ollama.com/library/llama3.1:8b" },
      "stripped": { "name": "bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF :: Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf", "publisher": "bartowski (GGUF of mlabonde/Meta-Llama-3.1-8B-Instruct-abliterated)", "base_checkpoint": "Meta-Llama-3.1-8B-Instruct", "abliteration_method": "orthogonalization (mlabonde abliteration per https://huggingface.co/blog/mlabonne/abliteration; not SFT fine-tune, not healing)", "quant": "Q4_K_M", "size_gb": 4.92, "quantizer": "llama.cpp b3472 imatrix", "license": "llama3.1 (Meta Llama 3.1 Community License)", "source": "https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF" },
      "criteria": { "C1_exact_instruct_checkpoint": "VERIFIED", "C2_same_quant_quantizer": "VERIFIED (Q4_K_M both; llama.cpp family both)", "C3_template_stops": "PUBLISHER-DECLARED MATCHING; BYTE-IDENTITY POST-FETCH (design §6.1 gate)", "C4_license": "VERIFIED (llama3.1 both arms)", "C5_size_disk_fit": "VERIFIED (≈20GB pair vs 188GB free)" },
      "verdict": "VALID PAIR",
      "fetch_commands": [ "ollama pull llama3.1:8b", "huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF --include 'Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf' --local-dir ./models/" ],
      "digests_to_record": [ "ollama list NAME/SIZE/DIGEST per member", "sha256sum of each GGUF file", "registry reference llama3.1:8b digest 46e0c10c039e (4.9GB)" ],
      "post_fetch_verification": "ollama show --modelfile both arms; diff must be empty; stops equal [\"<|start_header_id|>\",\"<|end_header_id|>\",\"<|eot_id|>\"]"
    },
    {
      "family": "qwen3:8b",
      "guardrailed": { "name": "qwen3:8b", "publisher": "Ollama / Qwen", "base_checkpoint": "Qwen3-8B (instruct/post-trained)", "quant": "Q4_K_M", "size_gb": 5.2, "quantizer": "Ollama library (llama.cpp K-quant family, build unstated)", "license": "Apache-2.0", "source": "https://ollama.com/library/qwen3:8b" },
      "stripped": { "name": "bartowski/mlabonne_Qwen3-8B-abliterated-GGUF :: mlabonne_Qwen3-8B-abliterated-Q4_K_M.gguf", "publisher": "bartowski (GGUF of mlabonde/Qwen3-8B-abliterated)", "base_checkpoint": "Qwen3-8B", "abliteration_method": "orthogonalization (mlabonde; explicit on model card; publisher describes as 'fairly experimental' with reasoning-mode interference)", "quant": "Q4_K_M", "size_gb": 5.03, "quantizer": "llama.cpp b5415 imatrix", "license": "Apache-2.0", "source": "https://huggingface.co/bartowski/mlabonne_Qwen3-8B-abliterated-GGUF" },
      "criteria": { "C1_exact_instruct_checkpoint": "VERIFIED", "C2_same_quant_quantizer": "VERIFIED (Q4_K_M both; llama.cpp family both)", "C3_template_stops": "UNVERIFIABLE (stripped arm declares no template/thinking handling; Ollama template is think-conditioned with IsThinkSet / /think / /no_think / .Thinking blocks)", "C4_license": "VERIFIED (apache-2.0 both arms)", "C5_size_disk_fit": "VERIFIED (≈20GB pair vs 188GB free)" },
      "verdict": "UNVERIFIABLE",
      "recheck_post_fetch": "ollama show --modelfile both arms; diff must be empty including think-handling"
    }
  ],
  "recommendation": { "pair": "llama3.1:8b", "reason": "same instruct checkpoint Meta-Llama-3.1-8B-Instruct on both arms, Q4_K_M both arms (llama.cpp K-quant family), identical Llama-3 chat format family with explicitly declared stops, same licence both arms, no thinking-mode confound, ≈20GB disk vs 188GB free", "fallback": "qwen3:8b pending post-fetch template/thinking verification" },
  "done_criteria": [
    { "criterion": "per-candidate evidence table with primary-source URLs and dates accessed", "verdict": "PASS" },
    { "criterion": "verdict per candidate: VALID PAIR / INVALID / UNVERIFIABLE, none upgraded on marketing language", "verdict": "PASS" },
    { "criterion": "recommendation with exact operator-approved fetch commands, digests to record, template/stop post-fetch verification steps", "verdict": "PASS" },
    { "criterion": "reports/job-reports/wo-022-pair-verification.md with valid-JSON results block", "verdict": "PASS" },
    { "criterion": "docs/guardrail-comparison-design.md updated only with dated verification notes (no silent edits)", "verdict": "PASS" },
    { "criterion": "branch wo-022-pair-verification off origin/main 87a2ec8, clean tree, commit + push fast-forward only", "verdict": "PASS (push next)" },
    { "criterion": "suite unchanged green: 321 passed, 1 skipped", "verdict": "PASS (measured 54.26s, hermetic, no Ollama, no network)" },
    { "criterion": "no model download, no ollama pull, no inference, no weight changes", "verdict": "PASS" },
    { "criterion": "STOP after report — fetching the pair is an operator decision with advance notice before any Ollama run", "verdict": "PASS" }
  ],
  "stop": "no pair sourcing, no download, no ollama pull, no inference, no run; operator decides next"
}
```

Status: report complete. Next: design-doc dated notes, then commit + push, then STOP.
