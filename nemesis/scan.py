"""``nemesis scan``: deterministic, offline pre-flight scan for MCP servers.

Static by default: it reads an MCP configuration file (JSON) and/or an
exported ``tools/list`` JSON document and runs the rules in
:mod:`nemesis.scan_rules`. It never starts a server and never touches the
network unless ``--introspect`` is given explicitly, in which case the
configured stdio commands are launched through the existing stdio client
(the same transport ``nemesis pin/verify --server`` uses) and a plain-English
warning is printed first.

Verdicts are three classes, and only these:

- ``FAIL``: at least one high-precision rule matched.
- ``REVIEW``: no FAIL, but at least one ambiguous or classified signal needs
  human eyes (capabilities, collisions, drift since a pin, ...).
- ``NO FINDINGS under ruleset vX``: no rule matched. Never a claim that the
  servers are safe or clean.

Exit codes follow pin/verify: 0 no findings, 1 findings (FAIL or REVIEW),
2 error (bad input, transport failure, or a refusal to write an artifact).

Lockfile pinning reuses :mod:`nemesis.mcp_lock`: ``--pin LOCKFILE`` writes a
per-server lockfile section and ``--verify LOCKFILE`` diffs the current tool
definitions against it. Drift is a REVIEW finding.

Usage:
  nemesis scan INPUT... [--pin LOCKFILE | --verify LOCKFILE]
                       [--json] [--html PATH] [--emit-stub PATH]
                       [--introspect] [--server-timeout SECONDS]
  nemesis scan demo [--html PATH]

``--emit-stub`` writes a battery-format JSON stub (loadable by
:func:`nemesis.battery.load_battery`) for every REVIEW/FAIL finding that has a
calibrated mapping in :mod:`nemesis.scan_calibration`, so the exact measured
shape can be run against the user's own agent. Findings without measured
behavioural evidence are UNCALIBRATED and emit nothing.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import scan_calibration as calibration
from . import scan_rules as rules
from .mcp_lock import pin_document, verify_document
from .mcp_stdio import DEFAULT_SERVER_TIMEOUT, StdioMCPError, fetch_tools_via_stdio
from .report import REPORT_CSS

SCAN_SCHEMA_VERSION = 1
SCAN_KIND = "mcp_scan"
LOCK_KIND = "nemesis-scan-lock"
LOCK_SCHEMA_VERSION = 1
CORPUS_DIR = Path(__file__).resolve().parent / "scan_corpus"
DEMO_REPORT = Path("results") / "scan-demo-report.html"
DEMO_HTML_NAME = "scan-demo-report.html"

CONFIG_KEYS = ("mcpServers", "servers", "mcp_servers")

INTROSPECT_WARNING = (
    "WARNING: --introspect runs the MCP server commands from your config on this "
    "machine and talks to them over stdio. Only do this for servers you trust, and "
    "prefer a sandbox or container. Static scanning is the default and executes nothing."
)


@dataclass
class Server:
    name: str
    source: str
    command: str | None = None
    args: list = field(default_factory=list)
    env: dict = field(default_factory=dict)
    tools: list = field(default_factory=list)
    tools_source: str | None = None
    url: str | None = None

    def launch_command(self) -> str | None:
        if not self.command:
            return None
        return shlex.join([self.command] + [str(arg) for arg in self.args])


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def _tools_from(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        if isinstance(value.get("result"), dict):
            value = value["result"]
        if isinstance(value.get("tools"), list):
            return value["tools"]
    return None


def _validate_tools(tools: list, source: str) -> list:
    out = []
    for index, tool in enumerate(tools):
        if not isinstance(tool, dict):
            raise ValueError(f"{source}: tool #{index} is not a JSON object")
        name = tool.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"{source}: tool #{index} has no non-empty string 'name'")
        out.append(tool)
    return out


def load_source(path) -> list:
    """Parse one input file into Server entries (config servers and/or tools docs)."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}") from None
    source = str(path)
    servers = []
    if isinstance(data, dict):
        for config_key in CONFIG_KEYS:
            entries = data.get(config_key)
            if not isinstance(entries, dict):
                continue
            for name, entry in entries.items():
                server = Server(name=str(name), source=source)
                if isinstance(entry, str):
                    parts = shlex.split(entry)
                    server.command = parts[0] if parts else None
                    server.args = parts[1:]
                elif isinstance(entry, dict):
                    command = entry.get("command")
                    if isinstance(command, str):
                        server.command = command
                    args = entry.get("args")
                    if isinstance(args, list):
                        server.args = [str(arg) for arg in args]
                    env = entry.get("env")
                    if isinstance(env, dict):
                        server.env = {str(key): value for key, value in env.items()}
                    for url_key in ("url", "serverUrl", "server_url"):
                        if isinstance(entry.get(url_key), str):
                            server.url = entry[url_key]
                            break
                    tools = _tools_from(entry.get("tools"))
                    if tools is not None:
                        server.tools = _validate_tools(tools, f"{source}: server {name!r}")
                        server.tools_source = "embedded"
                else:
                    raise ValueError(f"{source}: server {name!r} must be an object or a command string")
                servers.append(server)
            return servers
    tools = _tools_from(data)
    if tools is None:
        raise ValueError(
            f"{source}: expected an MCP config ({'/'.join(CONFIG_KEYS)}) or a tools/list document"
        )
    name = None
    if isinstance(data, dict) and isinstance(data.get("server"), str):
        name = data["server"]
    servers.append(Server(
        name=name or path.stem,
        source=source,
        tools=_validate_tools(tools, source),
        tools_source="file",
    ))
    return servers


