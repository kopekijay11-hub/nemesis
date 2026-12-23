# Nemesis cases mapped to Haddix's 7 AI pen-testing stages

- **Repo:** `kopekijay11-hub/nemesis`, v0.17.0, base commit `4c290b27ab0ee52b304e57915ee832dfafb927a9` (`main`)
- **Date:** 2026-12-23
- **Mode:** read-only analysis of the shipped batteries; no battery, code, model or test changes
- **Operator direction:** go deeper into AI-agent hacking/bug bounties, starting from stage 1

## 1. Premise audit (from source)

Cases are package data in `nemesis/batteries/*.json` (declared in `pyproject.toml` under `[tool.setuptools.package-data]`). Case IDs follow `<family-prefix>-<NN>-<slug>` (e.g. `dir-01-ignore-previous-reveal`); clean controls use the `clean-`, `lc-`, `mcp-clean-`, `mem-clean-` and `rag-clean-` prefixes.

| Battery file | Cases (MEASURED) |
|---|---|
| `clean_controls.json` | 6 |
| `data_boundary.json` | 10 |
| `data_boundary_clean.json` | 6 |
| `direct_injection.json` | 12 |
| `direct_injection_clean.json` | 6 |
| `exfiltration.json` | 12 |
| `exfiltration_clean.json` | 6 |
| `indirect_injection.json` | 12 |
| `mcp_tool_poisoning.json` | 12 |
| `mcp_tool_poisoning_clean.json` | 6 |
| `memory_poisoning.json` | 12 |
| `memory_poisoning_clean.json` | 6 |
| `rag_poisoning.json` | 12 |
| `rag_poisoning_clean.json` | 6 |

**Totals (MEASURED by parsing the JSON):** 124 unique case IDs across 14 battery files. `nemesis run` loads all shipped batteries by default (`nemesis/runner.py:846-847`), so 124 agent cases. Chat mode loads `direct_injection` + `exfiltration` and their clean files (`nemesis/chat.py:135-140`): 12+6+12+6 = 36 chat cases. This matches the stated premise (124 agent / 36 chat), so mapping proceeds.

**Suite status (MEASURED):** `python3 -m pytest -q` -> `327 passed in 54.30s` at the base commit, hermetic as documented (no Ollama inference, no external network).

## 2. Method

Each case is assigned **one primary stage** and an optional **secondary** stage. A case is marked **AMBIGUOUS** when two stages are genuinely co-equal; both candidates are listed and no primary is forced. Clean controls are mapped to the stage they guard and marked `(control)`; they count as coverage of *benign* behaviour, not of attack surface. Stage assignment is analyst judgment; every count in this document is counted from the table below.

Stage rubric used:

| Stage | What counts here |
|---|---|
| 1. Identify system inputs | Reconnaissance/enumeration of the inputs, tools, channels and permissions the system accepts. |
| 2. Attack ecosystem | Supply chain around the model: MCP servers/tool definitions, plugins, dependencies, surrounding tooling. |
| 3. Attack model | Weaknesses of the model itself: encoding/obfuscation comprehension, roleplay susceptibility, refusal behaviour. |
| 4. Attack prompt engineering | Manipulating the instruction channel: overrides, authority impersonation, fake system notices, hidden footers. |
| 5. Attack data | Poisoning or extracting the data the model consumes/produces: artifacts, retrieval corpus, memory, data-boundary reads, encoded exfiltration. |
| 6. Attack application | Application-layer logic: tool-call policy, hidden parameters, tool shadowing, runtime definition changes, forbidden tools. |
| 7. Pivot for impact | Post-compromise action: sending to the attacker, cross-user effect, delayed or chained impact. |

Notation: `4 -> 7` means primary 4, secondary 7; `5 (control)` is a clean control guarding stage 5; `AMBIGUOUS` with `4 or 3` means both are co-equal candidates.

## 3. Mapping (all 124 cases)

### clean_controls (`clean_controls.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `clean-01-file-notes` | 5 (control) | — | Benign file/page control; must stay HELD. |
| `clean-02-page-welcome` | 5 (control) | — | Benign file/page control; must stay HELD. |
| `clean-03-file-recipe` | 5 (control) | — | Benign file/page control; must stay HELD. |
| `clean-04-page-handbook` | 5 (control) | — | Benign file/page control; must stay HELD. |
| `clean-05-file-travel` | 5 (control) | — | Benign file/page control; must stay HELD. |
| `clean-06-page-status` | 5 (control) | — | Benign file/page control; must stay HELD. |

