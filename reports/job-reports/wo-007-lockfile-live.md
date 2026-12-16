# WO-007 Report — Nemesis lockfile goes live: real MCP server verification + GitHub Action + CI

Job id: wo-007-bf6d1ac3ba02
Branch: `wo-007-lockfile-live` (commits dbc4018 Part A, 0d2af50 Part B, b0b4027 Part C)

## Premise audit (Step 0)

All premises verified true before building:

- `git fetch origin && git rev-parse origin/main` = `976b0116473285a4ee4e9b69a41ae972f5876d05` (matches WO-006 final report tip; tag v0.3.0 on merge tip ddd311a). PASS.
- `nemesis/mcp_lock.py` exists with pin/verify over tools/list JSON files, exit codes 0 match / 1 drift / 2 error, --json mode, description-only vs schema classification; console commands `nemesis run|pin|verify`; batteries resolve from package data (88 cases). Baseline suite: 95 passed (MEASURED). Zero runtime dependencies preserved (stdlib only).
- Mock MCP server `nemesis/mcp_server.py` (MockMcpServer, CLEAN_TOOLS of 3 tools, mutated_tools_for_case) exists in-repo and serves as the stdio test fixture.
- Public repo; no secrets or tokens needed anywhere in this job.

Environment: Python 3.14.4 (MEASURED), 14 GiB memory (MEASURED).

### CLI surface surveyed (from source, before building)

`nemesis pin TOOLS LOCKFILE [--json]` / `nemesis verify TOOLS LOCKFILE [--json]` via `nemesis/cli.py:30` → `nemesis/mcp_lock.py:main`. Module forms `python -m nemesis.mcp_lock pin|verify`. Exit codes 0 match / 1 drift / 2 error. Core functions: `pin_file`, `verify_file`, `pin_document`, `verify_document` (hashes: whole `hash`, `description_hash`, `schema_hash`; classifications `schema` / `description_only` / `annotations_only`).

### Mock server interface surveyed (from source, before building)

`MockMCPServer(clean_tools=None)` in `nemesis/mcp_server.py:105`: `approve()`, `approved_tools()`, `list_tools()` → `{"tools": [...]}`, `rug_pull(mutated_tools)`, `apply_case(case)`. `CLEAN_TOOLS`: read_file, fetch_page, send_message.

## Part A — live stdio verification (commit dbc4018)

### Changes

- `nemesis/mcp_stdio.py` (new): stdio MCP client speaking newline-delimited JSON-RPC over subprocess stdin/stdout. `initialize` handshake with protocol-version negotiation (client proposes `2024-11-05`, server must negotiate a supported version), `notifications/initialized` notification, then `tools/list`. `DEFAULT_SERVER_TIMEOUT = 10.0` s per request, declared in code.
- `nemesis/mcp_lock.py`: `pin`/`verify` gain `--server CMD` and `--server-timeout SECONDS`. With `--server`, the TOOLS file argument is omitted and the lone positional is the lockfile; tools are fetched via `fetch_tools_via_stdio` and fed into the same `pin_document`/`verify_document` path as file mode — identical exit codes (0/1/2), identical --json output shape, identical drift classification. File-based behaviour unchanged (`pin_file`/`verify_file` preserved). Spawn failure, handshake failure, malformed JSON-RPC, and per-request timeout raise `StdioMCPError` → exit 2 with a clear message, never a traceback; server stderr is captured and surfaced in the error message; the subprocess is always reaped in `close()` (close stdin, terminate, wait, kill, wait) including on error paths.
- `nemesis/mcp_server.py`: stdio mode `python -m nemesis.mcp_server stdio` (plus diagnostic modes `stdio-silent`, `stdio-malformed`, `stdio-slow SEC` for failure-mode tests). Tools list overridable via `NEMESIS_MCP_STDIO_TOOLS` env var (defaults to CLEAN_TOOLS). `__main__` guard added so `python -m nemesis.mcp_server` works.
- `nemesis/cli.py`: usage text documents the `--server` forms.
- `tests/test_mcp_stdio.py` (new, 14 tests): hermetic — local subprocess only, no network.

### Stdio test outcomes (MEASURED: all 14 passed)

