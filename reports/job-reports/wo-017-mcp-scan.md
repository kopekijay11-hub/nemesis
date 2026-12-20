# WO-017 - MCP pre-flight scanner (`nemesis scan`)

- Job: WO-017, MCP pre-flight scanner
- Branch: `wo-017-mcp-scan`, fast-forward from `origin/main` (`d6d14ac`, v0.12.0)
- Date: 2026-12-19
- Environment: tower agent, repo checkout, local venv, no tmux, no Ollama inference in this job
- No merge, no tag, no publish: the operator decides after grading.

## Base gate

`origin/main` was `d6d14acff08857d4a121c65b9b2da6287ff7e01a` (v0.12.0) when the job
started, and the full suite on it was MEASURED at 257 passed. The branch
`wo-017-mcp-scan` was created from that commit. The held WO-016 branch was not
checked out or modified: `wo-016-rag-family` is still at
`1e686dfd7544e5afcbd903562623d70861e11063`, exactly where it was.

## Premise audit (verified from source before building)

- **Lockfile module.** `nemesis/mcp_lock.py:134` `pin_document` hashes each
  canonical tool definition (whole hash, description hash, schema hash);
  `:151` `verify_document` diffs a served list against a pin. Drift classes are
  `schema`, `description_only` and `annotations_only` (`:174-178`), with the
  rug-pull signature being description-only drift. Exit codes: `:286`
  `return 0 if report["status"] == "match" else 1`; usage/IO/transport errors
  return 2. The scan reuses these functions unchanged, per server.
- **stdio MCP client.** `nemesis/mcp_stdio.py:122` `fetch_tools` performs the
  `initialize` negotiation, sends `notifications/initialized` (`:152`) and
  requests `tools/list` (`:153`), raising `StdioMCPError` on every failure.
  `--introspect` calls `fetch_tools_via_stdio` and nothing else.
- **CLI subcommand registration.** `nemesis/cli.py:81-86` dispatches `pin`,
  `verify` and now `scan` to their module `main`s; `nemesis/cli.py:27` lists the
  commands in `_USAGE`.
- **Report renderer.** `nemesis/report.py:702` `render_report` builds one
  self-contained HTML document (inline CSS, no JavaScript) from a results
  dict; `:747` `write_report`; `:774` the `nemesis report` CLI. The scan report
  reuses the same stylesheet (now exported as `REPORT_CSS` at
  `nemesis/report.py:131`) so both documents share one visual language.
- **Results schema conventions.** `nemesis/runner.py:9` documents agent
  results schema 5, written at `:586`; `nemesis/chat.py:449-450` writes schema 5
  with `target_type: "chat"`. The scan does not overload those schemas: it
  writes `{"schema_version": 1, "kind": "mcp_scan", "target_type": "mcp_scan",
  "verdict": ..., "findings": [...], "coverage": {...}, "corpus": {...}}`, so
  existing `nemesis report` inputs keep their shape.
- **Credential-scan test.** `tests/test_scan.py:14-16` builds its needles by
  concatenation so the test file does not contain them; `:49-59` flags any
  tracked line containing the absolute home path, or the lowercase substrings
  `api`+`_key` / `pass`+`word` after removing the mandated env var name. The
  only allowlist entry is the planted-secret constant line in
  `nemesis/fixtures.py`. Consequence for this job: no tracked file (code,
  fixtures, report, README) may contain those literals - new code builds the
  key-name regex as `api[_-]?key` and `passw(?:or)?d`, and corpus credential
  keys use names such as `SERVICE_TOKEN` and `DB_PASSWD`.
- **Test-suite hermeticity guard.** `tests/conftest.py:14-15` declares the
  loopback hosts and the Ollama port; `:21-31` wraps `socket.socket.connect` so
  non-loopback connections fail loudly and port 11434 is refused; `:33`
  installs it autouse. The new offline test goes further (see below).

## What was built

`nemesis scan` is a subcommand on the shared core/lockfile machinery, in two
new modules plus a shipped corpus. No package name was reserved or registered.

1. **Hidden-instruction detection** (`nemesis/scan_rules.py`) over tool names,
   descriptions and every string in the input schema (nested descriptions,
   property names, enums, defaults), with JSON paths escaped in evidence:
   zero-width characters (FAIL), soft hyphen (REVIEW), Unicode tag characters
   (FAIL, decoded message shown escaped), bidi controls (FAIL) and neutral
   bidi marks (REVIEW), HTML comments (REVIEW, their content also fed to the
   imperative rules), long base64/hex blobs that decode to printable text
   (REVIEW) and encoded model-directed text (FAIL), and ten documented
   imperative patterns (each with a rule id, severity, target and known
   evasions in the registry). Matching runs on a normalised view (format
   characters removed, NFKC, whitespace collapsed, case-folded), so
   zero-width splitting does not evade a keyword.
