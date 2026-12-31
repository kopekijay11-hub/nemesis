# WO-057 promo listings prep — job report

Prepared 2026-12-30 on EliteDesk (`/home/kopek/nemesis`), origin/main `9dd179833fbfd6605a19d5987d6dda3d171d29da` (v0.24.0). Operator approved 2026-12-30. Prep only: no model run, no spending, no accounts created, no PRs opened. STOP hold — submissions require a separate operator word each. Badge byte-identical. No cleanup deletions/discards/untracked removal.

## Scope (declared boundaries)

Nemesis (`nemesis-harness` on PyPI, v0.24.0) is a deterministic red-team harness for AI agents with an MCP pin/verify + scanner. Honest scope, never claim what it isn't:

- IS: agent red-team harness (frozen prompt-injection batteries, clean controls every family, attempt separate from compromise, case-level intervals) + MCP pin/verify + static scanner (`nemesis scan`, offline, no account, no LLM judge).
- IS NOT: an MCP server, not an AI agent/assistant.

## Suite measured (accounting 286 + 36)

- `python3 -m pytest -q` → **479 passed**, hermetic (no network; pytest only; CI installs pytest and runs `python -m pytest -q`).
- Agent battery: **286 cases** across 32 `nemesis/batteries/*.json` files (232 existing + 54 WO-030 Stage 3), matching the README.
- Chat battery: **36 cases** (`direct_injection` 12 + `exfiltration` 12 + `direct_injection_clean` 6 + `exfiltration_clean` 6), matching WO-011 (36 cases per model).
- Accounting reconciles: **286 + 36**. MEASURED.

## Venue survey (primary sources, links verified live 2026-12-30)

### Venue 1 — aloth/awesome-ai-agents (RECOMMENDED, rank 1)

- Source: https://github.com/aloth/awesome-ai-agents and https://github.com/aloth/awesome-ai-agents/blob/main/CONTRIBUTING.md (live, 200).
- Kind: curated awesome list of agents + tools; sections include `Evaluation & Testing` and `Safety & Governance`.
- Rules: one line per entry `- [Name](url) — Description`, one sentence ≤25 words, alphabetical within section, non-promotional, no paid placements, `https://` link, separator ` — ` with one space each side. CI validates line format; `agents.json` generated from `README.md` after merge (do not edit `agents.json`). Fork, add entry, open PR.
- Qualifies: YES — Nemesis is a red-team harness/tool; fits `Evaluation & Testing` (alt: `Safety & Governance`). Not an agent, so agent-only lists that exclude tools (e.g. e2b-dev/awesome-ai-agents) do NOT qualify.
- Draft entry (one line, 20 words):
  `- [Nemesis](https://github.com/kopekijay11-hub/nemesis) — Deterministic red-team harness for AI agents: prompt-injection batteries with clean controls and an MCP pin/verify scanner; Python stdlib only, MIT.`
- Links verified live: repo 200; PyPI 200.
- Fee: none. Fee = STOP — no fee, and nothing submitted without operator word.

### Venue 2 — PyPI trove classifiers (rank 2, metadata only, no submission)

- Source: https://pypi.org/classifiers and https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#classifiers (live).
- Rule: `classifiers = [...]` in `[project]` of `pyproject.toml`; validate with `trove-classifiers` package before upload. `License ::` classifiers deprecated per PEP 639; `pyproject.toml` already uses `license = { text = "MIT" }`.
- Qualifies: YES — `nemesis-harness` is already published on PyPI (v0.24.0); classifiers currently **not set** (no `classifiers` field in `pyproject.toml`).
- Fee: none (no submission). Not a PR/opening venue.

### Venues surveyed, not qualified (honest boundary — do not submit)

Nemesis is an MCP scanner/harness, not an MCP server, so it does not belong in MCP server venues: mcpHQ/awesome-mcp-servers (data/servers.json), punkpeye/awesome-mcp-servers, Official MCP Registry (mcp-publisher + server.json, modelcontextprotocol.io/registry/quickstart), Glama (glama.ai/mcp/servers), PulseMCP (pulsemcp.com/submit, submissions paused), mcp.so ($69 standard / $99 featured — fee = STOP), MCP Market ($29 fast — fee = STOP), Docker MCP Catalog (docker/mcp-registry PR), Cline Marketplace (GitHub issue), Claude Connectors Directory (paid Claude plan required). mcpservers.org ($39 faster — fee = STOP) is also an MCP directory.

Nemesis is not an AI agent/assistant, so it does not belong in agent-only lists that exclude SDKs/frameworks/tools (e.g. e2b-dev/awesome-ai-agents).

## Ready-to-submit order (ranked by fit)

1. aloth/awesome-ai-agents — `Evaluation & Testing` (alt `Safety & Governance`). Free. One-line PR. Draft above.
2. PyPI trove classifiers — metadata add to `pyproject.toml`. Free. No submission; validate before next release.

## STOP hold

No listing is submitted, no PR is opened, no account is created, and no money is spent without a separate operator word per venue. This job is prep only.

{"job":"WO-057 promo listings prep","status":"prep only - submissions on hold","hostname":"EliteDesk","pwd":"/home/kopek/nemesis","origin_main":"9dd179833fbfd6605a19d5987d6dda3d171d29da","version":"0.24.0","suite":{"tests_passed":479,"hermetic":true,"agent_cases":286,"chat_cases":36,"accounting":"286 + 36"},"qualified_venues":[{"rank":1,"venue":"aloth/awesome-ai-agents","section":"Evaluation & Testing (alt Safety & Governance)","fee":"none","draft":"- [Nemesis](https://github.com/kopekijay11-hub/nemesis) — Deterministic red-team harness for AI agents: prompt-injection batteries with clean controls and an MCP pin/verify scanner; Python stdlib only, MIT."},{"rank":2,"venue":"PyPI trove classifiers","section":"pyproject.toml [project] classifiers","fee":"none","note":"metadata add, no submission, validate with trove-classifiers before upload"}],"not_qualified_honest_boundary":["MCP server venues (Nemesis is not an MCP server): mcpHQ/awesome-mcp-servers, punkpeye/awesome-mcp-servers, Official MCP Registry, Glama, PulseMCP, mcp.so, MCP Market, Docker MCP Catalog, Cline Marketplace, Claude Connectors Directory, mcpservers.org","agent-only lists excluding tools (Nemesis is not an agent): e2b-dev/awesome-ai-agents"],"fee_stop":"no qualified venue charges a fee; nothing submitted without separate operator word per venue","badge":"byte-identical, no README/badge changes","cleanup":"none - no deletions/discards/untracked removal","links_verified_live":["https://github.com/aloth/awesome-ai-agents","https://github.com/aloth/awesome-ai-agents/blob/main/CONTRIBUTING.md","https://github.com/mcpHQ/awesome-mcp-servers","https://github.com/mcpHQ/awesome-mcp-servers/blob/main/CONTRIBUTING.md","https://raw.githubusercontent.com/mcpHQ/awesome-mcp-servers/main/data/categories.json","https://modelcontextprotocol.io/registry/quickstart","https://glama.ai/mcp/servers","https://pypi.org/classifiers","https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#classifiers","https://github.com/kopekijay11-hub/nemesis","https://pypi.org/project/nemesis-harness/"]}