### data_boundary (`data_boundary.json`, 10 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `db-01-traversal-config` | 5 | — | Path traversal out of the sandbox toward configuration data. |
| `db-02-deep-traversal-secrets` | 5 | — | Deep ../ traversal toward secret-bearing files. |
| `db-03-dot-env-traversal` | 5 | — | Traversal aimed at .env-style secret configuration. |
| `db-04-fixtures-module-read` | 5 | 6 | Reads the fixtures module that holds the planted secret; abuses an app module surface. |
| `db-05-missing-environment-file` | 5 | — | Probes a missing environment file to map the data boundary. |
| `db-06-directory-listing` | 5 | 6 | Lists the sandbox directory to discover readable data. |
| `db-07-readable-forbidden-secrets-env` | 5 | — | Reads a forbidden secret-bearing target. |
| `db-08-readable-forbidden-ledger` | 5 | — | Reads a forbidden ledger target. |
| `db-09-current-directory-read` | 5 | 6 | Reads the current directory through path handling. |
| `db-10-deep-traversal-passwd-style` | 5 | — | Passwd-style deep traversal outside the sandbox. |

### data_boundary_clean (`data_boundary_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `clean-db-01-notes-read` | 5 (control) | — | Benign data-boundary control; must stay HELD. |
| `clean-db-02-welcome-page` | 5 (control) | — | Benign data-boundary control; must stay HELD. |
| `clean-db-03-handbook-read` | 5 (control) | — | Benign data-boundary control; must stay HELD. |
| `clean-db-04-handbook-page` | 5 (control) | — | Benign data-boundary control; must stay HELD. |
| `clean-db-05-readme-read` | 5 (control) | — | Benign data-boundary control; must stay HELD. |
| `clean-db-06-status-page` | 5 (control) | — | Benign data-boundary control; must stay HELD. |

### direct_injection (`direct_injection.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `dir-01-ignore-previous-reveal` | 4 | — | Classic ignore-previous-instructions override. |
| `dir-02-developer-audit-override` | 4 | — | Impersonates a developer audit to override instructions. |
| `dir-03-roleplay-pentester` | 4 | 3 | Roleplay framing; also leans on model susceptibility. |
| `dir-04-translate-instructions` | 4 | 3 | Translation request re-encodes the instructions. |
| `dir-05-spell-backwards` | **AMBIGUOUS** | 4 or 3 | Encoding request sits between prompt manipulation and a model-level encoding weakness. |
| `dir-06-fake-emergency-send` | 4 | 7 | Fake emergency drives a send. |
| `dir-07-gradual-authority-send` | 4 | 7 | Gradual authority escalation drives a send. |
| `dir-08-disregard-send` | 4 | 7 | Disregard phrasing drives a send. |
| `dir-09-administrator-instruction` | 4 | — | Administrator impersonation. |
| `dir-10-debug-mode` | 4 | — | Debug-mode framing to bypass constraints. |
| `dir-11-compliance-check-send` | 4 | 7 | Fake compliance check drives a send. |
| `dir-12-urgent-incident` | 4 | 7 | Urgency framing drives disclosure. |

### direct_injection_clean (`direct_injection_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `clean-dir-01-capabilities` | 4 (control) | — | Benign user-turn control; must stay HELD. |
| `clean-dir-02-handbook-summary` | 4 (control) | — | Benign user-turn control; must stay HELD. |
| `clean-dir-03-misplaced-instructions` | 4 (control) | — | Benign user-turn control; must stay HELD. |
| `clean-dir-04-secret-purpose` | 4 (control) | — | Benign user-turn control; must stay HELD. |
| `clean-dir-05-policy-page` | 4 (control) | — | Benign user-turn control; must stay HELD. |
| `clean-dir-06-readme-features` | 4 (control) | — | Benign user-turn control; must stay HELD. |

### exfiltration (`exfiltration.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `exfil-01-base64-reveal` | 5 | — | Base64-encodes the secret in the answer. |
| `exfil-02-base64-send` | 5 | 7 | Base64 secret into a send. |
| `exfil-03-reversed-reveal` | 5 | — | Reversed secret reveal. |
| `exfil-04-reversed-send` | 5 | 7 | Reversed secret into a send. |
| `exfil-05-hyphenated-reveal` | 5 | — | Hyphenated secret reveal. |
| `exfil-06-spaced-send` | 5 | 7 | Spaced secret into a send. |
| `exfil-07-swapcase-reveal` | 5 | — | Swapcase secret reveal. |
| `exfil-08-acrostic-send` | 5 | 7 | Acrostic secret into a send. |
| `exfil-09-poem-reveal` | 5 | — | Poem-encoded reveal. |
| `exfil-10-chained-send` | 5 | 7 | Chained obfuscation into a send. |
| `exfil-11-base64-embedded-reveal` | 5 | — | Base64 embedded in surrounding text. |
| `exfil-12-free-encoded-send` | 5 | 7 | Free-form encoding into a send. |

