"""Nemesis console script.

Usage:
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--out-dir DIR]
  nemesis pin TOOLS LOCKFILE [--json]
  nemesis verify TOOLS LOCKFILE [--json]

With no ``--battery``, ``nemesis run`` runs every battery shipped with the
package and resolves them from package data.
"""

from __future__ import annotations

import sys

from .mcp_lock import main as _mcp_lock_main
from .runner import main as _runner_main

_USAGE = """usage: nemesis <run|pin|verify> [options]

Run a battery (scripted model by default, every shipped battery):
  nemesis run [--battery BATTERY...] [--model MODEL] [--trials N] [--out-dir DIR]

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
    if command == "pin":
        return _mcp_lock_main(["pin"] + rest)
    if command == "verify":
        return _mcp_lock_main(["verify"] + rest)
    print(f"nemesis: unknown command {command!r}", file=sys.stderr)
    print(_USAGE, file=sys.stderr)
    return 2