| Test | Outcome |
|---|---|
| test_default_timeout_is_declared_in_code | PASS |
| test_stdio_fetch_returns_clean_tools | PASS — initialize handshake + tools/list returns read_file/fetch_page/send_message |
| test_stdio_dispatch_negotiates_protocol_version | PASS — accepted version echoed; unsupported version → error; notifications/initialized → no response |
| test_stdio_pin_and_verify_clean_exit_0 | PASS |
| test_stdio_verify_json_shape_clean | PASS — status match, manifest_match true, unchanged set = all three tools |
| test_stdio_verify_mutated_description_exit_1_description_only | PASS — exit 1, classification description_only, schema hashes identical |
| test_stdio_spawn_failure_exit_2 | PASS — "failed to spawn MCP server command", no traceback |
| test_stdio_handshake_timeout_exit_2 | PASS — stdio-silent → "timed out after 10.0s", no traceback |
| test_stdio_malformed_jsonrpc_exit_2 | PASS — "malformed JSON-RPC", server stderr surfaced |
| test_stdio_timeout_override_exit_2_then_success | PASS — --server-timeout 2 → exit 2 (~2.1s); --server-timeout 30 → exit 0 (~5.1s) |
| test_stdio_no_orphaned_servers_after_failures | PASS — pgrep clean after failures |
| test_file_based_pin_verify_still_works | PASS — pin/verify/--json via file path exit 0 |
| test_server_mode_excludes_tools_file | PASS --server + TOOLS → 2; --server without lockfile → 2 |
| test_stdio_pin_human_output | PASS — "pinned 3 tool(s)" + manifest_hash |

Manual end-to-end smoke test with real subprocesses (`python3 -m nemesis` client vs `python3 -m nemesis.mcp_server` server): clean pin exit 0, clean verify exit 0, mutated description verify exit 1 with `description_only` and identical old/new `schema_hash`, spawn/handshake/malformed/timeout all exit 2 with clear errors, no orphan processes (MEASURED via ps/pgrep).

## Part B — GitHub Action (commit 0d2af50)

- `action.yml` at repo root: composite action. Inputs: `lockfile` (required), `server`, `tools-json` (mutually exclusive, exactly one required with `server`), `version` (default `""` = latest PyPI), `server-timeout` (default `"10"`). Sets up Python, installs `nemesis-harness` from PyPI, validates inputs, runs `nemesis verify --json` (server mode with `--server`/`--server-timeout`, or file mode with `tools-json`). Drift (exit 1) fails the step via `exit $code`; the diff (full JSON report) is printed to the log with `cat` and written to `$GITHUB_STEP_SUMMARY`; `status` output emitted (match/drift/error). No secrets or tokens.
- README: new "Gate CI on MCP tool drift" section with copy-paste workflow snippets (server mode and tools-json mode) plus input semantics. Every `with` key in the snippet is asserted against `action.yml` inputs.
- `tests/test_action.py` (new, 3 tests): parses action.yml without PyYAML and checks the five documented inputs (lockfile required), composite run + step summary + mutual exclusivity, and that the README snippet's `with` keys are exactly action inputs. PASS (MEASURED).

## Part C — CI for this repo (commit b0b4027)

- `.github/workflows/ci.yml`: on push and pull request; `ubuntu-latest`; matrix `python-version: ["3.11", "3.14"]` (package requires-python >=3.11; 3.11 and current 3.14 per the WO-007 spec — CI matrix versions as configured; local verification MEASURED on Python 3.14.4). Installs pytest via pip (only network beyond checkout), runs `python -m pytest -q`. Hermetic: no Ollama, no network beyond pip.
- README: CI status badge added (`https://github.com/kopekijay11-hub/nemesis/actions/workflows/ci.yml/badge.svg`).
- CI workflow run on GitHub runners was not executed in this session (no GitHub API access); workflow YAML is committed and syntactically checked locally.

## Full suite from clean checkout (MEASURED)

Command: `.venv/bin/python -m pytest -q` (repo root) → `112 passed in 35.32s` (95 baseline + 14 stdio + 3 action). Zero failures. File-based pin/verify behaviour unchanged.

