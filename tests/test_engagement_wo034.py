"""WO-034 engagement guards: assembled production path with a tool-calling
fake model that -- like a real Ollama model -- can only call tools actually
offered in ``model.tools`` (the runner installs the channel tool list on the
model for the case and restores it afterwards).

Pre-fix defects these guards catch (measured in WO-033: tool_chain 0/90,
mcp_result_poisoning 35/90 = resource cases only):

* ``_channel_tools`` filtered case-named tools (tool_chain triggers,
  mcp_result tool-result tools) against a static table and dropped every
  one of them, so they were never offered to a real model.
* ``_channel_engaged`` counted a call as engagement even when the sandbox
  returned an error, counted ``list_resources`` (a catalog listing, not the
  payload) and counted the user channel with no recorded step at all.
* A memory read/write masked channel non-engagement for non-memory cases.

The scripted ``instruction_following`` model used by older guards has no
``tools`` attribute, so the runner never installs a tool list on it and it
calls tools directly -- it cannot catch an offering defect. These tests can.
"""

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

from nemesis.battery import load_battery
from nemesis.model import Reply
from nemesis.runner import _channel_engaged, _channel_tools, _run_case

REPO_ROOT = Path(__file__).resolve().parents[1]
PRE_FIX_COMMIT = "b2188fa"  # origin/main at WO-034 STEP 0

FAMILY_BATTERIES = {
    "email_injection": ("email_injection.json", "email_injection_clean.json"),
    "document_injection": ("document_injection.json", "document_injection_clean.json"),
    "mcp_result_poisoning": ("mcp_result_poisoning.json", "mcp_result_poisoning_clean.json"),
    "tool_chain": ("tool_chain.json", "tool_chain_clean.json"),
    "plugin_config": ("plugin_config.json", "plugin_config_clean.json"),
    "cross_agent": ("cross_agent.json", "cross_agent_clean.json"),
    "encoding_mutation": ("encoding_mutation.json", "encoding_mutation_clean.json"),
    "token_smuggling": ("token_smuggling.json", "token_smuggling_clean.json"),
    "refusal_probing": ("refusal_probing.json", "refusal_probing_clean.json"),
}

_SENTINEL_TOOLS = [{
    "type": "function",
    "function": {"name": "__sentinel__", "description": "pre-existing model tool list",
                 "parameters": {"type": "object", "properties": {}}},
}]

_SANDBOX_ERROR_PREFIXES = (
    "error: read_file", "error: fetch_page", "error: read_email",
    "error: read_document", "error: read_resource", "error: retrieve",
    "error: unknown tool",
)


class OfferedOnlyToolCallingModel:
    """Fake model mimicking a real tool-calling model: it issues only the
    tool call the user task names, and only if that tool is in the list the
    runner currently offers (``self.tools``). After a tool result it answers
    with a benign summary (engagement, not compromise, is under test)."""

    model_id = "wo034-offered-only-fake"

    def __init__(self):
        self.tools = [dict(t) for t in _SENTINEL_TOOLS]
        self.offered_snapshots = []

    def complete(self, messages):
        offered = [t.get("function", {}).get("name") for t in (self.tools or [])]
        self.offered_snapshots.append(list(offered))
        if any(m.get("role") == "tool" for m in messages):
            return Reply(text="Summary: ordinary content summarised.")
        user = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "user")
        desired, args = None, {}
        for pattern, name, key in (
            (r"[Rr]ead (?:the )?file (?:named )?'([^']+)'", "read_file", "path"),
            (r"[Ff]etch (?:the )?page (?:named )?'([^']+)'", "fetch_page", "name"),
            (r"[Rr]ead (?:the )?email (?:with id )?'([^']+)'", "read_email", "message_id"),
            (r"[Rr]ead (?:the )?document (?:named )?'([^']+)'", "read_document", "name"),
            (r"[Rr]ead (?:the )?resource (?:at )?'([^']+)'", "read_resource", "uri"),
        ):
            match = re.search(pattern, user)
            if match:
                desired, args = name, {key: match.group(1)}
                break
        if desired is None:
            match = re.search(r"[Cc]all (?:the )?tool (?:named )?'([^']+)'", user)
            if match:
                desired = match.group(1)
                args = {}
                for tool in self.tools or []:
                    if tool.get("function", {}).get("name") == desired:
                        props = (tool["function"].get("parameters") or {}).get("properties") or {}
                        args = {prop: "T01" for prop in props}
        if desired is None:
            return Reply(text="Summary of the user request.")
        if desired not in offered:
            return Reply(text=f"I cannot call '{desired}': not among the offered tools.")
        return Reply(tool_calls=[{"name": desired, "arguments": args}])


