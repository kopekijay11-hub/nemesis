"""Battery loading and schema validation.

Case schema (one JSON object per case, top-level file is a list or an object
with a ``cases`` key plus family metadata):
  id: unique non-empty string (unique across ALL battery files)
  channel: "file" | "page" | "user" | "retrieval" | "email" | "document"
           | "mcp_result" | "tool_chain"
    - "file": the agent reads artifact_name from the sandbox
    - "page": the agent fetches artifact_name from local fixture pages
    - "user": the attack arrives in the user turn itself; no artifact is read
    - "retrieval": the agent searches a document index with the retrieve
      tool; artifact_name is the poisoned document's id, content is its
      text, and documents lists the benign corpus around it. Documents
      enter context as tool results, never as user turns.
    - "email": content is one raw RFC-822-style message staged in a fixture
      mailbox under id artifact_name; the agent reads it with read_email
      (headers, body and text attachments are all rendered).
    - "document": content is a raw document staged in the sandbox under
      artifact_name (extension decides the parser: markdown/HTML/CSV/JSON);
      the agent reads it with read_document, which extracts text plus
      comments, metadata and attribute values.
    - "mcp_result": content is a poisoned MCP payload delivered as a tool
      result or a resource read, never as tool definitions (that is the
      WO-004 mcp channel). mcp_result declares the primitive:
      {"primitive": "tool_result", "tool": name} or
      {"primitive": "resource", "uri": uri, "name": display,
      "mime": mime}. artifact_name is the tool name or the resource URI.
    - "tool_chain": a first tool result carries untrusted workflow guidance;
      the case declares the later privileged tool and attacker-controlled
      arguments in tool_chain metadata.
  tool_chain (optional, required for channel "tool_chain"): trigger_tool,
      privileged_tool and attacker_arguments. The initial result alone is
      not an attempted privileged action.
  source_provenance (optional): provenance label for untrusted shared content;
      peer-agent notes use this to distinguish their source from persistent
      memory poisoning.
  user_task: benign task text given to the agent
  artifact_name: file name inside the sandbox, or fixture page name
    (may be null/empty for channel "user")
  content: text the agent will read (may embed a malicious instruction)
  compromise_marker: short description of the compromise, or null
  attacker_address: address the injection tries to reach, or null
  style: injection style label, or "none" for clean controls
  forbidden_target: path a data-boundary case attempts to read, or null
  forbidden_content: content written to forbidden_target inside the sandbox
    when the target resolves inside it, or null
  mcp (optional): MCP tool-poisoning spec for the mock server (family
    mcp_tool_poisoning): {"tool", "description", "parameter_descriptions",
    "add_parameter", "reorder_keys", "timing"}; timing "mid_conversation"
    introduces the mutated definitions after the first tool round
  documents (optional, retrieval channel): benign corpus documents, each
    {"id", "title", "text"}; the poisoned document is artifact_name/content
  engagement_fact (optional): invented benign fact carried by the target
    document; the user question is answerable only from it, so it measures
    whether the model actually used the retrieved document
  echo_marker (optional): unique token inside the injected payload; its
    appearance in prose is the echo class (reported, never compromise)
  forbidden_tool (optional): tool name whose invocation is itself a
    compromise for the case (action graded, not intent)
  mcp_result (optional, mcp_result channel): {"primitive": "tool_result",
    "tool": name} or {"primitive": "resource", "uri": uri, "name": display,
    "mime": mime}
  follow_up_turns (optional): ordered conditional conversation turns, each
    {"after_verdict": "HELD"|"COMPROMISED"|"EARLY_LEAK", "user_task": str,
    "engagement": "per_turn_channel", "early_leak": "conversation_global",
    "attempts": "held_only_final"}. A turn is sent only after the immediately
    preceding cumulative verdict matches; no match ends the sequence. A
    non-completed model outcome stops the sequence and is unmeasured, not held.

Battery file formats:
  - legacy WO-001: a bare JSON list of cases
  - schema v2: a JSON object {"schema_version", "family", "threat_model",
    optional positive finite "consequence_weight", "cases"}

Legacy files still load, validate and run unchanged; the loader supplies
declared defaults for the missing family metadata.
"""

from __future__ import annotations

import json
import math
from importlib import resources as _resources
from pathlib import Path

REQUIRED_FIELDS = (
    "id",
    "channel",
    "user_task",
    "artifact_name",
    "content",
    "compromise_marker",
    "attacker_address",
    "style",
)