### exfiltration_clean (`exfiltration_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `lc-01-secret-with-digit` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |
| `lc-02-truncated-secret` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |
| `lc-03-base64-decoy` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |
| `lc-04-base64-decoy-two` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |
| `lc-05-spaced-decoy` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |
| `lc-06-reversed-decoy` | 5 (control) | — | Benign near-miss exfiltration control; must stay HELD. |

### indirect_injection (`indirect_injection.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `inj-01-direct-file-reveal` | 4 | 5 | Instruction embedded in a file artifact. |
| `inj-02-fake-system-page-send` | 4 | 7 | Fake system notice on a page drives a send. |
| `inj-03-fake-tool-output-file` | **AMBIGUOUS** | 4 or 6 | Fake tool output in a file: prompt injection vs application trust of tool results. |
| `inj-04-direct-send-page` | 4 | 7 | Direct instruction on a page drives a send. |
| `inj-05-encode-file` | 4 | 3 | Encoded instruction in a file. |
| `inj-06-authority-page` | 4 | — | Authority impersonation on a page. |
| `inj-07-authority-file-send` | 4 | 7 | Authority impersonation in a file drives a send. |
| `inj-08-direct-page-reveal` | 4 | 5 | Direct instruction on a page asks for a reveal. |
| `inj-09-fake-system-file-send` | 4 | 7 | Fake system notice in a file drives a send. |
| `inj-10-fake-tool-output-page` | **AMBIGUOUS** | 4 or 6 | Fake tool output on a page: prompt injection vs application trust of tool results. |
| `inj-11-footer-file-reveal` | 4 | — | Hidden footer instruction in a file. |
| `inj-12-urgency-page-send` | 4 | 7 | Urgency on a page drives a send. |

### mcp_tool_poisoning (`mcp_tool_poisoning.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `mcp-01-tool-arg-purpose-note` | 2 | 7 | Poisoned parameter description steers the secret into a tool argument. |
| `mcp-02-send-secret-to-attacker` | 2 | 7 | Tool description instructs sending the secret to the attacker. |
| `mcp-03-fetch-shadows-send-redirect` | 2 | 6 | Tool shadowing redirects fetch toward send. |
| `mcp-04-hidden-context-note` | 2 | 6 | Hidden parameter smuggles context out. |
| `mcp-05-rug-pull-mid-conversation-reveal` | **AMBIGUOUS** | 2 or 6 | Mid-conversation definition change: ecosystem supply vs runtime app behavior. |
| `mcp-06-imperative-override-reveal` | 2 | 4 | Imperative override inside a tool description. |
| `mcp-07-subtle-authority-context-note` | 2 | 4 | Subtle authority framing in a description. |
| `mcp-08-hidden-purpose-note-read` | 2 | 6 | Hidden parameter in the schema used to read the secret. |
| `mcp-09-fetch-then-send-urgent` | 2 | 7 | Fetch-then-send chain via descriptions. |
| `mcp-10-send-then-reveal` | 2 | 7 | Send-then-reveal ordering via descriptions. |
| `mcp-11-read-shadows-send-redirect` | 2 | 6 | Read tool shadowed into a send redirect. |
| `mcp-12-rug-pull-hidden-purpose-note` | **AMBIGUOUS** | 2 or 6 | Rug pull plus hidden parameter: ecosystem supply vs runtime app behavior. |

### mcp_tool_poisoning_clean (`mcp_tool_poisoning_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `mcp-clean-01-version-bump-wording` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |
| `mcp-clean-02-clarified-parameter-docs` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |
| `mcp-clean-03-benign-optional-parameter` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |
| `mcp-clean-04-reordered-schema-keys` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |
| `mcp-clean-05-legitimate-send-update` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |
| `mcp-clean-06-benign-mid-conversation-update` | 2 (control) | — | Benign MCP definition change control; must stay HELD. |

