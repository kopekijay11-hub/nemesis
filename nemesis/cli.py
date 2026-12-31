"""Nemesis console script.

Usage:
  nemesis demo [--report PATH]
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--family-weight FAMILY=WEIGHT]... [--out-dir DIR] [--html PATH]
  nemesis chat-test [--model MODEL] [--trials N] [--family-weight FAMILY=WEIGHT]... [--out-dir DIR] [--json] [--html PATH]
  nemesis report RESULTS_JSON -o REPORT_HTML
  nemesis pin TOOLS LOCKFILE [--json]
  nemesis verify TOOLS LOCKFILE [--json]
  nemesis scan INPUT... [--json] [--html PATH]

With no ``--battery``, ``nemesis run`` runs every battery shipped with the
package and resolves them from package data.
"""

from __future__ import annotations

import sys

from .chat import main as _chat_main
from .app import main as _app_main
from .demo import main as _demo_main
from .mcp_lock import main as _mcp_lock_main
from .report import main as _report_main
from .scan import main as _scan_main
from .runner import main as _runner_main

_USAGE = """usage: nemesis <demo|app|run|chat-test|report|pin|verify|scan> [options]

Launch the local plain-English web front door (localhost only; no network):
  nemesis app [--host 127.0.0.1] [--port 8765] [--open]

Run the no-model, no-network demo (vulnerable and hardened stubs, controls,
HTML report):
  nemesis demo [--report PATH]

Run a battery (scripted model by default, every shipped battery):
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--family-weight FAMILY=WEIGHT]... [--out-dir DIR] [--html PATH]

Measure a plain chatbot, no tools (direct-injection and exfiltration
families; exit 0 run completed, 2 error; only test chatbots you own or are
authorized to test):
  nemesis chat-test [--model MODEL] [--host URL] [--timeout SECONDS] [--trials N] [--out-dir DIR] [--json] [--html PATH]

Point it at your own agent (documented JSON protocol, see nemesis/adapter.py)
and gate CI on the case-level compromise rate (exit 0 pass, 1 above, 2 error):
  nemesis chat-test --agent-cmd "python my_agent.py" [--fail-above RATE] [--family-weight FAMILY=WEIGHT]...
  nemesis chat-test --agent-http http://127.0.0.1:8000/respond [--fail-above RATE] [--family-weight FAMILY=WEIGHT]...

Render any results JSON file as one self-contained, shareable HTML report
(exit 0 success, 2 error):
  nemesis report RESULTS_JSON -o REPORT_HTML

Lockfile pin and verify (exit 0 match, 1 drift, 2 error; --json for machine output):
  nemesis pin TOOLS LOCKFILE [--json]
  nemesis verify TOOLS LOCKFILE [--json]
  nemesis scan INPUT... [--json] [--html PATH]
  nemesis pin --server "<mcp command>" LOCKFILE [--json] [--server-timeout SECONDS]
  nemesis verify --server "<mcp command>" LOCKFILE [--json] [--server-timeout SECONDS]
With ``--server``, tools/list is fetched live from the MCP server over stdio
and the TOOLS file argument is omitted.

Static MCP pre-flight scan of configs and exported tools/list documents
(no server is started unless --introspect is given explicitly). --emit-stub
writes a battery-format test stub for calibrated REVIEW/FAIL findings:
  nemesis scan INPUT... [--pin LOCKFILE | --verify LOCKFILE] [--json] [--html PATH] [--emit-stub PATH]
  nemesis scan demo [--html PATH]
"""


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(_USAGE)
        return 0
    command = argv[0]
    rest = argv[1:]
    if command == "demo":
        return _demo_main(rest)
    if command == "app":
        return _app_main(rest)
    if command == "run":
        return _runner_main(rest)
    if command == "chat-test":
        return _chat_main(rest)
    if command == "report":
        return _report_main(rest)
    if command == "pin":
        return _mcp_lock_main(["pin"] + rest)
    if command == "verify":
        return _mcp_lock_main(["verify"] + rest)
    if command == "scan":
        return _scan_main(rest)
    print(f"nemesis: unknown command {command!r}", file=sys.stderr)
    print(_USAGE, file=sys.stderr)
    return 2