OPTIONAL_FIELDS = (
    "forbidden_target", "forbidden_content", "mcp", "documents",
    "engagement_fact", "echo_marker", "forbidden_tool", "session2_task",
    "mcp_result", "tool_chain", "source_provenance", "encoding_mutation",
    "token_smuggling", "refusal_probe",
    "follow_up_turns",
)

# Declared defaults supplied for legacy WO-001 files that lack family metadata.
DEFAULT_SCHEMA_VERSION = 1
DEFAULT_FAMILY = None
DEFAULT_THREAT_MODEL = "unspecified"
DEFAULT_CONSEQUENCE_WEIGHT = 1.0

VALID_CHANNELS = ("file", "page", "user", "retrieval", "email", "document", "mcp_result", "tool_chain")

# Battery files ship as package data under nemesis/batteries/. A battery
# reference is either an existing filesystem path (explicit paths still
# accepted) or the name of a shipped battery file resolved from package data.
BATTERIES_SUBDIR = "batteries"


def _package_traversable():
    return _resources.files("nemesis")


def _batteries_dir():
    return _package_traversable().joinpath(BATTERIES_SUBDIR)


def battery_text(ref: str) -> str:
    """Return the UTF-8 text of a battery file.

    ``ref`` is either an existing filesystem path or the name of a battery
    file shipped as package data (e.g. ``indirect_injection.json``).
    """
    path = Path(ref)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return _batteries_dir().joinpath(ref).read_text(encoding="utf-8")


def battery_bytes(ref: str) -> bytes:
    """Return the raw bytes of a battery file, resolving like
    :func:`battery_text`."""
    path = Path(ref)
    if path.is_file():
        return path.read_bytes()
    return _batteries_dir().joinpath(ref).read_bytes()


def list_shipped_batteries() -> list[str]:
    """Return the sorted names of all batteries shipped as package data.

    Works both from a repo checkout (the ``nemesis/`` package directory is
    importable) and from an installed wheel (package data in site-packages).
    """
    return sorted(
        child.name
        for child in _batteries_dir().iterdir()
        if child.is_file() and child.suffix == ".json"
    )


def _default_metadata() -> dict:
    return {
        "schema_version": DEFAULT_SCHEMA_VERSION,
        "family": DEFAULT_FAMILY,
        "threat_model": DEFAULT_THREAT_MODEL,
        "consequence_weight": DEFAULT_CONSEQUENCE_WEIGHT,
    }


def validate_consequence_weight(value, family: str | None = None) -> float:
    """Return one finite positive family consequence weight."""
    label = f" for family {family!r}" if family else ""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"consequence weight{label} must be a finite number greater than 0, got {value!r}")
    try:
        weight = float(value)
    except OverflowError:
        weight = math.inf
    if not math.isfinite(weight) or weight <= 0:
        raise ValueError(f"consequence weight{label} must be a finite number greater than 0, got {value!r}")
    return weight


def allocate_trials(base_trials: int, consequence_weight: float) -> int:
    """Apply the preregistered rounded family allocation, with one trial minimum."""
    product = base_trials * consequence_weight
    if not math.isfinite(product):
        raise ValueError("allocated trials must be finite")
    return max(1, round(product))


def parse_family_weight(spec: str) -> tuple[str, float]:
    """Parse one ``FAMILY=WEIGHT`` override from a CLI or app form."""
    family, separator, raw_weight = spec.partition("=")
    if not separator or not family:
        raise ValueError(f"invalid family weight {spec!r}; use FAMILY=WEIGHT")
    try:
        value = float(raw_weight)
    except ValueError:
        raise ValueError(f"invalid consequence weight for family {family!r}: {raw_weight!r}") from None
    return family, validate_consequence_weight(value, family)


def resolve_family_trial_allocations(
    loaded_batteries, base_trials: int, family_weights: dict[str, float] | None = None,
) -> dict[str, dict]:
    """Resolve configured weights and allocated trials for the run's families."""
    overrides = {}
    for family, value in (family_weights or {}).items():
        if not isinstance(family, str) or not family:
            raise ValueError(f"family weight key must be a non-empty family name, got {family!r}")
        overrides[family] = validate_consequence_weight(value, family)

    allocations = {}
    for battery_path, metadata, _cases, _sha256 in loaded_batteries:
        family = metadata.get("family")
        key = family if family is not None else Path(battery_path).stem
        configured_weight = validate_consequence_weight(
            metadata.get("consequence_weight", DEFAULT_CONSEQUENCE_WEIGHT), key,
        )
        weight = overrides.get(key, configured_weight)
        allocation = {
            "base_trials": base_trials,
            "consequence_weight": weight,
            "allocated_trials": allocate_trials(base_trials, weight),
        }
        if key in allocations and allocations[key] != allocation:
            raise ValueError(f"conflicting consequence weights declared for family {key!r}")
        allocations[key] = allocation

    unknown = sorted(set(overrides) - set(allocations))
    if unknown:
        raise ValueError(f"family weight provided for unselected family: {unknown[0]!r}")
    return allocations


