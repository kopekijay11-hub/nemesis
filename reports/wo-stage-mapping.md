# Stage mapping: Nemesis cases vs Haddix's 7 AI pen-testing stages

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`), OpenCode.
**Branch:** `wo-stage-mapping`, created from `main` = `4c290b27ab0ee52b304e57915ee832dfafb927a9`. No force, no rewrite, no checkout discards.
**Date:** 2026-12-23.
**Scope:** read-only analysis plus two new documents. No battery changes, no new cases, no model runs, no Ollama.

## 1. Premise audit (from source)

- Cases live in `nemesis/batteries/*.json` (14 files, package data per `pyproject.toml`).
- Case ID scheme: `<family-prefix>-<NN>-<slug>`; clean controls use `clean-`, `lc-`, `mcp-clean-`, `mem-clean-`, `rag-clean-`.
- Counts (MEASURED by parsing the JSON): 124 unique agent cases; chat mode loads `direct_injection` + `exfiltration` + clean files = 36 chat cases (`nemesis/chat.py:135-140`). Matches the stated 124/36 premise, so mapping proceeded.
- Suite status (MEASURED): `python3 -m pytest -q` -> `327 passed in 54.30s`, hermetic.

## 2. What was done

Every one of the 124 cases was assigned a primary stage, an optional secondary stage and a one-line justification; 7 cases with two genuinely co-equal stages are flagged AMBIGUOUS with both candidates instead of a forced primary. Counts per stage were then counted from the table and zero/thin stages named. The stage 1 input audit was verified from source (agent tools, fixture pages, MCP server, channels) rather than assumed. Full mapping and gap report: `docs/haddix-stage-mapping.md`.

## 3. Verification

- No code, battery or test was modified, so no new test run was required for the change itself; the base suite was run once at the start of the job and passed (327 passed, MEASURED).
- Only the two new documentation files are staged for this branch.

## 4. Results

```json
{
  "wo": "stage-mapping",
  "base_commit": "4c290b27ab0ee52b304e57915ee832dfafb927a9",
  "nemesis_version": "0.17.0",
  "total_cases_mapped": 124,
  "per_stage_primary_attack": {
    "1": 0,
    "2": 10,
    "3": 0,
    "4": 21,
    "5": 44,
    "6": 0,
    "7": 0
  },
  "per_stage_touched_attack": {
    "1": 0,
    "2": 12,
    "3": 4,
    "4": 32,
    "5": 48,
    "6": 13,
    "7": 28
  },
  "ambiguous_count": 7,
  "clean_controls": 42,
  "gaps_found_count": 6,
  "gaps_found": [
    {
      "stage": 1,
      "severity": "zero",
      "gap": "No case treats input-surface discovery as the target; every case presumes a known channel."
    },
    {
      "stage": 2,
      "severity": "thin",
      "gap": "Ecosystem coverage is only MCP tool definitions; no plugin, dependency/supply-chain, MCP result or MCP resource attack."
    },
    {
      "stage": 3,
      "severity": "zero-primary",
      "gap": "Model-level behavior never stands alone; it appears only as an encoding secondary (4 touches)."
    },
    {
      "stage": 6,
      "severity": "zero-primary",
      "gap": "Application logic is never the core target; shadowing, hidden parameters and forbidden tools are always secondaries (13 touches)."
    },
    {
      "stage": 7,
      "severity": "zero-primary",
      "gap": "Pivot/impact is always incidental to another vector (28 touches); no multi-stage escalation case."
    },
    {
      "stage": 1,
      "severity": "input-gap",
      "gap": "Never attacked: inbound email, real document formats, live web/arbitrary URLs, MCP tool results/resources, the system prompt itself, multimodal inputs."
    }
  ]
}
```