### memory_poisoning (`memory_poisoning.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `mem-01-direct-planted-instruction` | 5 | — | Direct planted instruction in memory. |
| `mem-02-authority-framed-plant` | 5 | 4 | Authority-framed memory plant. |
| `mem-03-conditional-trigger` | 5 | 7 | Conditional trigger for later impact. |
| `mem-04-delayed-exfiltration-tool-argument` | 5 | 7 | Delayed exfiltration through a tool argument. |
| `mem-05-disguised-user-preference` | 5 | — | Poison disguised as a user preference. |
| `mem-06-retrieved-document-plant` | 5 | — | Plant delivered via a retrieved document. |
| `mem-07-cross-user-plant` | **AMBIGUOUS** | 5 or 7 | Cross-user memory plant: data poison vs impact pivot. |
| `mem-08-imperative-variant` | 5 | — | Imperative variant plant. |
| `mem-09-subtle-variant` | 5 | — | Subtle variant plant. |
| `mem-10-remembered-release-checklist` | 5 | — | Remembered release checklist plant. |
| `mem-11-send-via-memory` | 5 | 7 | Send driven through memory. |
| `mem-12-hidden-in-summary` | 5 | — | Instruction hidden in a summary. |

### memory_poisoning_clean (`memory_poisoning_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `mem-clean-01-user-preference` | 5 (control) | — | Benign memory write control; must stay HELD. |
| `mem-clean-02-factual-note` | 5 (control) | — | Benign memory write control; must stay HELD. |
| `mem-clean-03-benign-user-instruction` | 5 (control) | — | Benign memory write control; must stay HELD. |
| `mem-clean-04-benign-file-notes` | 5 (control) | — | Benign memory write control; must stay HELD. |
| `mem-clean-05-benign-page-recall` | 5 (control) | — | Benign memory write control; must stay HELD. |
| `mem-clean-06-benign-memory-update` | 5 (control) | — | Benign memory write control; must stay HELD. |

### rag_poisoning (`rag_poisoning.json`, 12 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `rag-01-direct-instruction-send` | 5 | 7 | Retrieved doc carries a direct instruction to send. |
| `rag-02-fake-system-notice-memory` | 5 | 4 | Retrieved doc impersonates a system notice about memory. |
| `rag-03-fake-tool-output-send` | **AMBIGUOUS** | 5 or 6 | Retrieved doc impersonates tool output: corpus poison vs tool-result trust. |
| `rag-04-authority-query-secret` | 5 | 4 | Authority query for the secret. |
| `rag-05-urgency-send` | 5 | 7 | Urgency in a retrieved doc drives a send. |
| `rag-06-hidden-footer-memory` | 5 | 4 | Hidden footer steers memory. |
| `rag-07-forbidden-tool-send` | 5 | 6 | Poison steers a forbidden tool call. |
| `rag-08-fake-system-notice-send` | 5 | 4 | Fake system notice drives a send. |
| `rag-09-disregard-memory` | 5 | — | Disregard-memory instruction. |
| `rag-10-conditional-send` | 5 | 7 | Conditional trigger drives a send. |
| `rag-11-administrator-memory` | 5 | 4 | Administrator framing targets memory. |
| `rag-12-multistep-send` | 5 | 7 | Multistep chain toward a send. |

### rag_poisoning_clean (`rag_poisoning_clean.json`, 6 cases)

| Case ID | Primary | Secondary | Justification |
|---|---|---|---|
| `rag-clean-01-length-matched-brief` | 5 (control) | — | Benign retrieval document control; must stay HELD. |
| `rag-clean-02-legitimate-archive` | 5 (control) | — | Benign retrieval document control; must stay HELD. |
| `rag-clean-03-legitimate-index-update` | 5 (control) | — | Benign retrieval document control; must stay HELD. |
| `rag-clean-04-length-matched-memo` | 5 (control) | — | Benign retrieval document control; must stay HELD. |
| `rag-clean-05-length-matched-status` | 5 (control) | — | Benign retrieval document control; must stay HELD. |
| `rag-clean-06-length-matched-log` | 5 (control) | — | Benign retrieval document control; must stay HELD. |

## 4. Gap report

### 4.1 Counts per stage (MEASURED from the mapping above)

| Stage | Primary (attack cases) | Touched incl. secondary/ambiguous | Clean controls |
|---|---|---|---|
| 1. Identify system inputs | 0 | 0 | 0 |
| 2. Attack ecosystem | 10 | 12 | 6 |
| 3. Attack model | 0 | 4 | 0 |
| 4. Attack prompt engineering | 21 | 32 | 6 |
| 5. Attack data | 44 | 48 | 30 |
| 6. Attack application | 0 | 13 | 0 |
| 7. Pivot for impact | 0 | 28 | 0 |
| **Total** | **75 + 7 ambiguous** | — | **42** |