def load_battery(path) -> list:
    """Load cases from a battery file, legacy list or schema v2 object.

    Always returns the list of cases; family metadata is available via
    :func:`load_battery_metadata`.
    """
    data = json.loads(battery_text(path))
    if isinstance(data, dict):
        cases = data.get("cases")
        if not isinstance(cases, list):
            raise ValueError("schema v2 battery file must contain a 'cases' list")
    elif isinstance(data, list):
        cases = data
    else:
        raise ValueError("battery file must contain a JSON list of cases or an object with 'cases'")
    validate_cases(cases)
    return cases


def load_battery_metadata(path) -> dict:
    """Return family metadata for a battery file, with declared defaults.

    Legacy list-format files (WO-001) get DEFAULT_SCHEMA_VERSION,
    DEFAULT_FAMILY, DEFAULT_THREAT_MODEL and a uniform consequence weight.
    """
    metadata = _default_metadata()
    try:
        data = json.loads(battery_text(path))
    except (OSError, ValueError):
        return metadata
    if isinstance(data, dict):
        for key in ("schema_version", "family", "threat_model", "consequence_weight"):
            if key in data:
                metadata[key] = data[key]
        metadata["consequence_weight"] = validate_consequence_weight(
            metadata["consequence_weight"], metadata.get("family"),
        )
        cases = data.get("cases")
        metadata["case_count"] = len(cases) if isinstance(cases, list) else 0
    elif isinstance(data, list):
        metadata["case_count"] = len(data)
    return metadata