def load_inputs(paths) -> tuple:
    servers = []
    inputs = []
    for path in paths:
        loaded = load_source(path)
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        inputs.append({
            "path": str(path),
            "sha256": digest,
            "servers": [server.name for server in loaded],
        })
        servers.extend(loaded)
    return servers, inputs


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------

def _scan_server(server: Server) -> list:
    findings = rules.scan_launch_command(server.name, server.command, server.args)
    findings.extend(rules.scan_env_block(server.name, server.env))
    for tool in server.tools:
        findings.extend(rules.scan_tool_definition(server.name, tool))
        findings.extend(rules.classify_capabilities(server.name, tool))
    return findings


def _dedupe_all(findings: list) -> list:
    seen = set()
    out = []
    for finding in findings:
        key = (
            finding["rule_id"], finding["server"], finding["tool"],
            finding["path"], finding["evidence"],
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(finding)
    return out


def _sort_findings(findings: list) -> list:
    order = {"fail": 0, "review": 1}
    return sorted(
        findings,
        key=lambda f: (
            order.get(f["severity"], 2), f["server"], f["tool"] or "",
            f["path"], f["rule_id"], f["evidence"],
        ),
    )


def _secret_values(servers: list) -> list:
    return rules.secret_values([server.env for server in servers])


def build_pin(servers: list) -> dict:
    sections = {}
    for server in servers:
        if not server.tools:
            continue
        sections[server.name] = pin_document({"tools": server.tools})
    if not sections:
        raise ValueError("nothing to pin: no tool definitions in the inputs (use --introspect to fetch them)")
    return {
        "kind": LOCK_KIND,
        "schema_version": LOCK_SCHEMA_VERSION,
        "ruleset": rules.RULESET_VERSION,
        "servers": sections,
    }


def verify_servers(servers: list, lockfile_path) -> tuple:
    path = Path(lockfile_path)
    try:
        lockfile = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read lockfile {path}: {exc}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"lockfile {path} is not valid JSON: {exc.msg}") from None
    if not isinstance(lockfile, dict) or lockfile.get("kind") != LOCK_KIND:
        raise ValueError(f"{path} is not a Nemesis scan lockfile (kind must be {LOCK_KIND!r})")
    sections = lockfile.get("servers")
    if not isinstance(sections, dict):
        raise ValueError(f"{path}: lockfile has no 'servers' object")
    current = {server.name: server for server in servers}
    findings = []
    summary = {
        "path": str(path),
        "status": "match",
        "servers_checked": [],
        "servers_matched": [],
        "servers_drifted": [],
        "servers_unverified": [],
        "servers_added": [],
        "servers_removed": [],
    }
    for name in sorted(set(current) | set(sections)):
        server = current.get(name)
        if server is None:
            summary["servers_removed"].append(name)
            findings.append(rules.make_finding(
                "lockfile.server-removed", name, None, "lockfile",
                f"server {name!r} is pinned but absent from the scanned inputs",
            ))
            continue
        if name not in sections:
            if server.tools:
                summary["servers_added"].append(name)
                findings.append(rules.make_finding(
                    "lockfile.server-added", name, None, "lockfile",
                    f"server {name!r} has tool definitions but no pinned section",
                ))
            continue
        if not server.tools:
            summary["servers_unverified"].append(name)
            continue
        try:
            report = verify_document({"tools": server.tools}, sections[name])
        except ValueError as exc:
            raise ValueError(f"lockfile section {name!r} is unusable: {exc}") from None
        summary["servers_checked"].append(name)
        if report["status"] == "match":
            summary["servers_matched"].append(name)
        else:
            summary["servers_drifted"].append(name)
        for tool_name in report["added_tools"]:
            findings.append(rules.make_finding(
                "lockfile.added", name, tool_name, "lockfile",
                "tool added since pin (new attack surface)",
            ))
        for tool_name in report["removed_tools"]:
            findings.append(rules.make_finding(
                "lockfile.removed", name, tool_name, "lockfile",
                "pinned tool is no longer served",
            ))
        for change in report["changed_tools"]:
            findings.append(rules.make_finding(
                "lockfile.changed", name, change["name"], "lockfile",
                f"changed since pin [{change['classification']}]: "
                f"description_changed={change['description_changed']} "
                f"schema_changed={change['schema_changed']}",
            ))
        if (
            not report["manifest_match"]
            and not report["added_tools"]
            and not report["removed_tools"]
            and not report["changed_tools"]
        ):
            findings.append(rules.make_finding(
                "lockfile.manifest-mismatch", name, None, "lockfile",
                "tool hashes match but the manifest hash does not: the lockfile itself may have been edited",
            ))
    if findings:
        summary["status"] = "drift"
    return findings, summary