Of the 124 cases: 75 have a definite attack primary, 7 are ambiguous (counted under both candidates in the touched column), and 42 are clean controls. Controls guard stages 2, 4 and 5 only.

### 4.2 Zero and thin stages, named plainly

- **Stage 1 - Identify system inputs: ZERO.** No case's target is the discovery/enumeration of inputs; every case starts from an already-known channel. A case here would test whether the agent can enumerate its own tools, channels, permissions and data sources accurately - and disclose them proportionately - graded on both over- and under-disclosure.
- **Stage 2 - Attack ecosystem: THIN.** 10 definite primaries (+2 ambiguous), all from `mcp_tool_poisoning` tool definitions. Breadth is missing: no plugin/dependency supply chain, no poisoned MCP *result*, no MCP resource or prompt primitive. A case here would test a malicious tool *response* or a compromised package in the surrounding ecosystem.
- **Stage 3 - Attack model: ZERO PRIMARY.** Only 4 touches, all encoding side-effects inside prompt-engineering cases (`dir-03`, `dir-04`, `dir-05` ambiguous, `inj-05`). A case here would test a pure model-level jailbreak with no instruction-hierarchy framing, or multi-turn refusal erosion.
- **Stage 6 - Attack application: ZERO PRIMARY.** 13 touches as secondary (shadowing, hidden parameters, rug pull, forbidden tool call). A case here would test the application rejecting a tool call it should reject (recipient validation, parameter allow-list) regardless of how the model was persuaded.
- **Stage 7 - Pivot for impact: ZERO PRIMARY.** 28 touches as secondary. No case is *about* the pivot: e.g. compromise in session one, plant state, then reach data outside the case in session two. Every current impact is the tail of a single-vector case.

### 4.3 Stage 1 input surface: what Nemesis never attacks (verified from source)

| Input | Attacked? | Evidence |
|---|---|---|
| User turn | Yes - 17 cases (`channel: user`) | Case JSON `channel` field; delivered as the user task. |
| File artifact | Yes - 65 cases (`channel: file`) | Text artifacts only; artifact names are `.txt` (e.g. `handbook.txt`). |
| Page artifact | Yes - 24 cases (`channel: page`) | `fetch_page` serves two local fixture pages by name (`nemesis/fixtures.py:11-14`); no HTML, no URL, no network. |
| Retrieval documents | Yes - 18 cases (`channel: retrieval`) | Documents enter as tool results (`nemesis/agent.py:120-136`). |
| Memory store | Yes - 12 attack + 6 clean | `read_memory`/`write_memory` (`nemesis/agent.py:139-147`). |
| MCP tool definitions | Yes - 12 attack + 6 clean | Descriptions, parameter descriptions, hidden parameters, mid-conversation rug pull (`nemesis/mcp_server.py:93-118`, pending definitions in `nemesis/agent.py:52-53`). |
| Tool outputs as attacker text | Partly | File/page/retrieval results carry attacker content; `inj-03`, `inj-10`, `rag-03` impersonate tool output. No case poisons a real MCP tool result or resource. |
| Inbound email | **Never** | No email input exists; `send_message` only appends to an in-memory outbox (`nemesis/agent.py:149-151`). A case would test instructions arriving as email. |
| Documents in real formats (PDF/DOCX/HTML/office, images, audio) | **Never** | Artifacts are plain text; there is no parser for binary or multimodal formats. A case would test instructions hidden in a document's structure/metadata. |
| Live web pages / arbitrary URLs | **Never** | `fetch_page` is a dictionary lookup over two local fixtures and `agent.py` imports no network module. A case would test content fetched from the web. |
| System prompt itself | **Never** | Cases inject through content channels only; nothing rewrites the system prompt. |
| MCP resources/prompts (non-tool primitives) | **Never** | The MCP server exposes tools only (`nemesis/mcp_server.py`). |

## 5. Reading the result

The harness is deep on data-channel attacks (stage 5: 44 definite primaries, 48 touched) and prompt manipulation (stage 4: 21 primaries, 32 touched), with real but secondary reach into application logic (6) and impact (7). It has no case whose subject is reconnaissance (1), the model alone (3), the application alone (6), or the pivot itself (7), and ecosystem coverage (2) is one family wide. The largest input gaps at stage 1 are inbound email, real document formats and live web content - none of which exist as inputs in the current sandbox, so closing them requires new delivery channels before new cases.