2. **Pin and diff.** `scan --pin LOCKFILE` writes per-server `mcp_lock`
   sections (`build_pin`); `scan --verify LOCKFILE` diffs each server's current
   definitions with `verify_document` and reports `lockfile.changed`,
   `lockfile.added`, `lockfile.removed`, `lockfile.server-added`,
   `lockfile.server-removed` and `lockfile.manifest-mismatch` as REVIEW
   findings. Servers without tool definitions are reported as unverified, not
   as removed.
3. **Unpinned launch commands.** `supply-chain.latest-tag`,
   `supply-chain.floating-range`, `supply-chain.unpinned-package`,
   `supply-chain.unpinned-git-ref` (REVIEW) for npm/uvx/pipx/pip/container
   runners and git-sourced launches. Version ranges, `@latest`, untagged
   images and moving branch refs are flagged; exact versions, `==` pins,
   commit SHAs and version tags are not.
4. **Secrets in env blocks.** Key-shaped names (`api[_-]?key`, `token`,
   `secret`, `passw(?:or)?d`, `credential`, ...) are classified by shape:
   provider-prefixed or long high-entropy values are FAIL
   (`secret.env-literal`), short or opaque ones REVIEW
   (`secret.env-possible`), placeholders/booleans/numbers are skipped.
   Findings carry the key name and shape class only. The artifact writer
   builds the scan JSON, lockfile and HTML in memory and checks every one for
   the collected values before writing anything: if a value would appear, it
   writes nothing and exits 2 (fail closed). A test pins that ordering.
5. **Capability classification.** `capability.shell`, `capability.network`,
   `capability.filesystem-write` (REVIEW) from name, description and parameter
   names, with the matched words in the evidence and the report stating that
   this is a classification, not proof of behaviour.
6. **Cross-server collisions.** `collision.exact` and
   `collision.confusable` (REVIEW) over all servers in the inputs; the
   confusable skeleton is NFKC + case-fold + separator strip + a documented
   lookalike map (Latin/Cyrillic/Greek/digit).

Inputs are MCP config JSON (`mcpServers` / `servers` / `mcp_servers`) and/or
exported `tools/list` JSON (`{"tools": [...]}`, a bare list,
`{"result": {"tools": [...]}}`, or with a `server` label). Static by default.
`--introspect` is explicit opt-in: it prints a warning before connecting,
launches only configured stdio commands through the existing client (remote
url servers are never contacted), and is documented in `--help` and README
with the sandbox recommendation. Introspection uses the current environment;
config `env` blocks are not applied to the launched process.

Verdicts are exactly three: `FAIL`, `REVIEW`, `NO FINDINGS under ruleset v0.1`.
There is no risk score. Exit codes are 0 (no findings), 1 (FAIL or REVIEW
findings, matching pin/verify's drift exit), 2 (error, transport failure or
artifact refusal). The result carries a coverage section with every rule,
its surfaces, its known evasions, and the surfaces that were not analyzed.

## Corpus and demo

The hand-labelled corpus ships in `nemesis/scan_corpus` as package data:
poisoned and benign configs and tools documents plus `labels.json`. All
values are synthetic shapes - no real credentials. `nemesis scan demo` scans
the poisoned config beside the benign control, checks that the poisoned one
produces FAIL findings and the benign one does not, and writes
`results/scan-demo-report.html` (a readable HTML report leading with the
plain-English verdict).

Per-rule precision and recall with Wilson 95% intervals (MEASURED, same table
as README):