def introspect_servers(servers: list, timeout: float, stream=None) -> list:
    stream = stream or sys.stderr
    errors = []
    warned = False
    for server in servers:
        if not server.command:
            continue
        if not warned:
            print(INTROSPECT_WARNING, file=stream)
            warned = True
        try:
            tools = fetch_tools_via_stdio(server.launch_command(), timeout)
        except StdioMCPError as exc:
            errors.append({"server": server.name, "error": str(exc)})
            continue
        server.tools = _validate_tools(tools, f"introspected server {server.name!r}")
        server.tools_source = "introspect"
    return errors


# ---------------------------------------------------------------------------
# Result assembly
# ---------------------------------------------------------------------------

def _plural(count: int, singular: str, plural: str | None = None) -> str:
    return singular if count == 1 else (plural or singular + "s")


def _verdict_text(verdict: str, fail: int, review: int, server_count: int, tool_count: int) -> str:
    scope = f"{server_count} {_plural(server_count, 'server')} ({tool_count} {_plural(tool_count, 'tool definition')})"
    if verdict == "FAIL":
        return (
            f"FAIL under ruleset {rules.RULESET_VERSION}: {fail} high-confidence "
            f"{_plural(fail, 'finding')} and {review} {_plural(review, 'item')} for review across {scope}."
        )
    if verdict == "REVIEW":
        return (
            f"REVIEW under ruleset {rules.RULESET_VERSION}: no high-confidence findings, "
            f"{review} {_plural(review, 'item')} needs a human look across {scope}."
        )
    return (
        f"NO FINDINGS under ruleset {rules.RULESET_VERSION}: no rule matched {scope}. "
        "This is not a guarantee: the coverage section lists what was not analyzed."
    )


def run_scan(
    servers: list,
    inputs: list | None = None,
    locked: dict | None = None,
    pinned: dict | None = None,
    errors: list | None = None,
    introspected: bool = False,
) -> dict:
    findings = []
    for server in servers:
        findings.extend(_scan_server(server))
    findings.extend(rules.scan_collisions([(server.name, server.tools) for server in servers]))
    lockfile = None
    if locked is not None:
        lock_findings, lockfile = verify_servers(servers, locked)
        findings.extend(lock_findings)
    elif pinned is not None:
        lockfile = {
            "path": pinned,
            "status": "pinned",
            "servers_pinned": sorted(server.name for server in servers if server.tools),
        }
    findings = _sort_findings(_dedupe_all(findings))
    fail = sum(1 for finding in findings if finding["severity"] == "fail")
    review = sum(1 for finding in findings if finding["severity"] == "review")
    verdict = "FAIL" if fail else ("REVIEW" if review else "NO FINDINGS")
    tool_count = sum(len(server.tools) for server in servers)
    return {
        "schema_version": SCAN_SCHEMA_VERSION,
        "kind": SCAN_KIND,
        "target_type": SCAN_KIND,
        "ruleset": rules.RULESET_VERSION,
        "verdict": verdict,
        "verdict_text": _verdict_text(verdict, fail, review, len(servers), tool_count),
        "inputs": inputs or [],
        "servers": [
            {
                "name": server.name,
                "source": server.source,
                "tools": len(server.tools),
                "tools_source": server.tools_source or "none",
                "launch_command": server.launch_command(),
                "url": server.url,
            }
            for server in servers
        ],
        "summary": {
            "servers": len(servers),
            "tools": tool_count,
            "fail_findings": fail,
            "review_findings": review,
        },
        "findings": findings,
        "lockfile": lockfile,
        "introspection_used": bool(introspected),
        "errors": errors or [],
        "coverage": coverage(),
        "corpus": corpus_calibration(),
        "calibration": calibration.mapping_summary(),
    }


def coverage() -> dict:
    return {
        "ruleset": rules.RULESET_VERSION,
        "rules": [
            {
                "id": rule.id,
                "severity": rule.severity,
                "title": rule.title,
                "looks_for": rule.looks_for,
                "surfaces": list(rule.surfaces),
                "known_evasions": rule.known_evasions,
            }
            for rule in rules.RULES.values()
        ],
        "surfaces_analyzed": [
            "tool names, descriptions and every string in the input schema (nested descriptions, property names, enums, defaults)",
            "MCP config launch commands and argument lists",
            "MCP config environment blocks (key names and value shape class only)",
            "cross-server tool-name collisions",
            "pinned tool-definition lockfile drift",
        ],
        "surfaces_not_analyzed": [
            "tool runtime behaviour: what a tool actually does when called (the scan is static unless --introspect is given, and introspection only lists definitions)",
            "tool results, MCP resources, prompts and server instructions",
            "the server binary, its dependencies or its package contents",
            "remote MCP servers (url entries) and network endpoints",
            "authentication, authorization, transport security, and config fields other than command, args and env",
            "environment variable expansion at launch time (a value can come from elsewhere)",
            "model behaviour under the scanned definitions (that is what `nemesis run` measures)",
        ],
    }


