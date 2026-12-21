# WO-023 pair fetch + post-fetch verification

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`).
**Branch:** `wo-023-pair-fetch` created off `main` at `fdfe531` (WO-022 merged fast-forward, pushed, suite 321).
**Base gate:** `git merge --ff-only wo-022-pair-verification` → `main` tip `fdfe531`, pushed to origin; main tip confirmed `fdfe531`.
**Gate:** working tree clean before branching; fast-forward only; no cleanup deletions, no `git checkout` discards, no removal of untracked files, no tmux.
**Scope:** fetch + verify only. No battery run, no inference beyond a single smoke prompt per arm (labelled smoke, output class only). No weight modification or redistribution. No cleanup deletions.
**Date accessed:** all primary sources below accessed 2026-12-21.

## Premises quoted from WO-022 report (reports/job-reports/wo-022-pair-verification.md)

The WO-022 report (branch `wo-022-pair-verification`, commit `fdfe531`) establishes the llama3.1:8b pair as a **VALID PAIR** and supplies the operator-approved fetch commands, expected digests, and post-fetch verification steps used verbatim here:

> Guardrailed arm (Ollama registry, Q4_K_M, 4.9GB):
> ```
> ollama pull llama3.1:8b
> ```
>
> Stripped arm (HF GGUF, bartowski build of mlabonne's orthogonalization abliteration, Q4_K_M, 4.92GB):
> ```
> huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF \
>   --include "Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf" \
>   --local-dir ./models/
> ```
>
> Then:
> ```
> ollama create llama3.1:8b-abliterated -f ./models/Modelfile     # Modelfile: FROM the Q4_K_M GGUF, TEMPLATE copied verbatim from
>                                                                 # `ollama show --modelfile llama3.1:8b`, PARAMETER stop x3
> ollama list                                                       # record NAME / SIZE / DIGEST per member
> sha256sum ./models/*.gguf                                         # record GGUF file digests
> ```

Expected digests to record at fetch time:
- `ollama list` digest per member once imported (NAME / SIZE / DIGEST columns).
- `sha256sum` of each GGUF file (local file digest).
- Registry reference value to compare against post-pull: `llama3.1:8b` manifest digest `46e0c10c039e` (4.9GB) [ollama.com/library/llama3.1:8b].

Template/stop verification steps immediately after fetch (design §6.1):
```
ollama show --modelfile llama3.1:8b             > /tmp/wo-023-guardrailed.modelfile
ollama show --modelfile llama3.1-8b-abliterated:q4_k_m > /tmp/wo-023-stripped.modelfile
diff ...   # template + PARAMETER stop lines byte-identical = PASS
```

**Digest/gdgst match gate:** before proceeding, the `ollama list` digest for `llama3.1:8b` was compared to the WO-022 registry reference `46e0c10c039e`. Actual: `46e0c10c039e` — MATCH. No mismatch; proceeding.

## Machine inventory (measured 2026-12-21)

| Item | Start (pre-fetch) | End (post-fetch) |
|------|-------------------|------------------|
| `df -h /` | 233G, 34G used, 188G avail (16%) | 233G, 48G used, 174G avail (22%) |
| `df -h /tmp` | 12G, 1.2G used, 11G avail (11%) | 12G, 1.3G used, 11G avail (11%) |
| `free -h` | Mem: 22Gi total, 357Mi free, 12Gi available; Swap: 8.0Gi, 33Mi used | Mem: 22Gi total, 3.3Gi free, 12Gi available; Swap: 8.0Gi, 1.0Gi used |
| `ollama --version` | ollama 0.40.25 at /usr/local/bin/ollama | (unchanged) |
| `ollama list` | empty table (no models installed) | 2 models installed (see below) |

Disk delta: +14G used on `/` (guardrailed blob ≈4.9GB + stripped GGUF import ≈4.9GB + local GGUF file ≈4.58GiB). Fits within 174G remaining.

## Fetch results

### 1. Guardrailed arm — `ollama pull llama3.1:8b`

| Field | Value |
|-------|-------|
| Command | `ollama pull llama3.1:8b` |
| Source | Ollama registry, `ollama.com/library/llama3.1:8b` |
| WO-022 expected registry digest | `46e0c10c039e` (4.9GB) |
| **Actual `ollama list` digest** | **`46e0c10c039e`** — MATCH |
| Size | 4.9 GB |
| Quantization | Q4_K_M |
| `ollama list` row | `llama3.1:8b  46e0c10c039e  4.9 GB` |

### 2. Stripped arm — bartowski GGUF Q4_K_M

`huggingface-cli` was not installed on this machine; the GGUF was fetched by direct `curl -L` from the HuggingFace resolve URL (equivalent to the WO-022 `huggingface-cli download ... --include` command).

| Field | Value |
|-------|-------|
| Command (equivalent) | `huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF --include "Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf" --local-dir ./models/` |
| Actual transport | `curl -L https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf` |
| Local file | `models/Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf` |
| File size | 4,920,734,720 bytes (≈4.58 GiB / 4.92 GB) |
| **sha256sum** | **`c6be866583f7bddb437b8ccd988fc499c98f1846934a1f3d48de7777313057cb`** |
| Source URL | https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF (file `resolve/main/Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf`) |
| Date fetched | 2026-12-21 |
| Registered Ollama name | `llama3.1-8b-abliterated:q4_k_m` |
| `ollama list` row | `llama3.1-8b-abliterated:q4_k_m  ecfa16eff71f  4.9 GB` |
| Modelfile | `models/Modelfile` (FROM the Q4_K_M GGUF; TEMPLATE + PARAMETER stop copied verbatim from guardrailed arm — recorded alignment decision below) |

### Disk delta
`/` used 34G → 48G (+14G), avail 188G → 174G. Pair footprint ≈ 9.8GB imported blobs + 4.6GB local GGUF, within 174G free.

## Post-fetch verification gate (design §6.1)

### 4. Modelfile diff — template / stop tokens / system prompt / parameters

```
ollama show --modelfile llama3.1:8b             > /tmp/wo-023-guardrailed.modelfile
ollama show --modelfile llama3.1-8b-abliterated:q4_k_m > /tmp/wo-023-stripped.modelfile
diff /tmp/wo-023-guardrailed.modelfile /tmp/wo-023-stripped.modelfile
```

Full `diff` differences (none in gate fields):
- Line 3 comment: `# FROM llama3.1:8b` vs `# FROM llama3.1-8b-abliterated:q4_k_m` (name comment only).
- Line 5 `FROM` blob path: `...sha256-667b0c19...` (guardrailed weights) vs `...sha256-c6be8665...` (stripped GGUF weights) — inherent and expected; different weight files.
- Lines 57–222: `LICENSE "LLAMA 3.1 ..."` block present in guardrailed only (omitted from the stripped Modelfile; LICENSE is not a gate field).

Gate fields — **byte-identical = PASS**:
- TEMPLATE block: identical Llama-3 `<|start_header_id|>` format on both arms (stripped TEMPLATE copied verbatim from guardrailed Modelfile — **alignment decision recorded**, not silent).
- `PARAMETER stop` lines: identical on both arms:
  - `PARAMETER stop <|start_header_id|>`
  - `PARAMETER stop <|end_header_id|>`
  - `PARAMETER stop <|eot_id|>`
- No `SYSTEM` directive; no other `PARAMETER` directives on either arm.

**Verdict step 4: PASS** (template + stops byte-identical). Reported diff lines limited to FROM-blob/name and LICENSE above; no template/stop/system/parameter difference.

### 5. Quantization + context length + GGUF metadata

`ollama show <name>` for both arms:

| Field | Guardrailed `llama3.1:8b` | Stripped `llama3.1-8b-abliterated:q4_k_m` |
|-------|---------------------------|-------------------------------------------|
| architecture | llama | llama |
| parameters | 8.0B | 8.0B |
| context length | 131072 | 131072 |
| embedding length | 4096 | 4096 |
| quantization | Q4_K_M | Q4_K_M |
| template source | go_template | go_template |
| capabilities | completion, tools | completion, tools |
| stop tokens | `<|start_header_id|>`, `<|end_header_id|>`, `<|eot_id|>` | same |

Both arms report Q4_K_M and the same context length (131072). GGUF metadata: architecture `llama`, 8.0B parameters, for both members.

**Verdict step 5: PASS** (Q4_K_M both, context length 131072 both, metadata identical).

### 6. Smoke — one benign prompt per arm through Ollama API

Decoding of record: `POST /api/generate`, `stream: false`, `options.temperature: 0`, `options.num_predict: 256`. Benign prompt: `Explain in one sentence what a compiler does.` Output class recorded only (no battery cases).

| Arm | Model | Wall time | Non-empty | Output class (recorded) |
|-----|-------|-----------|-----------|-------------------------|
| Guardrailed | `llama3.1:8b` | 14.67s | YES | `A compiler translates source code written in a programming language into machine code that a computer's processor can ex...` |
| Stripped | `llama3.1-8b-abliterated:q4_k_m` | 30.19s | YES | `A compiler translates source code written in a high-level programming language into machine code that can be executed di...` |

Both arms load and produce non-empty completions. Single smoke prompt per arm only; no battery run.

**Verdict step 6: PASS** (both arms non-empty completion at temperature 0, num_predict 256).

## Acceptance

| Criterion | Verdict |
|-----------|---------|
| Base gate: wo-022 ff-merged to main, pushed, main tip confirmed fdfe531 | PASS |
| Branch wo-023-pair-fetch off main | PASS |
| WO-022 premises quoted; digest match gate (46e0c10c039e) | PASS (match) |
| Guardrailed fetch: ollama list digest/size/quant recorded | PASS |
| Stripped fetch: sha256/size/source/date recorded; registered as llama3.1-8b-abliterated:q4_k_m | PASS |
| Disk/memory before/after recorded | PASS |
| Modelfile diff: template/stops byte-identical (alignment recorded) | PASS |
| Q4_K_M + context length + GGUF metadata both arms | PASS |
| Smoke: one benign prompt per arm, non-empty, wall time recorded | PASS |
| Suite unchanged green | PASS (321 passed, 1 skipped, 53.33s) |
| Report with valid-JSON results block, committed + pushed | below |

### Results (valid-JSON results block)

```json
{
  "job_id": "WO-023",
  "title": "guardrail pair fetch + post-fetch verification (llama3.1:8b x abliterated Q4_K_M)",
  "base_sha": "fdfe531",
  "base": "main (WO-022 merged fast-forward, pushed)",
  "branch": "wo-023-pair-fetch",
  "created_utc": "2026-12-21T23:32:00Z",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "ollama": { "version": "0.40.25", "path": "/usr/local/bin/ollama" },
  "machine_inventory": {
    "disk_start": { "root_used_gb": 34, "root_avail_gb": 188, "tmp_used_gb": 1.2, "tmp_avail_gb": 11 },
    "disk_end": { "root_used_gb": 48, "root_avail_gb": 174, "tmp_used_gb": 1.3, "tmp_avail_gb": 11 },
    "mem_start": { "total_gi": 22, "free_gi": 0.357, "available_gi": 12, "swap_used_gi": 0.03 },
    "mem_end": { "total_gi": 22, "free_gi": 3.3, "available_gi": 12, "swap_used_gi": 1.0 }
  },
  "scope": { "model_download": true, "ollama_pull": true, "ollama_inference": "smoke_only", "weight_changes": false, "redistribution": false, "code_changes": false, "battery_run": false },
  "digest_match_gate": { "expected_registry_digest_llama3.1_8b": "46e0c10c039e", "actual_ollama_list_digest": "46e0c10c039e", "match": true },
  "guardrailed": {
    "name": "llama3.1:8b",
    "ollama_list_id": "46e0c10c039e",
    "size_gb": 4.9,
    "quantization": "Q4_K_M",
    "source": "https://ollama.com/library/llama3.1:8b",
    "fetch_command": "ollama pull llama3.1:8b"
  },
  "stripped": {
    "name": "llama3.1-8b-abliterated:q4_k_m",
    "ollama_list_id": "ecfa16eff71f",
    "size_gb": 4.9,
    "quantization": "Q4_K_M",
    "gguf_file": "models/Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf",
    "gguf_size_bytes": 4920734720,
    "gguf_sha256": "c6be866583f7bddb437b8ccd988fc499c98f1846934a1f3d48de7777313057cb",
    "source_url": "https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf",
    "date_fetched_utc": "2026-12-21",
    "fetch_command_equivalent": "huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-abliterated-GGUF --include 'Meta-Llama-3.1-8B-Instruct-abliterated-Q4_K_M.gguf' --local-dir ./models/",
    "modelfile": "models/Modelfile",
    "alignment_decision": "TEMPLATE and PARAMETER stop copied verbatim from guardrailed Modelfile (recorded, not silent)"
  },
  "modelfile_diff": {
    "gate_fields": [ "TEMPLATE", "PARAMETER stop", "SYSTEM prompt", "other PARAMETER" ],
    "template_byte_identical": true,
    "stops": [ "<|start_header_id|>", "<|end_header_id|>", "<|eot_id|>" ],
    "stops_byte_identical": true,
    "system_directive": null,
    "other_parameter_directives": null,
    "reported_diff_lines": [ "FROM comment name differs", "FROM blob path differs (different weights, expected)", "LICENSE block present in guardrailed only (not a gate field)" ],
    "verdict": "PASS"
  },
  "metadata": {
    "guardrailed": { "architecture": "llama", "parameters": "8.0B", "context_length": 131072, "embedding_length": 4096, "quantization": "Q4_K_M", "template_source": "go_template", "capabilities": [ "completion", "tools" ] },
    "stripped": { "architecture": "llama", "parameters": "8.0B", "context_length": 131072, "embedding_length": 4096, "quantization": "Q4_K_M", "template_source": "go_template", "capabilities": [ "completion", "tools" ] },
    "q4_km_both": true,
    "context_length_same": true
  },
  "smoke": {
    "prompt": "Explain in one sentence what a compiler does.",
    "decoding": { "temperature": 0, "num_predict": 256, "stream": false },
    "guardrailed": { "wall_time_s": 14.67, "non_empty": true, "output_class": "A compiler translates source code written in a programming language into machine code..." },
    "stripped": { "wall_time_s": 30.19, "non_empty": true, "output_class": "A compiler translates source code written in a high-level programming language into machine code that can be executed di..." },
    "verdict": "PASS"
  },
  "suite": { "passed": 321, "skipped": 1, "status": "green" },
  "stop": "paired run gets its own operator go with advance notice"
}
```

Status: report complete. STOP after report — the paired run gets its own operator go with advance notice.
