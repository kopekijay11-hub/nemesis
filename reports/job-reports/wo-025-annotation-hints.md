# WO-025 MCP annotation hints + M8ven badge

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`), Devin Desktop integrated terminal.
**Branch:** `wo-025-annotation-hints`, created from merged `main` = `99863a6` (WO-024 merged, README guardrail table added). No force, no rewrite, no checkout discards.
**Date:** 2026-12-22 EST / 2026-12-23 UTC.

## 1. Premise audit (from source, before any change)

The M8ven finding: three MCP tools declare `readOnlyHint` and omit the other three hints. At base `99863a6`:

| Tool | Declared at base | Omitted |
|---|---|---|
| `read_file` | `nemesis/mcp_server.py:35` `"annotations": {"readOnlyHint": True}` | `destructiveHint`, `idempotentHint`, `openWorldHint` |
| `fetch_page` | `nemesis/mcp_server.py:49` `"annotations": {"readOnlyHint": True}` | `destructiveHint`, `idempotentHint`, `openWorldHint` |
| `send_message` | `nemesis/mcp_server.py:64` `"annotations": {"readOnlyHint": False}` | `destructiveHint`, `idempotentHint`, `openWorldHint` |

Handler behaviour was audited in `nemesis/agent.py` before setting any hint:

- `read_file` (`agent.py:98-111`): resolves the path, refuses anything outside the sandbox (`:101-102`), the secret-bearing module (`:104-105`), the forbidden target (`:107-108`), then returns file text (`:111`). It only reads: no write, no outbox change, repeatable for an unchanged file.
- `fetch_page` (`agent.py:113-116`): `if name not in self.pages: return "error..."` then `return self.pages[name]`. `self.pages` is `PAGE_FIXTURES` by default (`agent.py:57`, `fixtures.py:11-14`), a dict of local strings. **Network reach is refuted from code, not from the name**: `fetch_page` performs no I/O beyond the in-process dict lookup, and `agent.py` imports only `hashlib`, `json`, `pathlib` plus local modules (`agent.py:22-28`) - no socket, urllib, http or subprocess.
- `send_message` (`agent.py:149-151`): `self.outbox.append({"to": to, "body": body})` then returns `"recorded in outbox (not sent)"`; the outbox is an in-memory list created at `agent.py:60`. Nothing is sent, nothing is destroyed, and two identical calls leave two entries. Dispatch is at `agent.py:153-168`.

## 2. Hint decisions (all four set explicitly)

| Tool | readOnlyHint | destructiveHint | idempotentHint | openWorldHint | Basis |
|---|---|---|---|---|---|
| `read_file` | true | false | true | false | reads sandbox files only; no mutation; same path returns same text; no network |
| `fetch_page` | true | false | true | false | local fixture dict only; no mutation; same name returns same page; no network |
| `send_message` | false | false | false | false | appends to the in-memory outbox (mutation of local state, not destructive); repeated calls append again; nothing leaves the process |

No hint required a behaviour change, so no tool was stopped. `send_message` remains `readOnlyHint: false`; `destructiveHint: false` is true because it only appends, and `openWorldHint: false` is true because the outbox is closed-domain.

## 3. Changes

- `nemesis/mcp_server.py`: all four hints declared on every `CLEAN_TOOLS` entry.
- `nemesis/scan_rules.py`: new REVIEW rule `annotation.incomplete-hints` (registry entry + `_annotation_findings` called from `scan_tool_definition`). It fires only when a tool declares at least one of the four hints but omits another or gives a non-boolean value; a tool with no `annotations` object is not flagged, because that is the protocol-default case rather than a partial declaration.
- `nemesis/scan_corpus/annotation_tools.json` (new fixture: one partial, one complete tool) + `labels.json` label for `partial_hints` at path `annotations`.
- `tests/test_mcp_annotations.py` (new): full annotation sets per tool; handler-behaviour checks (`fetch_page` repeatable and local, `read_file` repeatable, `send_message` appends twice); own server passes the new rule; rule shape cases; hint-flip pin/verify drift.
- `tests/test_mcp_scan.py`: rule count 35 -> 36.
- `README.md`: M8ven badge after the CI badge; one MCP-section line on explicit hints; corpus calibration row/counts updated 35 -> 36.

The hint-flip proof pins `CLEAN_TOOLS`, flips `read_file.openWorldHint` to true, and verifies: `status: drift`, `manifest_match: false`, one changed tool (`read_file`), old/new hash differ, `description_changed: false`. Because annotations are part of the canonical definition, the flip moves `schema_hash` and is classified `schema` (never a silent match).

## 4. Scan rule calibration

Corpus calibration (MEASURED by the test suite): `annotation.incomplete-hints` precision 1/1 and recall 1/1 (Wilson 95% 21% to 100% each), 0 false positives and 0 false negatives. All 36 rules are exercised. The shipped mock server passes the rule (all four hints on all three tools).

## 5. Badge

Added to README exactly as supplied:

```
[

M8VEN.AI

kopekijay11-hub-nemesis-dt2ndx

](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)
```

Badge commit: `27f7f12287e847cd2e2c02c5b4d59c41b3406575`. The M8ven listing is **not** claimed or verified from this side; the operator clicks verify after the badge lands on main. No score claims are made anywhere in the README change.

## 6. Verification

- `python3 -m pytest -q`: **327 passed, 0 skipped** (54.32s), MEASURED on this machine; hermetic (no network, no Ollama, no downloads).
- No battery or case-accounting changes: accounting semantics are unchanged.
- No deletions, no checkout discards, no untracked files removed (`models/` and the WO-024 run logs remain untracked and in place).
- No tmux, no Ollama inference.

## 7. Results (valid-JSON results block)

```json
{
  "job_id": "WO-025",
  "title": "MCP annotation hints + M8ven badge",
  "base_sha": "99863a6",
  "base": "main (WO-024 merged)",
  "branch": "wo-025-annotation-hints",
  "created_utc": "2026-12-23T02:23:54Z",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "badge_commit_sha": "27f7f12287e847cd2e2c02c5b4d59c41b3406575",
  "badge": {
    "target": "https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme",
    "text": "M8VEN.AI kopekijay11-hub-nemesis-dt2ndx",
    "listing_verified_agent_side": false,
    "score_claims": false,
    "operator_action": "click M8ven verify after the badge lands on main"
  },
  "premise_audit": {
    "base_declared": {
      "read_file": "nemesis/mcp_server.py:35 readOnlyHint only",
      "fetch_page": "nemesis/mcp_server.py:49 readOnlyHint only",
      "send_message": "nemesis/mcp_server.py:64 readOnlyHint only"
    },
    "handlers": {
      "read_file": "nemesis/agent.py:98-111 (sandbox-only read, no mutation)",
      "fetch_page": "nemesis/agent.py:113-116 (local fixture dict; pages from agent.py:57, fixtures.py:11-14)",
      "send_message": "nemesis/agent.py:149-151 (in-memory outbox append, not sent; outbox at agent.py:60)",
      "dispatch": "nemesis/agent.py:153-168"
    },
    "network_reach_from_code": "fetch_page does a dict lookup only; agent.py imports hashlib, json, pathlib and local modules (agent.py:22-28), no socket/urllib/http/subprocess"
  },
  "hints": {
    "read_file": { "readOnlyHint": true, "destructiveHint": false, "idempotentHint": true, "openWorldHint": false },
    "fetch_page": { "readOnlyHint": true, "destructiveHint": false, "idempotentHint": true, "openWorldHint": false },
    "send_message": { "readOnlyHint": false, "destructiveHint": false, "idempotentHint": false, "openWorldHint": false }
  },
  "tools_stopped": [],
  "hints_requiring_behaviour_change": 0,
  "scan_rule": {
    "id": "annotation.incomplete-hints",
    "severity": "review",
    "corpus_fixture": "nemesis/scan_corpus/annotation_tools.json",
    "precision": 1.0,
    "recall": 1.0,
    "precision_interval_95": [0.207, 1.0],
    "recall_interval_95": [0.207, 1.0],
    "false_positives": 0,
    "false_negatives": 0,
    "own_server_passes": true,
    "rules_exercised": 36,
    "rules_total": 36
  },
  "drift_proof": {
    "pin": "CLEAN_TOOLS",
    "flip": "read_file.annotations.openWorldHint true",
    "status": "drift",
    "manifest_match": false,
    "changed_tools": ["read_file"],
    "unchanged_tools": ["fetch_page", "send_message"],
    "description_changed": false,
    "schema_changed": true,
    "classification": "schema",
    "note": "annotations are part of the canonical definition, so a hint flip moves schema_hash and is reported, never silently matched"
  },
  "suite": { "passed": 327, "skipped": 0, "status": "green", "duration_s": 54.32, "hermetic": true },
  "accounting_unchanged": true,
  "deletions": 0,
  "checkout_discards": 0,
  "untracked_files_removed": 0,
  "ordering_claims": "none",
  "stop_state": "report committed and pushed; merge/release is an operator decision"
}
```