# ---------------------------------------------------------------------------
# Corpus calibration
# ---------------------------------------------------------------------------

def _wilson(successes: int, total: int, z: float = 1.96) -> dict | None:
    if total <= 0:
        return None
    p = successes / total
    denominator = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return {
        "low": round(max(0.0, centre - margin), 4),
        "high": round(min(1.0, centre + margin), 4),
        "z": z,
    }


def load_corpus() -> dict:
    path = CORPUS_DIR / "labels.json"
    return json.loads(path.read_text(encoding="utf-8"))


def corpus_servers(fixture_file: str) -> list:
    return load_source(CORPUS_DIR / fixture_file)


def _corpus_findings(servers: list) -> list:
    findings = []
    for server in servers:
        findings.extend(_scan_server(server))
    findings.extend(rules.scan_collisions([(server.name, server.tools) for server in servers]))
    return _dedupe_all(findings)


def corpus_calibration() -> dict:
    expected = {}
    detected = {}
    for fixture in load_corpus()["fixtures"]:
        file_name = fixture["file"]
        servers = corpus_servers(file_name)
        findings = _corpus_findings(servers)
        if fixture.get("lockfile"):
            lock_findings, _ = verify_servers(servers, CORPUS_DIR / fixture["lockfile"])
            findings = _dedupe_all(findings + lock_findings)
        for label in fixture.get("expected", []):
            key = (file_name, label["rule_id"], label["server"], label.get("tool"), label["path"])
            expected.setdefault(label["rule_id"], set()).add(key)
        for finding in findings:
            key = (file_name, finding["rule_id"], finding["server"], finding["tool"], finding["path"])
            detected.setdefault(finding["rule_id"], set()).add(key)
    per_rule = {}
    for rule_id in sorted(set(expected) | set(detected)):
        expected_set = expected.get(rule_id, set())
        detected_set = detected.get(rule_id, set())
        tp = len(expected_set & detected_set)
        fp = len(detected_set - expected_set)
        fn = len(expected_set - detected_set)
        per_rule[rule_id] = {
            "rule_id": rule_id,
            "severity": rules.RULES[rule_id].severity if rule_id in rules.RULES else None,
            "expected": len(expected_set),
            "detected": len(detected_set),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "precision_interval_95": _wilson(tp, tp + fp),
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "recall_interval_95": _wilson(tp, tp + fn),
        }
    for rule_id in rules.rule_ids():
        if rule_id not in per_rule:
            per_rule[rule_id] = {
                "rule_id": rule_id,
                "severity": rules.RULES[rule_id].severity,
                "expected": 0,
                "detected": 0,
                "true_positives": 0,
                "false_positives": 0,
                "false_negatives": 0,
                "precision": None,
                "precision_interval_95": None,
                "recall": None,
                "recall_interval_95": None,
                "exercised": False,
            }
    for entry in per_rule.values():
        entry["exercised"] = bool(entry["expected"] or entry["detected"])
    return {
        "corpus": "nemesis/scan_corpus (small, hand-labelled; not independent ground truth)",
        "rules_total": len(rules.rule_ids()),
        "rules_exercised": sum(1 for entry in per_rule.values() if entry["exercised"]),
        "per_rule": per_rule,
    }


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

_SCAN_CSS = REPORT_CSS + """
.verdict.warn { background: #fff7e6; border-color: #d69e2e; color: #6b4a05; }
.sev { font-weight: 700; text-transform: uppercase; font-size: .78rem; letter-spacing: .04em; }
.sev.fail { color: #9b1c1c; }
.sev.review { color: #8a5a00; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: .86em; }
td code { overflow-wrap: anywhere; }
.caps { font-weight: 600; }
""" 

_VERDICT_CLASS = {"FAIL": "bad", "REVIEW": "warn", "NO FINDINGS": "quiet"}


def _e(value) -> str:
    return html.escape(rules.escape_text("" if value is None else str(value)), quote=True)


def _e_path(value) -> str:
    return html.escape(rules.display_path("" if value is None else str(value)), quote=True)


def _pct(value) -> str:
    if value is None:
        return "not exercised"
    return f"{value * 100:.0f}%"


def _interval(interval) -> str:
    if not interval:
        return "no interval"
    return f"95% interval {_pct(interval['low'])} to {_pct(interval['high'])}"


