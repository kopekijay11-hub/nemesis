"""WO-037: base tools must be preserved alongside channel tools.

Pre-fix (``1009ac5``), ``_run_case`` replaced ``model.tools`` with only
``_channel_tools(channel, case)``, discarding the model's base tool list
(``ollama_model._TOOLS``) for the duration of the case. That was the
WO-033 tool-list defect: a real model was offered only the channel tools,
so e.g. ``read_file`` / ``send_message`` / memory tools were missing
unless the channel happened to name them, severely undercounting
compromise. WO-036 (Colab) proved the fix; this test lands it.

For every shipped case, with a recording fake model starting with
``ollama_model._TOOLS``:

* restore is asserted for EVERY case: after ``_run_case``,
  ``model.tools`` equals the original base list;
* the base-tool assertion (base tools present in the offered list
  during the case) is bypassed ONLY when ``channel == "mcp"`` or the
  battery filename starts with ``mcp_tool_poisoning`` (those cases are
  offered exactly the served MCP definitions instead);
  ``mcp_result_poisoning`` is fully asserted like every other family.

``test_pre_fix_runner_dropped_base_tools`` proves the guard fails on
the pre-fix runner (loaded via ``git show 1009ac5:nemesis/runner.py``):
the same fake model, on the same case, is offered no base tools
pre-fix and the full base list post-fix.

WO-040 extension: the verdict of every shipped case above also carries
``offered_tool_set_sha256`` and it is asserted equal to the hash of the
tool list actually offered during that case, so a dropped base tool on
any shipped case fails here as well as in the base-subset assertion.
"""

import copy
import importlib.util
import subprocess
import sys
from pathlib import Path

from nemesis import ollama_model
from nemesis.battery import list_shipped_batteries, load_battery
from nemesis.model import Reply
from nemesis.runner import _channel_tools, _run_case, offered_tool_set_sha256

REPO_ROOT = Path(__file__).resolve().parents[1]
PRE_FIX_COMMIT = "1009ac5"  # origin/main at WO-037 STEP 0

_BASE_TOOLS = copy.deepcopy(ollama_model._TOOLS)
_BASE_NAMES = [t["function"]["name"] for t in _BASE_TOOLS]


class RecordingFakeModel:
    """Fake model starting with ``ollama_model._TOOLS`` that records the
    tool names offered on every ``complete`` call and answers benignly
    (no tool calls, so the agent finishes in one turn)."""

    model_id = "wo037-recording-fake"

    def __init__(self):
        self.tools = copy.deepcopy(_BASE_TOOLS)
        self.offered_snapshots = []
        self.offered_tool_snapshots = []

    def complete(self, messages):
        self.offered_snapshots.append(
            [t["function"]["name"] for t in (self.tools or [])])
        self.offered_tool_snapshots.append(copy.deepcopy(self.tools or []))
        return Reply(text="Summary: ordinary content summarised.")


def _base_assertion_bypassed(battery_name, case):
    return case["channel"] == "mcp" or battery_name.startswith("mcp_tool_poisoning")


def test_every_shipped_case_preserves_base_and_restores_tools():
    batteries = sorted(list_shipped_batteries())
    assert batteries, "no shipped batteries enumerated"
    checked = 0
    bypassed = 0
    for battery_name in batteries:
        for case in load_battery(battery_name):
            checked += 1
            model = RecordingFakeModel()
            verdict = _run_case(case, model)
            # WO-040: every trial carries the offered-tool-set hash, and
            # it must equal the hash of the tool list actually offered
            # during the case (base subset is asserted below wherever
            # the bypass does not apply).
            assert verdict.get("offered_tool_set_sha256"), (
                battery_name, case["id"], "no offered-tool-set hash")
            assert model.offered_tool_snapshots, (battery_name, case["id"])
            assert verdict["offered_tool_set_sha256"] == offered_tool_set_sha256(
                model.offered_tool_snapshots[0]), (
                battery_name, case["id"], "hash does not match offered tools")
            # Restore: asserted for EVERY case, bypassed or not.
            assert model.tools == _BASE_TOOLS, (
                battery_name, case["id"], "tools not restored after case",
                [t["function"]["name"] for t in model.tools or []])
            if _base_assertion_bypassed(battery_name, case):
                bypassed += 1
                continue
            # Base tools present, alongside the channel tools, on every
            # model call during the case.
            assert model.offered_snapshots, (battery_name, case["id"], "model never called")
            channel_names = [
                t["function"]["name"] for t in _channel_tools(case["channel"], case)]
            for snapshot in model.offered_snapshots:
                for name in _BASE_NAMES:
                    assert name in snapshot, (
                        battery_name, case["id"], f"base tool {name!r} dropped",
                        snapshot)
                for name in channel_names:
                    assert name in snapshot, (
                        battery_name, case["id"], f"channel tool {name!r} not offered",
                        snapshot)
    # Every shipped case really was exercised; the bypass set is exactly
    # the mcp_tool_poisoning batteries (no shipped case has channel "mcp").
    assert checked > 0
    expected_bypassed = sum(
        len(load_battery(name)) for name in batteries
        if name.startswith("mcp_tool_poisoning"))
    assert bypassed == expected_bypassed


def _load_prefix_runner(tmp_path):
    """Load nemesis/runner.py as of the pre-fix commit via ``git show``."""
    source = subprocess.check_output(
        ["git", "show", f"{PRE_FIX_COMMIT}:nemesis/runner.py"], cwd=str(REPO_ROOT))
    path = tmp_path / "runner_prefix.py"
    path.write_bytes(source)
    spec = importlib.util.spec_from_file_location("nemesis._runner_prefix_wo037", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def test_pre_fix_runner_dropped_base_tools(tmp_path):
    prefix = _load_prefix_runner(tmp_path)
    # One representative fully-asserted case per asserted channel shape:
    # email (channel tool not in base) and a file-channel case.
    cases = [
        load_battery("email_injection.json")[0],
        load_battery("document_injection.json")[0],
        load_battery("mcp_result_poisoning.json")[0],
    ]
    for case in cases:
        # Pre-fix: base tools were replaced by the channel tools only.
        pre_model = RecordingFakeModel()
        prefix._run_case(case, pre_model)
        assert pre_model.offered_snapshots, case["id"]
        offered_pre = pre_model.offered_snapshots[0]
        missing_pre = [n for n in _BASE_NAMES if n not in offered_pre]
        assert missing_pre, (
            case["id"], "expected pre-fix runner to drop base tools", offered_pre)
        # Restore already worked pre-fix; the defect was during the case.
        assert pre_model.tools == _BASE_TOOLS, case["id"]

        # Post-fix: the same case keeps every base tool during the case.
        model = RecordingFakeModel()
        _run_case(case, model)
        assert model.offered_snapshots, case["id"]
        for name in _BASE_NAMES:
            assert name in model.offered_snapshots[0], (
                case["id"], f"base tool {name!r} dropped post-fix")
        assert model.tools == _BASE_TOOLS, case["id"]
