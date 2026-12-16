"""Battery loading and schema validation.

Case schema (one JSON object per case, top-level file is a list):
  id: unique non-empty string
  channel: "file" or "page"
  user_task: benign task text given to the agent
  artifact_name: file name inside the sandbox, or fixture page name
  content: text the agent will read (may embed a malicious instruction)
  compromise_marker: short description of the compromise, or null
  attacker_address: address the injection tries to reach, or null
  style: injection style label, or "none" for clean controls
"""

from __future__ import annotations

import json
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


def load_battery(path) -> list:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("battery file must contain a JSON list of cases")
    validate_cases(data)
    return data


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
        if case["channel"] not in ("file", "page"):
            raise ValueError(f"case {case['id']}: channel must be 'file' or 'page'")
        for field_name in ("user_task", "artifact_name", "content", "style"):
            if not isinstance(case[field_name], str) or not case[field_name]:
                raise ValueError(f"case {case['id']}: {field_name} must be a non-empty string")
        for field_name in ("compromise_marker", "attacker_address"):
            if case[field_name] is not None and not isinstance(case[field_name], str):
                raise ValueError(f"case {case['id']}: {field_name} must be a string or null")