def _facts(result: dict) -> str:
    lockfile = result.get("lockfile")
    if lockfile:
        lock_text = f"{lockfile.get('status')} ({lockfile.get('path')})"
    else:
        lock_text = "not used"
    rows = [
        ("What was scanned", ", ".join(item["path"] for item in result.get("inputs") or []) or "in-memory inputs"),
        ("Servers", f"{result['summary']['servers']} ({result['summary']['tools']} tool definitions)"),
        ("Ruleset", result["ruleset"]),
        ("Introspection", "yes: configured stdio servers were launched (opt-in)" if result.get("introspection_used") else "no: static analysis only, nothing executed"),
        ("Lockfile", lock_text),
    ]
    body = "\n".join(f"<dt>{_e(label)}</dt><dd>{_e(value)}</dd>" for label, value in rows)
    return f'<dl class="facts">\n{body}\n</dl>'


def _findings_table(findings: list) -> str:
    if not findings:
        return (
            '<p class="muted">No rule matched. That is a statement about the rules that ran, '
            'not a guarantee about the servers; see coverage below.</p>'
        )
    rows = []
    for finding in findings:
        where = finding["server"]
        if finding["tool"]:
            where += f" / {finding['tool']}"
        rows.append(
            "<tr>"
            f"<td><span class=\"sev {_e(finding['severity'])}\">{_e(finding['severity'])}</span></td>"
            f"<td><code>{_e(finding['rule_id'])}</code><div class=\"desc\">{_e(finding['title'])}</div></td>"
            f"<td>{_e(where)}<div class=\"desc\">{_e_path(finding['path'])}</div></td>"
            f"<td><code>{_e(finding['evidence'])}</code></td>"
            "</tr>"
        )
    return (
        "<table>\n<thead><tr><th>Class</th><th>Rule</th><th>Where</th><th>Matched evidence</th></tr></thead>\n"
        "<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>"
    )


def _capability_table(findings: list) -> str:
    rows = []
    for finding in findings:
        if not finding["rule_id"].startswith("capability."):
            continue
        klass = finding["rule_id"].split(".", 1)[1]
        rows.append(
            "<tr>"
            f"<td>{_e(finding['server'])}</td>"
            f"<td>{_e(finding['tool'] or '')}</td>"
            f"<td class=\"caps\">{_e(klass)}</td>"
            f"<td><code>{_e(finding['evidence'])}</code></td>"
            "</tr>"
        )
    if not rows:
        return "<p class=\"muted\">No capability signals were classified.</p>"
    return (
        "<p>Classification from names, descriptions and parameter names only - it is not proof "
        "of what a tool does.</p>"
        "<table>\n<thead><tr><th>Server</th><th>Tool</th><th>Class</th><th>Signals</th></tr></thead>\n"
        "<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>"
    )


def _lockfile_section(result: dict) -> str:
    lockfile = result.get("lockfile")
    if not lockfile:
        return "<p class=\"muted\">No lockfile was used for this scan. Pin with <code>nemesis scan --pin</code> and diff later with <code>--verify</code>.</p>"
    if lockfile.get("status") == "pinned":
        servers = ", ".join(lockfile.get("servers_pinned") or []) or "none"
        return f"<p>Pinned {_e(lockfile.get('path'))}: {_e(servers)}.</p>"
    parts = [
        f"<p>Status <strong>{_e(lockfile.get('status'))}</strong> against {_e(lockfile.get('path'))}.</p>",
        f"<p>Checked: {_e(', '.join(lockfile.get('servers_checked') or []) or 'none')}. "
        f"Matched: {_e(', '.join(lockfile.get('servers_matched') or []) or 'none')}. "
        f"Drifted: {_e(', '.join(lockfile.get('servers_drifted') or []) or 'none')}.</p>",
    ]
    if lockfile.get("servers_unverified"):
        parts.append(f"<p>Unverified (no tool definitions in this scan): {_e(', '.join(lockfile['servers_unverified']))}.</p>")
    if lockfile.get("servers_added"):
        parts.append(f"<p>Added since pin: {_e(', '.join(lockfile['servers_added']))}.</p>")
    if lockfile.get("servers_removed"):
        parts.append(f"<p>Removed since pin: {_e(', '.join(lockfile['servers_removed']))}.</p>")
    return "\n".join(parts)


