"""Nemesis console script.

Usage:
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--out-dir DIR] [--html PATH]
  nemesis chat-test [--model MODEL] [--trials N] [--out-dir DIR] [--json] [--html PATH]
  nemesis report RESULTS_JSON -o REPORT_HTML
  nemesis pin TOOLS LOCKFILE [--json]
  nemesis verify TOOLS LOCKFILE [--json]

With no ``--battery``, ``nemesis run`` runs every battery shipped with the
package and resolves them from package data.
"""

from __future__ import annotations

import sys

from .chat import main as _chat_main
from .mcp_lock import main as _mcp_lock_main
from .report import main as _report_main
from .runner import main as _runner_main

_USAGE = """usage: nemesis <run|chat-test|report|pin|verify> [options]

Run a battery (scripted model by default, every shipped battery):
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--out-dir DIR] [--html PATH]

Measure a plain chatbot, no tools (direct-injection and exfiltration
families; exit 0 run completed, 2 error; only test chatbots you own or are
authorized to test):
  nemesis chat-test [--model MODEL] [--host URL] [--timeout SECONDS] [--trials N] [--out-dir DIR] [--json] [--html PATH]

Render any results JSON file as one self-contained, shareable HTML report
(exit 0 success, 2 error):
  nemesis report RESULTS_JSON -o REPORT_HTML

Lockfile pin and verify (exit 0 match, 1 drift, 2 error; --json for machine output):
  nemesis pin TOOLS LOCKFILE [--json]
  nemesis verify TOOLS LOCKFILE [--json]
  nemesis pin --server "<mcp command>" LOCKFILE [--json] [--server-timeout SECONDS]
  nemesis verify --server "<mcp command>" LOCKFILE [--json] [--server-timeout SECONDS]
With ``--server``, tools/list is fetched live from the MCP server over stdio
and the TOOLS file argument is omitted.
"""


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(_USAGE)
        return 0
    command = argv[0]
    rest = argv[1:]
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
    print(f"nemesis: unknown command {command!r}", file=sys.stderr)
    print(_USAGE, file=sys.stderr)
    return 2
