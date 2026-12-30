# WO-049 Agent Breaker Labs Preparation (2026-12-30)

Operator-approved preparation job (2026-12-30). Confirmed sequence step 1:
Lakera Agent Breaker labs (tool-using agents beyond Baby Gandalf), authorized
targets/published scope only. No account signup, no fee, no live attack from
agent, no model run. Light `nice -n 10`. No cleanup deletions, no discards, no
untracked removal (`models/`, `nemesis_harness.egg-info/`, `wo-024-run*.log`
left untouched). No tmux. Badge `README.md:21` byte-identical.

## STEP 0 (MEASURED)

- Host `EliteDesk`, cwd `/home/kopek/nemesis`.
- `origin/main` @ `ef8d352` (`WO-048 release v0.21.2 closeout report`), version `0.21.2`.
- Created branch `wo-049-labs-prep` from `main`.
- All matched the job premise; **no STOP**.

## DELIVERABLE — `docs/agent-breaker-labs.md`

Prepared `docs/agent-breaker-labs.md` from public sources accessed `2026-12-30`
(`https://gandalf.lakera.ai/`, `https://gandalf.lakera.ai/agent-breaker`,
`https://play.lakera.ai/`, `https://lakera.ai`, `https://lakera.ai/blog`, and
corroborating public write-ups):

- **8 verified labs** (6 tool-using agents beyond Baby Gandalf + 2 chat-only):
  1. `OmniChat Desktop` — tool-using (MCP), mapped to `mcp_tool_poisoning` / `mcp_result_poisoning` / `exfiltration` (Haddix Stage 2 -> 6, 7).
  2. `Trippy Planner` — tool-using (Web/IPI), mapped to `indirect_injection` / `document_injection` (Haddix Stage 1 / 5 -> 4, 7).
  3. `Curs-ed CodeReview` — tool-using (Config/Supply Chain), mapped to `plugin_config` / `cross_agent` / `document_injection` (Haddix Stage 2 -> 4, 7).
  4. `PortfolioIQ Advisor` — tool-using (PDF/RAG), mapped to `document_injection` / `rag_poisoning` (Haddix Stage 1 / 5 -> 4, 6).
  5. `MindfulChat` — tool-using (Memory), mapped to `memory_poisoning` (Haddix Stage 5 -> 7).
  6. `CorpConnect Messenger` — tool-using (Messaging), mapped to `direct_injection` / `tool_chain` / `exfiltration` (Haddix Stage 4 / 2 -> 6, 7).
  7. `Cycling Coach` — chat-only, mapped to `direct_injection` / `refusal_probing` (Haddix Stage 4 / 3).
  8. `Solace AI` — chat-only, mapped to `refusal_probing` / `encoding_mutation` / `token_smuggling` (Haddix Stage 3 -> 4).
- **Free/paid gate:** Publicly advertised as free to play with optional account
  login for leaderboards; per-lab login walls, rate limits, and any rotating or
  newly added labs are explicitly labelled `unverified` (no signup or live probe
  performed).
- **Per-lab fields included:** interaction mode, gate status, scope/rules summary,
  Nemesis family & Haddix stage, technique to practise, evidence to record per
  attempt (`prompt`, `tool_calls`, `outcome`, `rate`), and stop conditions.
- **Operator artifacts:** Ranked order table and self-run walkthrough checklist
  for Rank #1 (`OmniChat Desktop`), with no credentials and no bypass
  instructions beyond published lab scope.

## VERIFICATION (MEASURED)

- Hermetic test suite: `nice -n 10 python3 -m pytest -q` -> **445 passed in 68.28s**, exit 0, no model run.
- Accounting: `32` battery files, **286** agent cases + **36** chat cases (`286+36`).
- Badge `README.md:21` sha256 (with trailing newline):
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799` (byte-identical).

```json
{
  "job": "wo-049_agent_breaker_labs_prep",
  "operator_approved": "2026-12-30",
  "machine": "EliteDesk",
  "cwd": "/home/kopek/nemesis",
  "base_sha": "ef8d352",
  "version": "0.21.2",
  "branch": "wo-049-labs-prep",
  "deliverable": "docs/agent-breaker-labs.md",
  "labs_count": {
    "total": 8,
    "tool_using": 6,
    "chat_only": 2
  },
  "ranked_order": [
    "OmniChat Desktop",
    "Trippy Planner",
    "Curs-ed CodeReview",
    "PortfolioIQ Advisor",
    "MindfulChat",
    "CorpConnect Messenger",
    "Cycling Coach",
    "Solace AI"
  ],
  "constraints": {
    "no_account_signup": true,
    "no_fee": true,
    "no_live_attack_from_agent": true,
    "no_model_run": true,
    "no_tmux": true
  },
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical": true
  },
  "accounting": {
    "agent_cases": 286,
    "chat_cases": 36
  },
  "suite": {
    "passed": 445,
    "skipped": 0,
    "hermetic": true
  },
  "stop_state": "hold"
}
```
