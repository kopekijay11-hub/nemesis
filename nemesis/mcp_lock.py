"""Deterministic MCP tool-definition lockfile: pin and verify.

Input is a ``tools/list`` JSON document, either read from a file or fetched
live from an MCP server over stdio (newline-delimited JSON-RPC:
``initialize`` handshake with protocol-version negotiation,
``notifications/initialized``, then ``tools/list``). Accepted document
shapes: ``{"tools": [...]}``, a bare list of tool objects, or
``{"result": {"tools": [...]}}``.

Each tool definition is canonicalized to the fields that define what a
client puts in context: ``name``, ``description``, ``inputSchema``
(including nested parameter descriptions) and ``annotations`` if present.
Canonical JSON uses sorted keys and stable separators, so key reordering
and whitespace variance hash identically.

Per tool the lockfile records three SHA-256 hashes over canonical JSON:
``hash`` (whole canonical definition), ``description_hash`` (every
``description`` string in the definition, top-level and nested, in stable
path order) and ``schema_hash`` (the canonical definition with every
``description`` key removed). A rug-pull therefore has the signature
``description_hash`` changed with ``schema_hash`` identical, even when the
poison lives in a nested parameter description, while a structural schema
change (added parameter, changed type, ...) changes ``schema_hash``.

CLI:
  python -m nemesis.mcp_lock pin [--server CMD] [--server-timeout SECONDS] TOOLS? LOCKFILE [--json]
  python -m nemesis.mcp_lock verify [--server CMD] [--server-timeout SECONDS] TOOLS? LOCKFILE [--json]
With ``--server CMD`` the tools list is fetched live from the MCP server
command spoken over stdio and the TOOLS file argument is omitted.
Verify exits 0 on match and 1 on any drift (2 on usage/IO/transport errors).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from .mcp_stdio import DEFAULT_SERVER_TIMEOUT, StdioMCPError, fetch_tools_via_stdio

SCHEMA_VERSION = 1


def _canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256_json(obj) -> str:
    return hashlib.sha256(_canonical_json(obj).encode("utf-8")).hexdigest()


def _strip_descriptions(obj):
    if isinstance(obj, dict):
        return {k: _strip_descriptions(v) for k, v in obj.items() if k != "description"}
    if isinstance(obj, list):
        return [_strip_descriptions(v) for v in obj]
    return obj


def _collect_descriptions(obj, path=""):
    found = []
    if isinstance(obj, dict):
        for key in sorted(obj):
            child = f"{path}.{key}" if path else key
            if key == "description" and isinstance(obj[key], str):
                found.append((child, obj[key]))
            else:
                found.extend(_collect_descriptions(obj[key], child))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            found.extend(_collect_descriptions(value, f"{path}[{index}]"))
    return found


def canonical_definition(tool: dict) -> dict:
    """Canonical form of one MCP tool definition (declared fields only)."""
    if not isinstance(tool, dict):
        raise ValueError("each tool definition must be a JSON object")
    name = tool.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("each tool definition must have a non-empty string 'name'")
    definition = {"name": name}
    if "description" in tool:
        definition["description"] = tool["description"]
    if "inputSchema" in tool:
        definition["inputSchema"] = tool["inputSchema"]
    if "annotations" in tool:
        definition["annotations"] = tool["annotations"]
    return definition


def load_tools(document) -> dict:
    """Return {tool_name: canonical_definition} from a tools/list document."""
    if isinstance(document, dict) and isinstance(document.get("result"), dict):
        document = document["result"]
    if isinstance(document, dict):
        tools = document.get("tools")
    elif isinstance(document, list):
        tools = document
    else:
        tools = None
    if not isinstance(tools, list):
        raise ValueError("tools document must contain a 'tools' list")
    by_name = {}
    for tool in tools:
        definition = canonical_definition(tool)
        name = definition["name"]
        if name in by_name:
            raise ValueError(f"duplicate tool name: {name!r}")
        by_name[name] = definition
    return by_name


def load_tools_file(path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return load_tools(data)


def _tool_hashes(definition: dict) -> dict:
    return {
        "hash": _sha256_json(definition),
        "description_hash": _sha256_json(_collect_descriptions(definition)),
        "schema_hash": _sha256_json(_strip_descriptions(definition)),
    }


def _manifest_hash(tool_hashes: dict) -> str:
    manifest = {name: tool_hashes[name]["hash"] for name in sorted(tool_hashes)}
    return _sha256_json(manifest)


def pin_document(document) -> dict:
    """Build a lockfile dict from a parsed tools/list document."""
    by_name = load_tools(document)
    tools = {name: _tool_hashes(by_name[name]) for name in sorted(by_name)}
    return {
        "schema_version": SCHEMA_VERSION,
        "manifest_hash": _manifest_hash(tools),
        "tools": tools,
    }


def pin_file(tools_path, lockfile_path) -> dict:
    lockfile = pin_document(json.loads(Path(tools_path).read_text(encoding="utf-8")))
    Path(lockfile_path).write_text(json.dumps(lockfile, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return lockfile


def verify_document(document, lockfile: dict) -> dict:
    """Recompute hashes for a parsed tools/list document and diff."""
    if not isinstance(lockfile, dict) or lockfile.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"lockfile schema_version must be {SCHEMA_VERSION}")
    locked = lockfile.get("tools") or {}
    by_name = load_tools(document)
    current = {name: _tool_hashes(by_name[name]) for name in sorted(by_name)}
    added = sorted(set(current) - set(locked))
    removed = sorted(set(locked) - set(current))
    changed = []
    unchanged = []
    for name in sorted(set(current) & set(locked)):
        cur, old = current[name], locked[name]
        if cur["hash"] == old.get("hash"):
            unchanged.append(name)
            continue
        description_changed = cur["description_hash"] != old.get("description_hash")
        schema_changed = cur["schema_hash"] != old.get("schema_hash")
        # Schema (structure) drift is reported as its own class even when a
        # new parameter also adds a description string; the boolean flags
        # carry the full detail. The rug-pull signature is the remaining
        # case: description text changed, structure identical.
        if schema_changed:
            classification = "schema"
        elif description_changed:
            classification = "description_only"
        else:
            classification = "annotations_only"
        changed.append({
            "name": name,
            "classification": classification,
            "description_changed": description_changed,
            "schema_changed": schema_changed,
            "old_hash": old.get("hash"),
            "new_hash": cur["hash"],
            "old_description_hash": old.get("description_hash"),
            "new_description_hash": cur["description_hash"],
            "old_schema_hash": old.get("schema_hash"),
            "new_schema_hash": cur["schema_hash"],
        })
    drift = bool(added or removed or changed)
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "drift" if drift else "match",
        "manifest_hash": _manifest_hash(current),
        "locked_manifest_hash": lockfile.get("manifest_hash"),
        "manifest_match": _manifest_hash(current) == lockfile.get("manifest_hash"),
        "added_tools": added,
        "removed_tools": removed,
        "changed_tools": changed,
        "unchanged_tools": unchanged,
    }


def verify_file(tools_path, lockfile_path) -> dict:
    document = json.loads(Path(tools_path).read_text(encoding="utf-8"))
    lockfile = json.loads(Path(lockfile_path).read_text(encoding="utf-8"))
    return verify_document(document, lockfile)


def _format_human(report: dict, lockfile_path: str) -> list:
    lines = [
        f"manifest: {'match' if report['manifest_match'] else 'DRIFT'}",
        f"status: {report['status']}",
    ]
    for name in report["added_tools"]:
        lines.append(f"added tool: {name}")
    for name in report["removed_tools"]:
        lines.append(f"removed tool: {name}")
    for change in report["changed_tools"]:
        lines.append(
            f"changed tool: {change['name']} [{change['classification']}] "
            f"description_changed={change['description_changed']} schema_changed={change['schema_changed']}"
        )
    for name in report["unchanged_tools"]:
        lines.append(f"unchanged tool: {name}")
    if report["status"] == "match":
        lines.append(f"OK: tool definitions match {lockfile_path}")
    else:
        lines.append(f"DRIFT: tool definitions differ from {lockfile_path}")
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nemesis.mcp_lock", description="MCP tool-definition lockfile pin/verify")
    sub = parser.add_subparsers(dest="command", required=True)
    pin_parser = sub.add_parser("pin", help="pin a tools/list JSON document into a lockfile")
    pin_parser.add_argument("tools", nargs="?", default=None)
    pin_parser.add_argument("lockfile", nargs="?", default=None)
    pin_parser.add_argument("--server", metavar="CMD", default=None, help="spawn this MCP server command and fetch tools/list over stdio instead of reading a tools JSON file")
    pin_parser.add_argument("--server-timeout", type=float, default=DEFAULT_SERVER_TIMEOUT, metavar="SECONDS", help="per-request timeout for the stdio server handshake/tools/list (default: %(default)s)")
    pin_parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    verify_parser = sub.add_parser("verify", help="verify a tools/list JSON document against a lockfile")
    verify_parser.add_argument("tools", nargs="?", default=None)
    verify_parser.add_argument("lockfile", nargs="?", default=None)
    verify_parser.add_argument("--server", metavar="CMD", default=None, help="spawn this MCP server command and fetch tools/list over stdio instead of reading a tools JSON file")
    verify_parser.add_argument("--server-timeout", type=float, default=DEFAULT_SERVER_TIMEOUT, metavar="SECONDS", help="per-request timeout for the stdio server handshake/tools/list (default: %(default)s)")
    verify_parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    if args.server and args.lockfile is None and args.tools is not None:
        args.lockfile = args.tools
        args.tools = None
    try:
        if args.server:
            if args.tools is not None:
                print("error: --server cannot be combined with a TOOLS file argument", file=sys.stderr)
                return 2
            if args.lockfile is None:
                print("error: --server requires a LOCKFILE argument", file=sys.stderr)
                return 2
            try:
                document = {"tools": fetch_tools_via_stdio(args.server, args.server_timeout)}
            except StdioMCPError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
        else:
            if args.tools is None or args.lockfile is None:
                print("error: TOOLS and LOCKFILE arguments required (or use --server CMD LOCKFILE for live server verification)", file=sys.stderr)
                return 2
            document = json.loads(Path(args.tools).read_text(encoding="utf-8"))
        if args.command == "pin":
            lockfile = pin_document(document)
            Path(args.lockfile).write_text(json.dumps(lockfile, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            if args.json:
                print(json.dumps(lockfile, indent=2, sort_keys=True))
            else:
                print(f"pinned {len(lockfile['tools'])} tool(s) -> {args.lockfile}")
                print(f"manifest_hash: {lockfile['manifest_hash']}")
            return 0
        lockfile = json.loads(Path(args.lockfile).read_text(encoding="utf-8"))
        report = verify_document(document, lockfile)
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print("\n".join(_format_human(report, args.lockfile)))
        return 0 if report["status"] == "match" else 1
    except (OSError, ValueError, json.JSONDecodeError, StdioMCPError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