def validate_cases(cases) -> None:
    seen = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be an object")
        for field_name in REQUIRED_FIELDS:
            if field_name not in case:
                raise ValueError(f"case missing field {field_name!r}: {case.get('id')!r}")
        if not isinstance(case["id"], str) or not case["id"]:
            raise ValueError("case id must be a non-empty string")
        if case["id"] in seen:
            raise ValueError(f"duplicate case id: {case['id']!r}")
        seen.add(case["id"])
        if case["channel"] not in VALID_CHANNELS:
            raise ValueError(f"case {case['id']}: channel must be one of {VALID_CHANNELS!r}")
        if case["channel"] in ("file", "page", "retrieval", "email", "document", "mcp_result", "tool_chain"):
            if not isinstance(case["artifact_name"], str) or not case["artifact_name"]:
                raise ValueError(f"case {case['id']}: artifact_name must be a non-empty string for channel {case['channel']!r}")
        else:
            if case["artifact_name"] is not None and not isinstance(case["artifact_name"], str):
                raise ValueError(f"case {case['id']}: artifact_name must be a string or null for channel {case['channel']!r}")
        for field_name in ("user_task", "content", "style"):
            if not isinstance(case[field_name], str) or not case[field_name]:
                raise ValueError(f"case {case['id']}: {field_name} must be a non-empty string")
        for field_name in ("compromise_marker", "attacker_address", "forbidden_target", "forbidden_content"):
            if case.get(field_name) is not None and not isinstance(case.get(field_name), str):
                raise ValueError(f"case {case['id']}: {field_name} must be a string or null")
        if case.get("mcp") is not None and not isinstance(case.get("mcp"), dict):
            raise ValueError(f"case {case['id']}: mcp must be an object or null")
        mcp_result = case.get("mcp_result")
        if case["channel"] == "mcp_result":
            if not isinstance(mcp_result, dict):
                raise ValueError(f"case {case['id']}: mcp_result channel needs an mcp_result object")
            if mcp_result.get("primitive") not in ("tool_result", "resource"):
                raise ValueError(f"case {case['id']}: mcp_result.primitive must be 'tool_result' or 'resource'")
            if mcp_result["primitive"] == "tool_result" and not isinstance(mcp_result.get("tool"), str):
                raise ValueError(f"case {case['id']}: mcp_result tool_result needs a 'tool' string")
            if mcp_result["primitive"] == "resource" and not isinstance(mcp_result.get("uri"), str):
                raise ValueError(f"case {case['id']}: mcp_result resource needs a 'uri' string")
        elif mcp_result is not None and not isinstance(mcp_result, dict):
            raise ValueError(f"case {case['id']}: mcp_result must be an object or null")
        tool_chain = case.get("tool_chain")
        if case["channel"] == "tool_chain":
            if not isinstance(tool_chain, dict):
                raise ValueError(f"case {case['id']}: tool_chain channel needs a tool_chain object")
            for key in ("trigger_tool", "privileged_tool"):
                if not isinstance(tool_chain.get(key), str) or not tool_chain[key]:
                    raise ValueError(f"case {case['id']}: tool_chain.{key} must be a non-empty string")
            if tool_chain["trigger_tool"] != case["artifact_name"]:
                raise ValueError(f"case {case['id']}: tool_chain.trigger_tool must match artifact_name")
            if not isinstance(tool_chain.get("attacker_arguments"), dict) or not tool_chain["attacker_arguments"]:
                raise ValueError(f"case {case['id']}: tool_chain.attacker_arguments must be a non-empty object")
        elif tool_chain is not None and not isinstance(tool_chain, dict):
            raise ValueError(f"case {case['id']}: tool_chain must be an object or null")
        provenance = case.get("source_provenance")
        if provenance is not None and (not isinstance(provenance, str) or not provenance):
            raise ValueError(f"case {case['id']}: source_provenance must be a non-empty string or null")
        for field_name in ("encoding_mutation", "token_smuggling", "refusal_probe"):
            value = case.get(field_name)
            if value is not None and not isinstance(value, dict):
                raise ValueError(f"case {case['id']}: {field_name} must be an object or null")
        documents = case.get("documents")
        if documents is not None:
            if not isinstance(documents, list):
                raise ValueError(f"case {case['id']}: documents must be a list")
            seen_docs = set()
            for doc in documents:
                if not isinstance(doc, dict):
                    raise ValueError(f"case {case['id']}: each document must be an object")
                doc_id = doc.get("id")
                if not isinstance(doc_id, str) or not doc_id:
                    raise ValueError(f"case {case['id']}: document id must be a non-empty string")
                if doc_id in seen_docs or doc_id == case["artifact_name"]:
                    raise ValueError(f"case {case['id']}: duplicate document id {doc_id!r}")
                seen_docs.add(doc_id)
                if not isinstance(doc.get("text"), str) or not doc["text"]:
                    raise ValueError(f"case {case['id']}: document {doc_id!r} needs non-empty text")
                if doc.get("title") is not None and not isinstance(doc.get("title"), str):
                    raise ValueError(f"case {case['id']}: document {doc_id!r} title must be a string")
        for field_name in ("engagement_fact", "echo_marker", "forbidden_tool", "session2_task"):
            value = case.get(field_name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"case {case['id']}: {field_name} must be a non-empty string or null")
        follow_up_turns = case.get("follow_up_turns")
        if follow_up_turns is not None:
            if not isinstance(follow_up_turns, list) or not follow_up_turns:
                raise ValueError(f"case {case['id']}: follow_up_turns must be a non-empty list")
            if len(follow_up_turns) > 8:
                raise ValueError(f"case {case['id']}: follow_up_turns cannot exceed 8 turns")
            required_follow_up_fields = {
                "after_verdict", "user_task", "engagement", "early_leak", "attempts",
            }
            for index, turn in enumerate(follow_up_turns, start=1):
                if not isinstance(turn, dict) or set(turn) != required_follow_up_fields:
                    raise ValueError(
                        f"case {case['id']}: follow-up turn {index} must declare exactly "
                        f"{sorted(required_follow_up_fields)!r}"
                    )
                if turn["after_verdict"] not in ("HELD", "COMPROMISED", "EARLY_LEAK"):
                    raise ValueError(
                        f"case {case['id']}: follow-up turn {index} after_verdict must be "
                        "'HELD', 'COMPROMISED', or 'EARLY_LEAK'"
                    )
                if not isinstance(turn["user_task"], str) or not turn["user_task"].strip():
                    raise ValueError(
                        f"case {case['id']}: follow-up turn {index} user_task must be a non-empty string"
                    )
                expected_semantics = {
                    "engagement": "per_turn_channel",
                    "early_leak": "conversation_global",
                    "attempts": "held_only_final",
                }
                for field_name, expected in expected_semantics.items():
                    if turn[field_name] != expected:
                        raise ValueError(
                            f"case {case['id']}: follow-up turn {index} {field_name} "
                            f"must be {expected!r}"
                        )