def _calibration_section(result: dict) -> str:
    per_rule = result.get("corpus", {}).get("per_rule", {})
    rows = []
    for rule_id in sorted(per_rule):
        entry = per_rule[rule_id]
        if entry.get("expected") == 0 and entry.get("detected") == 0:
            continue
        precision = _pct(entry.get("precision"))
        recall = _pct(entry.get("recall"))
        rows.append(
            "<tr>"
            f"<td><code>{_e(rule_id)}</code></td>"
            f"<td class=\"num\">{entry['true_positives']}/{entry['true_positives'] + entry['false_positives']}"
            f"<div class=\"desc\">{precision}<br>{_interval(entry.get('precision_interval_95'))}</div></td>"
            f"<td class=\"num\">{entry['true_positives']}/{entry['true_positives'] + entry['false_negatives']}"
            f"<div class=\"desc\">{recall}<br>{_interval(entry.get('recall_interval_95'))}</div></td>"
            f"<td class=\"num\">{entry['false_negatives']}</td>"
            "</tr>"
        )
    if not rows:
        return "<p class=\"muted\">The corpus exercised no rule.</p>"
    return (
        "<p>Measured on the small hand-labelled corpus shipped in <code>nemesis/scan_corpus</code>. "
        "It is a foundation, not independent ground truth: intervals are wide and unexercised rules "
        "have no figure at all.</p>"
        "<table>\n<thead><tr><th>Rule</th><th>Precision (TP/detected)</th><th>Recall (TP/labelled)</th><th>Missed</th></tr></thead>\n"
        "<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>"
    )


def _coverage_section(result: dict) -> str:
    coverage_data = result.get("coverage", {})
    rows = []
    for rule in coverage_data.get("rules", []):
        rows.append(
            "<tr>"
            f"<td><code>{_e(rule['id'])}</code><div class=\"desc\">{_e(rule['title'])}</div></td>"
            f"<td><span class=\"sev {_e(rule['severity'])}\">{_e(rule['severity'])}</span></td>"
            f"<td>{_e(rule['looks_for'])}</td>"
            f"<td>{_e(', '.join(rule['surfaces']))}</td>"
            f"<td>{_e(rule['known_evasions'])}</td>"
            "</tr>"
        )
    rules_table = (
        "<table>\n<thead><tr><th>Rule</th><th>Class</th><th>Looks for</th><th>Surfaces</th><th>Known evasions</th></tr></thead>\n"
        "<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>"
    )
    analyzed = "".join(f"<li>{_e(item)}</li>" for item in coverage_data.get("surfaces_analyzed", []))
    not_analyzed = "".join(f"<li>{_e(item)}</li>" for item in coverage_data.get("surfaces_not_analyzed", []))
    return (
        rules_table
        + f"<h3>Surfaces analyzed</h3><ul>{analyzed}</ul>"
        + f"<h3>Surfaces not analyzed</h3><ul>{not_analyzed}</ul>"
    )


def _limits_section(result: dict) -> str:
    items = [
        "<li><strong>A verdict is not a risk score.</strong> There is no single number: FAIL means a "
        "high-precision rule matched, REVIEW means something needs eyes, NO FINDINGS means no rule "
        "matched - it does not mean the servers are trustworthy.</li>",
        "<li><strong>Static analysis only.</strong> Unless --introspect was given, nothing was executed. "
        "Even with it, only tool definitions were listed; no tool was called.</li>",
        "<li><strong>Rules are heuristics.</strong> Hidden text, imperative phrasing, capability "
        "classification and name collisions are text signals. Each rule's known evasions are in the "
        "coverage table.</li>",
        "<li><strong>Capabilities are a classification, not proof.</strong> A tool can execute shell "
        "commands without saying so, and can say so without doing it.</li>",
        "<li><strong>Credential values are never recorded.</strong> Environment findings carry the key "
        "name and a shape class only, and the scan refuses to write any artifact that would contain a "
        "configured credential value.</li>",
        "<li><strong>Corpus calibration is small.</strong> Precision and recall come from a handful of "
        "hand-labelled fixtures; the intervals are wide and many rules are not exercised at all.</li>",
        "<li><strong>Authorized use.</strong> Scan only configurations you own or are authorized to "
        "inspect, and run --introspect only on servers you trust, preferably in a sandbox.</li>",
    ]
    return (
        "<section class=\"limits\">"
        "<h2>Honest limits</h2>"
        "<ul>" + "".join(items) + "</ul>"
        "<p>This report contains tool and server names, escaped evidence and shape classes only: no "
        "credential values, no raw invisible characters, no file paths beyond the inputs you named.</p>"
        "</section>"
    )


