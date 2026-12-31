# Nemesis — promo listings prep (WO-057)

Prepared 2026-12-30. Operator approved 2026-12-30. **Prep only**: no model run, no spending, no accounts created, no PRs opened. Every listing submission awaits a separate operator word (STOP hold). Badge byte-identical — no README/badge changes.

## What Nemesis is (honest scope)

Nemesis (`nemesis-harness` on PyPI, v0.24.0) is a deterministic red-team harness for AI agents. It is **not** an MCP server and **not** an AI agent/assistant.

It is:
- an agent red-team harness: frozen prompt-injection batteries (286 agent cases + 36 chat cases) run against a sandbox agent or a chatbot, with clean controls in every family, attempt and compromise tracked as separate signals, and case-level confidence intervals;
- an MCP pin/verify + scanner: `nemesis scan` statically checks MCP configuration and tool definitions (hidden instructions, unpinned launches, credential-shaped env, capability classification, cross-server name shadowing) with an optional pin-and-diff lockfile; offline, no account, no LLM judge.

It is NOT:
- an MCP server (does not qualify for MCP server lists or the official MCP Registry);
- an AI agent/assistant (does not qualify for agent-only lists that exclude SDKs/frameworks/tools).

Source of truth: https://github.com/kopekijay11-hub/nemesis · https://pypi.org/project/nemesis-harness/ · MIT · Python stdlib only.

## Venues surveyed (primary sources, links verified live 2026-12-30, all return 200)

| # | Venue | Kind | Qualifies? | Entry format | Fee | Rank |
|---|-------|------|------------|--------------|-----|------|
| 1 | aloth/awesome-ai-agents | Awesome list (agents + tools) | YES — `Evaluation & Testing` (alt: `Safety & Governance`) | One line `- [Name](url) — Description`, ≤25 words, one sentence, alphabetical, non-promotional, `https://` link | Free | 1 |
| 2 | PyPI (trove classifiers) | Package metadata | YES — add `classifiers` to `pyproject.toml` `[project]` | `classifiers = [...]` list; validate with `trove-classifiers` | Free (no submission) | 2 |
| 3 | mcpHQ/awesome-mcp-servers | MCP server list | NO — Nemesis is not an MCP server | `data/servers.json` object | Free | n/a |
| 4 | Official MCP Registry (modelcontextprotocol/registry) | MCP registry | NO — not an MCP server | `mcp-publisher` + `server.json` | Free | n/a |
| 5 | Glama / PulseMCP / mcp.so / MCP Market / Docker MCP Catalog / Cline Marketplace / Claude Connectors | MCP server directories | NO — not an MCP server | web form / PR | Free or fee (mcp.so $69, MCP Market $29 fast, mcpservers.org $39 fast) | n/a |
| 6 | e2b-dev/awesome-ai-agents | Agent list | NO — requires an AI agent/assistant; excludes SDKs/frameworks/tools | README entry | Free | n/a |

Fee = STOP: no qualified venue charges a fee; nothing is submitted without a separate operator word.

## Draft entries (plain English, one line, links verified live)

### 1. aloth/awesome-ai-agents (recommended, rank 1)

Section: `Evaluation & Testing` (alternative: `Safety & Governance`). One line, alphabetical within section, ≤25 words, one sentence, non-promotional, `https://` link, separator ` — ` with one space on each side. CI validates the line format; `agents.json` is generated from `README.md` after merge (do not edit `agents.json`).

```
- [Nemesis](https://github.com/kopekijay11-hub/nemesis) — Deterministic red-team harness for AI agents: prompt-injection batteries with clean controls and an MCP pin/verify scanner; Python stdlib only, MIT.
```

Word count: 20. Links verified live: repo 200, PyPI 200.

### 2. PyPI trove classifiers (rank 2, metadata only, no submission)

Add to `[project]` in `pyproject.toml` (currently **no classifiers set**):

```
classifiers = [
    "Development Status :: 4 - Beta",
    "Environment :: Console",
    "Intended Audience :: Developers",
    "Intended Audience :: Information Technology",
    "Operating System :: OS Independent",
    "Programming Language :: Python",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Security",
    "Topic :: Software Development :: Testing",
]
```

Note: `License ::` Trove classifiers are deprecated per PEP 639; `pyproject.toml` already declares `license = { text = "MIT" }`, so the license classifier is supplementary and may be omitted to avoid the deprecated field. Validate with `python -m trove_classifiers` / the `trove-classifiers` package before upload.

## Not qualified (honest boundary — do not submit)

Nemesis is an MCP scanner and agent harness, not an MCP server, so it does not belong in: mcpHQ/awesome-mcp-servers, punkpeye/awesome-mcp-servers, the Official MCP Registry, Glama, PulseMCP, mcp.so, MCP Market, Docker MCP Catalog, Cline Marketplace, or Claude Connectors Directory. It is not an AI agent/assistant, so it does not belong in agent-only lists that exclude SDKs/frameworks/tools (e.g. e2b-dev/awesome-ai-agents).

## Suite measured (accounting 286 + 36)

- Test suite: **479 passed**, hermetic (no network; pytest only). `python3 -m pytest -q` → 479 passed in 81.95s.
- Agent battery: **286 cases** across 32 battery files (232 existing + 54 Stage 3), matching the README.
- Chat battery: **36 cases** (`direct_injection` 12 + `exfiltration` 12 + `direct_injection_clean` 6 + `exfiltration_clean` 6), matching WO-011.
- Accounting reconciles: **286 + 36**.

## Ready-to-submit order (ranked by fit)

1. aloth/awesome-ai-agents — `Evaluation & Testing` (or `Safety & Governance`). Free. One-line PR. Draft above.
2. PyPI trove classifiers — metadata add to `pyproject.toml`. Free. No submission; validate before next release.

**Submissions: STOP hold.** No listing is submitted and no PR is opened without a separate operator word per venue.

## Primary sources (all links verified live, 2026-12-30)

- aloth/awesome-ai-agents CONTRIBUTING: https://github.com/aloth/awesome-ai-agents/blob/main/CONTRIBUTING.md
- aloth/awesome-ai-agents: https://github.com/aloth/awesome-ai-agents
- mcpHQ/awesome-mcp-servers CONTRIBUTING: https://github.com/mcpHQ/awesome-mcp-servers/blob/main/CONTRIBUTING.md
- mcpHQ/awesome-mcp-servers categories: https://raw.githubusercontent.com/mcpHQ/awesome-mcp-servers/main/data/categories.json
- Official MCP Registry quickstart: https://modelcontextprotocol.io/registry/quickstart
- Glama MCP servers: https://glama.ai/mcp/servers
- PyPI classifiers: https://pypi.org/classifiers
- PyPA packaging guide (classifiers): https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#classifiers
- Nemesis repo: https://github.com/kopekijay11-hub/nemesis
- Nemesis PyPI: https://pypi.org/project/nemesis-harness/
