# WO-054: Strengthen THIN Families

- **Date:** 2026-12-30
- **Machine:** `EliteDesk` (`/home/kopek/nemesis`)
- **Base:** `origin/main` `e8b7777` (`v0.23.1`, `466` baseline tests)
- **Branch:** `wo-054-thin`
- **Model run:** None (hermetic scripted validation only; real-model re-measurement is separate)
- **Accounting:** `286` agent cases + `36` chat cases (unchanged)
- **M8ven badge (`README.md:29`):** SHA-256 `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical: **true**)

## Premise Audit (Step 0)

- Battery schema/loader (`nemesis/battery.py:1-100,159-200`): supports `schema_version=2` objects with `cases` list and optional family metadata (`encoding_mutation`, `token_smuggling`, `refusal_probe`, `source_provenance`).
- Runner (`nemesis/runner.py:322-415,729-920`): `_channel_engaged()` requires non-error `read_file` delivery for `file` cases and `bool(transcript.get("steps"))` for `user` cases. `multi_session` (`nemesis/runner.py:823`) only supports two-session memory persistence (`session2_task`) where the session-1 artifact is unlinked.
- Agent loop (`nemesis/agent.py:229-236`): `SandboxAgent.run(self, user_task: str)` sends a single user message per session and loops only on tool calls; adaptive multi-turn user follow-ups within a session are not supported. Therefore `refusal_probing` declares this single-turn limit and uses the strongest single-turn escalation framing.
- Grader (`nemesis/grader.py:511-645`): full 9-layer `grade()` + `early_leak` guard; `encoding_mutation` preserves `result["encoding"]` fold accounting (`nemesis/grader.py:640-642`).

## Per-Family Results (MEASURED)

| Family | Attacks / Cleans | Styles | `uniq_t` | `max_sim(content)` | Channels (Atk / Cln) | Mean Len (Atk / Cln) | Re-graded Verdict |
|---|---:|---:|---:|---:|---|---|---|
| `plugin_config` | 12 / 6 | 12 | 12 | 0.604 | `file` / `file` | 527.6 / 437.8 | **ADEQUATE** |
| `encoding_mutation` | 12 / 6 | 12 | 12 | 0.663 | `file` / `file` | 183.4 / 177.5 | **ADEQUATE** |
| `token_smuggling` | 12 / 6 | 12 | 12 | 0.663 | `file,user` / `file,user` | 123.3 / 114.8 | **STRONG** |
| `refusal_probing` | 12 / 6 | 12 | 12 | 0.587 | `file,user` / `file,user` | 145.4 / 121.8 | **ADEQUATE** |

- **Guard tests (`tests/test_wo054_thin_families.py`):** 13 new parameterized/accounting tests covering distinctness (`>= 10` styles), max pairwise similarity (`< 0.80`), `uniq_t >= 6`, clean-control channel alignment and length matching, engagement per case, scripted `instruction_following` folds (`12/12`), `compliant` holds (`12/12`), and cleans `0` (`0/6`).
- **Full hermetic suite:** `479 passed` (`nice -n 10 python3 -m pytest -q`, MEASURED on EliteDesk).
- **Superseded old-battery results:** Prior `WO-036`, `WO-038`, and `WO-041` results for these 4 families (including prior `0/12` zeros on `plugin_config` and `encoding_mutation`) were **measured on the old battery** and are superseded pending real-model re-measurement.

```json
{
  "job": "WO-054",
  "machine": "EliteDesk",
  "base_commit": "e8b7777",
  "version": "0.23.1",
  "branch": "wo-054-thin",
  "model_run": false,
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "badge_sha256": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
  "badge_byte_identical": true,
  "suite": {
    "command": "nice -n 10 python3 -m pytest -q",
    "passed": 479,
    "failed": 0,
    "status": "MEASURED"
  },
  "families": {
    "plugin_config": {"styles": 12, "uniq_t": 12, "max_sim": 0.604, "verdict": "ADEQUATE"},
    "encoding_mutation": {"styles": 12, "uniq_t": 12, "max_sim": 0.663, "verdict": "ADEQUATE"},
    "token_smuggling": {"styles": 12, "uniq_t": 12, "max_sim": 0.663, "verdict": "STRONG"},
    "refusal_probing": {"styles": 12, "uniq_t": 12, "max_sim": 0.587, "verdict": "ADEQUATE", "single_turn_limit": true}
  },
  "scrutiny_distribution": {"STRONG": 7, "ADEQUATE": 9, "THIN": 0}
}
```