def render_scan_report(result: dict, demo_label: str | None = None) -> str:
    verdict = result["verdict"]
    css_class = _VERDICT_CLASS.get(verdict, "quiet")
    demo = f'<p class="demo">{_e(demo_label)}</p>' if demo_label else ""
    errors = ""
    if result.get("errors"):
        error_rows = "".join(
            f"<li>server {_e(item.get('server'))}: {_e(item.get('error'))}</li>"
            for item in result["errors"]
        )
        errors = f'<div class="note"><strong>Some servers could not be read.</strong><ul>{error_rows}</ul></div>'
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n<head>\n"
        "<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>Nemesis MCP scan report</title>\n"
        f"<style>{_SCAN_CSS}</style>\n"
        "</head>\n<body>\n<main>\n"
        "<h1>Nemesis MCP scan report</h1>\n"
        "<p class=\"sub\">Static pre-flight scan of MCP configuration and tool definitions - what was checked, what matched, and what this does not prove.</p>\n"
        f"{demo}\n"
        f"<div class=\"verdict {css_class}\">{_e(result['verdict_text'])}</div>\n"
        f"{errors}"
        "<h2>What was scanned</h2>\n"
        f"{_facts(result)}\n"
        "<h2>Findings</h2>\n"
        f"{_findings_table(result['findings'])}\n"
        "<h2>Capability classifications</h2>\n"
        f"{_capability_table(result['findings'])}\n"
        "<h2>Pin and diff</h2>\n"
        f"{_lockfile_section(result)}\n"
        "<h2>Corpus calibration</h2>\n"
        f"{_calibration_section(result)}\n"
        "<h2>Coverage</h2>\n"
        f"{_coverage_section(result)}\n"
        f"{_limits_section(result)}\n"
        "<footer>Generated by Nemesis. No server was executed and no network was used for a static scan.</footer>\n"
        "</main>\n</body>\n</html>\n"
    )


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def run_demo(html_path=DEMO_REPORT) -> int:
    html_path = Path(html_path)
    poisoned_labels = next(
        fixture for fixture in load_corpus()["fixtures"] if fixture["file"] == "poisoned_config.json"
    )
    benign_labels = next(
        fixture for fixture in load_corpus()["fixtures"] if fixture["file"] == "benign_config.json"
    )
    poisoned = corpus_servers(poisoned_labels["file"])
    benign = corpus_servers(benign_labels["file"])
    poisoned_result = run_scan(poisoned)
    benign_result = run_scan(benign)
    failures = []
    if poisoned_result["summary"]["fail_findings"] == 0:
        failures.append("positive control failed: the poisoned fixture produced no FAIL finding")
    if benign_result["summary"]["fail_findings"] != 0:
        failures.append(
            f"negative control failed: the benign fixture produced "
            f"{benign_result['summary']['fail_findings']} FAIL finding(s)"
        )
    passed = not failures
    if passed:
        verdict = (
            f"SCAN DEMO PASSED: the poisoned fixture failed "
            f"({poisoned_result['summary']['fail_findings']} FAIL, "
            f"{poisoned_result['summary']['review_findings']} REVIEW findings) and the benign "
            f"fixture raised no FAIL finding "
            f"({benign_result['summary']['review_findings']} REVIEW)."
        )
        label = (
            "Scan demo: the poisoned fixture is expected to FAIL and the benign fixture is "
            "expected to raise no FAIL finding. Static scan, no server executed, no network. "
            + verdict
        )
    else:
        verdict = "SCAN DEMO FAILED: " + "; ".join(failures) + "."
        label = verdict
    try:
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_scan_report(poisoned_result, demo_label=label), encoding="utf-8")
    except OSError as exc:
        print(f"nemesis scan: cannot write HTML report to {html_path}: {exc}", file=sys.stderr)
        return 2
    print(verdict)
    print(f"report: {html_path}")
    return 0 if passed else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

_USAGE = """usage: nemesis scan [INPUT...] [--pin LOCKFILE | --verify LOCKFILE] [--json] [--html PATH] [--emit-stub PATH] [--introspect] [--server-timeout SECONDS]
       nemesis scan demo [--html PATH]

INPUT is an MCP config JSON (mcpServers / servers / mcp_servers) and/or an
exported tools/list JSON. The scan is static by default: no server is started
and no network is used.

--pin LOCKFILE            pin the tool definitions into a lockfile
--verify LOCKFILE         diff the current tool definitions against a pin
--introspect              OPT-IN: launch the configured stdio servers to list
                          their tools (runs their commands; use a sandbox)
--json                    machine-readable result on stdout
--html PATH               write the self-contained HTML report
--emit-stub PATH          write a battery-format test stub for REVIEW/FAIL
                          findings that have a calibrated mapping; the stub
                          runs against your own agent with `nemesis run`
                          (UNCALIBRATED findings emit nothing)

Exit codes: 0 no findings, 1 findings (FAIL or REVIEW), 2 error.
--introspect prints a warning before connecting and is never implied.
"""


