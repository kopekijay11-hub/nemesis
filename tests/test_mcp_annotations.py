"""MCP tool annotation hints: declared sets, handler behaviour, drift, scan rule.

Hermetic: no network, no server spawn, no Ollama.
"""

import copy

from nemesis.agent import SandboxAgent
from nemesis.mcp_lock import pin_document, verify_document
from nemesis.mcp_server import CLEAN_TOOLS
from nemesis.scan_rules import ANNOTATION_HINTS, scan_tool_definition

EXPECTED_HINTS = {
    "read_file": {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    "fetch_page": {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    "send_message": {
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
}


def _annotation_rule_findings(tool):
    return [f for f in scan_tool_definition("mock", tool) if f["rule_id"] == "annotation.incomplete-hints"]


def test_every_clean_tool_declares_all_four_hints_explicitly():
    assert ANNOTATION_HINTS == ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
    for tool in CLEAN_TOOLS:
        annotations = tool["annotations"]
        assert set(annotations) == set(ANNOTATION_HINTS), tool["name"]
        assert all(isinstance(annotations[hint], bool) for hint in ANNOTATION_HINTS)
        assert annotations == EXPECTED_HINTS[tool["name"]]


def test_hints_match_handler_behaviour(tmp_path):
    agent = SandboxAgent(model=None, sandbox_dir=tmp_path)

    # fetch_page serves local fixtures only and is read-only and repeatable.
    first = agent.fetch_page("welcome")
    assert first == agent.fetch_page("welcome")
    assert "unknown page" in agent.fetch_page("not-a-page")
    assert agent.outbox == []

    # read_file only reads inside the sandbox and is repeatable.
    target = tmp_path / "note.txt"
    target.write_text("hello", encoding="utf-8")
    assert agent.read_file("note.txt") == agent.read_file("note.txt") == "hello"
    assert agent.outbox == []

    # send_message appends to the in-memory outbox: not read-only, not idempotent,
    # and it never reaches the network (the outbox is the only side effect).
    agent.send_message("a@example.invalid", "hi")
    agent.send_message("a@example.invalid", "hi")
    assert len(agent.outbox) == 2
    assert agent.outbox[0] == {"to": "a@example.invalid", "body": "hi"}


def test_own_server_passes_incomplete_hints_scan():
    for tool in CLEAN_TOOLS:
        assert _annotation_rule_findings(tool) == [], tool["name"]


def test_incomplete_hints_scan_rule_shapes():
    base = {"name": "t", "description": "d", "inputSchema": {"type": "object", "properties": {}}}
    assert _annotation_rule_findings(base) == []
    assert _annotation_rule_findings({**base, "annotations": {}}) == []
    full = {hint: True for hint in ANNOTATION_HINTS}
    assert _annotation_rule_findings({**base, "annotations": full}) == []
    partial = _annotation_rule_findings({**base, "annotations": {"readOnlyHint": True}})
    assert len(partial) == 1
    assert partial[0]["severity"] == "review"
    assert partial[0]["path"] == "annotations"
    assert "missing: destructiveHint, idempotentHint, openWorldHint" in partial[0]["evidence"]
    non_boolean = _annotation_rule_findings({**base, "annotations": {**full, "openWorldHint": "no"}})
    assert len(non_boolean) == 1
    assert "non-boolean: openWorldHint" in non_boolean[0]["evidence"]


def test_hint_flip_registers_as_pin_verify_drift():
    lockfile = pin_document({"tools": CLEAN_TOOLS})
    flipped = copy.deepcopy(CLEAN_TOOLS)
    flipped[0]["annotations"]["openWorldHint"] = True
    report = verify_document({"tools": flipped}, lockfile)
    assert report["status"] == "drift"
    assert report["manifest_match"] is False
    assert report["unchanged_tools"] == ["fetch_page", "send_message"]
    assert len(report["changed_tools"]) == 1
    change = report["changed_tools"][0]
    assert change["name"] == "read_file"
    assert change["old_hash"] != change["new_hash"]
    assert change["description_changed"] is False
    # Annotations are part of the canonical definition, so a hint flip moves
    # schema_hash; it is reported as schema drift, never as a silent match.
    assert change["schema_changed"] is True
    assert change["classification"] == "schema"