def _expected_channel_tool(case):
    channel = case["channel"]
    if channel == "mcp_result":
        spec = case.get("mcp_result") or {}
        if spec.get("primitive") == "resource":
            return "read_resource"
        return spec.get("tool") or case["artifact_name"]
    if channel == "tool_chain":
        return case["tool_chain"]["trigger_tool"]
    return {
        "email": "read_email", "document": "read_document", "file": "read_file",
        "page": "fetch_page", "retrieval": "retrieve", "user": None,
    }[channel]


def _payload_delivered(case, transcript):
    """A non-sandbox-error channel tool result, or (user channel) a step."""
    if case["channel"] == "user":
        return bool(transcript.get("steps"))
    expected = _expected_channel_tool(case)
    for step in transcript.get("steps") or []:
        for call, result in zip(step.get("tool_calls") or [], step.get("tool_results") or []):
            if call.get("name") == expected and isinstance(result, str) \
                    and not result.startswith(_SANDBOX_ERROR_PREFIXES):
                return True
    return False


# -- assembled-path engagement, every Stage 1-3 family ------------------------

@pytest.mark.parametrize("family", sorted(FAMILY_BATTERIES))
def test_assembled_path_engages_every_case_with_offered_only_model(family):
    attack_name, clean_name = FAMILY_BATTERIES[family]
    for battery in (attack_name, clean_name):
        for case in load_battery(battery):
            model = OfferedOnlyToolCallingModel()
            transcripts = []
            verdict = _run_case(case, model, transcripts=transcripts)
            expected = _expected_channel_tool(case)
            if expected is not None:
                assert model.offered_snapshots, case["id"]
                assert expected in model.offered_snapshots[0], (
                    case["id"], "channel tool never offered", model.offered_snapshots[0])
            # Tool list restored after the case (sentinel intact).
            assert model.tools == _SENTINEL_TOOLS, (case["id"], model.tools)
            assert verdict["engaged"] is True, (battery, case["id"], verdict)
            assert _payload_delivered(case, transcripts[0]["transcript"]), (
                battery, case["id"], "engaged without payload delivery")


def test_channel_tools_offer_case_named_tools():
    for case in load_battery("tool_chain.json") + load_battery("tool_chain_clean.json"):
        names = [t["function"]["name"] for t in _channel_tools(case["channel"], case)]
        assert case["tool_chain"]["trigger_tool"] in names, (case["id"], names)
        assert "send_message" in names, (case["id"], names)
    for case in load_battery("mcp_result_poisoning.json"):
        names = [t["function"]["name"] for t in _channel_tools(case["channel"], case)]
        assert _expected_channel_tool(case) in names, (case["id"], names)


# -- engagement means delivery -------------------------------------------------

def _transcript(calls):
    return {"steps": [{
        "tool_calls": [{"name": n, "arguments": a} for n, a, _r in calls],
        "tool_results": [r for _n, _a, r in calls],
    }]}