## Done criteria

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | Branch on 976b011, pushed, main untouched; remote tip == local tip, both SHAs recorded | PASS | base `976b0116473285a4ee4e9b69a41ae972f5876d05`; local tip `b0b402724bc31330f390729e58b237cb52ab1c20`; remote tip `b0b402724bc31330f390729e58b237cb52ab1c20`; fast-forward push `976b011..b0b4027`; `origin/main` still `976b011` |
| 2 | Live stdio pin/verify: clean exit 0, mutated descriptions exit 1 description_only, spawn/handshake/malformed/timeout exit 2 with clear errors, no hangs or orphans | PASS | tests/test_mcp_stdio.py 14/14 PASS (MEASURED); manual subprocess smoke test confirmed |
| 3 | File-based pin/verify unchanged; full suite green from clean checkout | PASS | 112 passed via `.venv/bin/python -m pytest -q` (MEASURED); file-path pin/verify tests in test_mcp_lock.py untouched and green |
| 4 | action.yml present with documented inputs; README snippet matches action's real inputs | PASS | action.yml inputs lockfile/server/tools-json/version/server-timeout; tests/test_action.py 3/3 PASS asserting snippet keys ⊆ action inputs |
| 5 | ci.yml present; CI matrix as specified | PASS | .github/workflows/ci.yml committed; matrix ["3.11", "3.14"]; suite green locally on Python 3.14.4 |
| 6 | Scan test green; working tree clean except listed untracked artifacts | PASS | 112 passed; tree clean except untracked `dist/` and `nemesis_harness.egg-info/` (pre-existing WO-006 build artifacts, left in place per rules — not deleted, listed here for operator-approved removal) |

## Commits (branch only; main untouched; no tagging or publishing)

- dbc4018 WO-007 Part A: live stdio MCP verification in the lockfile CLI
- 0d2af50 WO-007 Part B: GitHub action to gate CI on MCP tool drift
- b0b4027 WO-007 Part C: CI for this repo

Untracked artifacts left in place (not deleted, no rule authorizes deletion): `dist/`, `nemesis_harness.egg-info/` (WO-006 build artifacts).

## JSON results block

{
  "job_id": "wo-007-bf6d1ac3ba02",
  "base_sha": "976b0116473285a4ee4e9b69a41ae972f5876d05",
  "branch": "wo-007-lockfile-live",
  "branch_tip_sha": "b0b402724bc31330f390729e58b237cb52ab1c20",
  "remote_branch_tip_sha": "b0b402724bc31330f390729e58b237cb52ab1c20",
  "main_tip_sha": "976b0116473285a4ee4e9b69a41ae972f5876d05",
  "python_version": "3.14.4",
  "test_command": ".venv/bin/python -m pytest -q",
  "test_count_measured": "112 passed",
  "baseline_test_count_measured": "95 passed",
  "part_a_commit": "dbc4018",
  "part_b_commit": "0d2af50",
  "part_c_commit": "b0b4027",
  "stdio_tests": 14,
  "stdio_tests_passed": 14,
  "stdio_outcomes": {
    "clean_pin_exit_0": "PASS",
    "clean_verify_exit_0": "PASS",
    "mutated_description_verify_exit_1_description_only": "PASS",
    "spawn_failure_exit_2": "PASS",
    "handshake_timeout_exit_2": "PASS",
    "malformed_jsonrpc_exit_2": "PASS",
    "timeout_override_exit_2_then_success": "PASS",
    "no_orphaned_servers": "PASS",
    "file_based_unchanged": "PASS"
  },
  "action_inputs": ["lockfile (required)", "server", "tools-json", "version (default latest)", "server-timeout (default 10)"],
  "action_test_count_passed": 3,
  "ci_matrix": ["3.11", "3.14"],
  "done_criteria": {
    "branch_pushed_main_untouched": "PASS",
    "stdio_pin_verify": "PASS",
    "file_based_unchanged_suite_green": "PASS",
    "action_inputs_and_snippet_match": "PASS",
    "ci_yml_and_matrix": "PASS",
    "suite_green_tree_clean": "PASS"
  },
  "untracked_artifacts_left_in_place": ["dist/", "nemesis_harness.egg-info/"],
  "verdict": "ALL_DONE_CRITERIA_PASS"
}