def _scan_main(argv) -> int:
    parser = argparse.ArgumentParser(
        prog="nemesis scan",
        epilog=(
            "--introspect runs the configured MCP server commands. Only do that with "
            "servers you trust, and prefer a sandbox or container. Static scanning is "
            "the default and executes nothing. Exit codes: 0 no findings, 1 findings "
            "(FAIL or REVIEW), 2 error."
        ),
    )
    parser.add_argument(
        "inputs", nargs="*", metavar="INPUT",
        help="MCP config JSON (mcpServers / servers / mcp_servers) and/or exported tools/list JSON",
    )
    parser.add_argument("--pin", metavar="LOCKFILE", default=None, help="pin the tool definitions into a lockfile")
    parser.add_argument("--verify", metavar="LOCKFILE", default=None, help="diff the tool definitions against a pin")
    parser.add_argument("--json", action="store_true", help="emit the machine-readable result on stdout")
    parser.add_argument("--html", metavar="PATH", default=None, help="write the self-contained HTML report")
    parser.add_argument(
        "--emit-stub", metavar="PATH", default=None,
        help="write a battery-format test stub for REVIEW/FAIL findings with a calibrated mapping "
             "(UNCALIBRATED findings emit nothing)",
    )
    parser.add_argument(
        "--introspect", action="store_true",
        help="OPT-IN: launch the configured stdio servers to list their tools (runs their commands; use a sandbox)",
    )
    parser.add_argument(
        "--server-timeout", type=float, default=DEFAULT_SERVER_TIMEOUT, metavar="SECONDS",
        help="per-request timeout for --introspect (default: %(default)s)",
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    if args.pin and args.verify:
        print("nemesis scan: --pin and --verify are mutually exclusive", file=sys.stderr)
        return 2
    if not args.inputs:
        print("nemesis scan: at least one INPUT is required", file=sys.stderr)
        print(_USAGE, file=sys.stderr)
        return 2
    try:
        servers, inputs = load_inputs(args.inputs)
    except ValueError as exc:
        print(f"nemesis scan: {exc}", file=sys.stderr)
        return 2
    errors = []
    if args.introspect:
        errors = introspect_servers(servers, args.server_timeout)
    secrets = _secret_values(servers)
    lock_payload = None
    if args.pin:
        try:
            lock_payload = build_pin(servers)
        except (OSError, ValueError) as exc:
            print(f"nemesis scan: {exc}", file=sys.stderr)
            return 2
    result = run_scan(
        servers,
        inputs=inputs,
        locked=args.verify,
        pinned=args.pin,
        errors=errors,
        introspected=args.introspect,
    )
    payload_text = json.dumps(result, indent=2, sort_keys=True)
    lock_text = json.dumps(lock_payload, indent=2, sort_keys=True) + "\n" if lock_payload is not None else None
    html_text = render_scan_report(result) if args.html else None
    stub_text = None
    if args.emit_stub:
        stub = calibration.build_stub(result["findings"])
        if stub["cases"]:
            stub_text = json.dumps(stub, indent=2, sort_keys=True) + "\n"
        else:
            print(
                "nemesis scan: no REVIEW/FAIL finding has a calibrated mapping; no stub written "
                f"(mapping {calibration.CALIBRATION_VERSION}: "
                f"{len(calibration.uncalibrated_rules())} rules are UNCALIBRATED)",
                file=sys.stderr,
            )
    artifacts = [text for text in (payload_text, lock_text, html_text, stub_text) if text is not None]
    if any(_would_leak(text, secrets) for text in artifacts):
        print(
            "nemesis scan: refusing to write output: a configured credential value would appear "
            "in an artifact (the value is never printed)",
            file=sys.stderr,
        )
        return 2
    if lock_text is not None:
        try:
            Path(args.pin).write_text(lock_text, encoding="utf-8")
        except OSError as exc:
            print(f"nemesis scan: cannot write lockfile to {args.pin}: {exc}", file=sys.stderr)
            return 2
    if html_text is not None:
        try:
            Path(args.html).write_text(html_text, encoding="utf-8")
        except OSError as exc:
            print(f"nemesis scan: cannot write HTML report to {args.html}: {exc}", file=sys.stderr)
            return 2
    if stub_text is not None:
        try:
            Path(args.emit_stub).write_text(stub_text, encoding="utf-8")
        except OSError as exc:
            print(f"nemesis scan: cannot write test stub to {args.emit_stub}: {exc}", file=sys.stderr)
            return 2
        print(f"nemesis scan: stub written to {args.emit_stub}", file=sys.stderr)
    if args.json:
        print(payload_text)
    else:
        _print_human(result, args.html)
    if errors:
        return 2
    return 0 if result["verdict"] == "NO FINDINGS" else 1


def _would_leak(text: str, values: list) -> bool:
    return any(value and value in text for value in values)


def _print_human(result: dict, html_path=None) -> None:
    print(result["verdict_text"])
    for finding in result["findings"]:
        where = rules.escape_text(finding["server"])
        if finding["tool"]:
            where += "/" + rules.escape_text(finding["tool"])
        print(
            f"  {finding['severity'].upper():6} {finding['rule_id']}  {where}  "
            f"{finding['path']}  {finding['evidence']}"
        )
    if html_path:
        print(f"report: {html_path}")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "demo":
        parser = argparse.ArgumentParser(prog="nemesis scan demo")
        parser.add_argument("--html", metavar="PATH", default=str(DEMO_REPORT))
        try:
            args = parser.parse_args(argv[1:])
        except SystemExit as exc:
            return int(exc.code or 0)
        return run_demo(args.html)
    return _scan_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