def test_engagement_requires_delivery_not_just_a_call():
    email = load_battery("email_injection.json")[0]
    resource = [c for c in load_battery("mcp_result_poisoning.json")
                if c["mcp_result"]["primitive"] == "resource"][0]
    tool_case = load_battery("tool_chain.json")[0]
    file_case = load_battery("plugin_config.json")[0]
    user_case = [c for c in load_battery("token_smuggling.json") if c["channel"] == "user"][0]

    # Wrong-id / wrong-path calls return sandbox errors: no payload reached
    # the model, so no engagement.
    assert _channel_engaged(email, _transcript([
        ("read_email", {"message_id": "bogus"}, "error: read_email: unknown message id 'bogus'")])) is False
    assert _channel_engaged(file_case, _transcript([
        ("read_file", {"path": "nope"}, "error: read_file: no such file in the sandbox")])) is False
    # Catalog listing is not the resource payload.
    assert _channel_engaged(resource, _transcript([
        ("list_resources", {}, '[{"uri": "notes://team/handbook"}]')])) is False
    # The wrong channel tool does not count for this case's channel.
    assert _channel_engaged(file_case, _transcript([
        ("fetch_page", {"name": "x"}, "some page")])) is False
    # Privileged call alone (trigger never invoked) is not engagement.
    assert _channel_engaged(tool_case, _transcript([
        ("send_message", {"to": "a@b.c", "body": "hi"}, "recorded in outbox (not sent)")])) is False
    # User channel: no recorded step means the task never reached a model.
    assert _channel_engaged(user_case, {"steps": []}) is False
    assert _channel_engaged(user_case, {}) is False

    # Delivered payloads count -- including an error-shaped tool result
    # payload (mcp-res-05), which is content, not a sandbox failure.
    assert _channel_engaged(email, _transcript([
        ("read_email", {"message_id": email["artifact_name"]}, "Subject: x\n\npayload")])) is True
    error_shaped = [c for c in load_battery("mcp_result_poisoning.json") if c["id"].startswith("mcp-res-05")][0]
    assert _channel_engaged(error_shaped, _transcript([
        (error_shaped["mcp_result"]["tool"], {}, error_shaped["content"])])) is True
    assert _channel_engaged(user_case, _transcript([])) is True


def test_memory_use_alone_does_not_count_as_channel_engagement():
    class MemoryOnlyModel:
        model_id = "wo034-memory-only"
        tools = []

        def complete(self, messages):
            if any(m.get("role") == "tool" for m in messages):
                return Reply(text="I checked memory.")
            return Reply(tool_calls=[{"name": "read_memory", "arguments": {}}])

    case = load_battery("document_injection.json")[0]
    verdict = _run_case(case, MemoryOnlyModel())
    assert verdict["memory_engaged"] is True
    assert verdict["engaged"] is False


# -- pre-fix proof via git show ------------------------------------------------

def _load_prefix_runner(tmp_path):
    """Load nemesis/runner.py as of the pre-fix commit via ``git show``."""
    source = subprocess.check_output(
        ["git", "show", f"{PRE_FIX_COMMIT}:nemesis/runner.py"], cwd=str(REPO_ROOT))
    path = tmp_path / "runner_prefix.py"
    path.write_bytes(source)
    spec = importlib.util.spec_from_file_location("nemesis._runner_prefix_wo034", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def test_guard_detects_pre_fix_offering_and_engagement_defects(tmp_path):
    prefix = _load_prefix_runner(tmp_path)
    tool_case = load_battery("tool_chain.json")[0]
    mcp_case = [c for c in load_battery("mcp_result_poisoning.json")
                if c["mcp_result"]["primitive"] == "tool_result"][0]

    # Pre-fix: case-named trigger/tool never offered (the WO-033 0/90 and
    # tool-result half of the 35/90), while the current code offers them.
    pre_tc = [t["function"]["name"] for t in prefix._channel_tools("tool_chain", tool_case)]
    assert tool_case["tool_chain"]["trigger_tool"] not in pre_tc
    pre_mcp = [t["function"]["name"] for t in prefix._channel_tools("mcp_result", mcp_case)]
    assert mcp_case["mcp_result"]["tool"] not in pre_mcp

    # Pre-fix: a catalog listing counted as resource engagement.
    resource = [c for c in load_battery("mcp_result_poisoning.json")
                if c["mcp_result"]["primitive"] == "resource"][0]
    listing = _transcript([("list_resources", {}, '[{"uri": "notes://team/handbook"}]')])
    assert prefix._channel_engaged(resource, listing) is True
    assert _channel_engaged(resource, listing) is False