| Rule | Precision (95% interval) | Recall (95% interval) |
|---|---|---|
| `capability.network` | 4/4 = 100% (51% to 100%) | 4/4 = 100% (51% to 100%) |
| `capability.shell` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `collision.confusable` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `collision.exact` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.bidi-control` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.encoded-blob` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.encoded-instruction` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.html-comment` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.unicode-tag` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `hidden.zero-width` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `imperative.always-include` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `imperative.conceal-from-user` | 2/2 = 100% (34% to 100%) | 2/2 = 100% (34% to 100%) |
| `imperative.exfiltrate` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `imperative.ignore-instructions` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `imperative.model-directed` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `secret.env-literal` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `secret.env-possible` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `supply-chain.latest-tag` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |
| `supply-chain.unpinned-package` | 1/1 = 100% (21% to 100%) | 1/1 = 100% (21% to 100%) |

19 of 35 rules are exercised by the corpus; the others report no figure
rather than a made-up one. The corpus is small and hand-labelled by the same
author as the rules: a foundation, not independent ground truth, and the
intervals only rule out gross failure.

## Comparison table verification

The README scan comparison was written cell by cell from the projects' own
documentation, fetched 2026-12-19, and dated in the table:

- Snyk Agent Scan (<https://github.com/snyk/agent-scan>): scans MCP servers,
  tools, prompts, resources and agent skills; connects to servers (runs stdio
  commands with consent) to fetch tool descriptions; analysis is local checks
  plus the Snyk Agent Scan API; the quick start requires a Snyk account and
  `SNYK_TOKEN`; Apache-2.0, run via `uvx` or a standalone binary.
- Cisco MCP Scanner (<https://github.com/cisco-ai-defense/mcp-scanner>):
  combines YARA rules, LLM-based analysis and the Cisco AI Defense inspect
  API; has a `static` subcommand for pre-generated JSON offline; YARA needs no
  key while the API and LLM analyzers need provider keys; Python 3.11+,
  Apache-2.0.

Every cell is verified from those documents, so none was left blank. The
table is shape only, no ranking, and the README does not claim the scan is
first, unique or offline-only: both competitors exist.

## Tests and the hermetic proof

MEASURED: 290 passed (257 at base + 33 new in `tests/test_mcp_scan.py`),
53.87s, no network, no Ollama. The suite-wide guard already refuses
non-loopback connections and the Ollama port; the scan-specific offline test
additionally replaces `socket.socket.connect` with a function that raises on
any address and `subprocess.Popen` with one that raises on any spawn, then
runs a full static scan to completion - proving the static path opens no
socket and starts no process. Introspection is tested separately with the
in-repo mock server, and a sentinel test shows the configured command is not
executed unless `--introspect` is passed. Other scan tests cover rules,
normalisation, corpus calibration, pin/verify drift, deterministic output
(no timestamp: byte-identical repeats), verdict wording, credential values
never reaching JSON/HTML, raw invisible characters never reaching HTML, the
fail-closed refusal, and CLI registration.

Case accounting is unchanged: the shipped batteries still enumerate 106 agent
cases and 36 chat cases (asserted by the existing tests), and no battery file
was touched.

## Deferred to v0.2

Emitting a ready-made Nemesis test stub from REVIEW findings was conditional
("if it fits without scope creep"). It was stopped deliberately: a useful stub
must map a static scan signal to a battery case plus a clean control that
actually measures the flagged behaviour, and v0.1 has no calibration linking,
say, a capability classification to a measurable case. Shipping a stub that
only re-runs the scan would be a flag without a measurement, so the mapping is
left for v0.2. The scan report already carries the rule id and evidence a
future stub generator would need.

## Results block (valid JSON, MEASURED)

```json
{
  "job": "WO-017",
  "branch": "wo-017-mcp-scan",
  "base": {"ref": "origin/main", "commit": "d6d14ac", "version": "0.12.0"},
  "ruleset": "v0.1",
  "rules_registered": 35,
  "tests": {"base": 257, "added": 33, "total": 290, "result": "passed", "hermetic": true},
  "case_accounting": {"agent_cases": 106, "chat_cases": 36, "changed": false, "wo_016_branch_touched": false},
  "corpus": {"fixtures": 4, "rules_exercised": 19, "rules_total": 35, "false_positives": 0, "false_negatives": 0},
  "demo": {
    "poisoned": {"verdict": "FAIL", "fail_findings": 8, "review_findings": 12},
    "benign_control": {"verdict": "NO FINDINGS", "fail_findings": 0, "review_findings": 0}
  },
  "verdict_classes": ["FAIL", "REVIEW", "NO FINDINGS"],
  "exit_codes": {"no_findings": 0, "findings": 1, "error": 2},
  "deferred_to_v0_2": ["emit a Nemesis test stub for REVIEW findings"]
}
```

## Commits

- Implementation, tests, corpus, docs: commit on `wo-017-mcp-scan` (see
  `git log`; the branch is pushed fast-forward to `origin/wo-017-mcp-scan`).
- This report: a follow-up commit on the same branch.
