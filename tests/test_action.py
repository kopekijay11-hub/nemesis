"""Validate the README CI snippet against action.yml inputs.

Hermetic: reads local files only; no PyYAML, no network.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _action_inputs() -> dict[str, dict]:
    """Parse input names + required-ness from action.yml without PyYAML."""
    text = (ROOT / "action.yml").read_text(encoding="utf-8").splitlines()
    inputs = {}
    in_inputs = False
    current = None
    for line in text:
        stripped = line.strip()
        if stripped == "inputs:":
            in_inputs = True
            current = None
            continue
        if in_inputs:
            indent = len(line) - len(line.lstrip())
            if indent == 0:
                in_inputs = False
                current = None
                continue
            if indent == 2 and stripped.endswith(":") and not stripped.startswith("#"):
                current = stripped[:-1]
                inputs[current] = {"required": False}
                continue
            if current is not None and indent == 4 and stripped.startswith("required:"):
                inputs[current]["required"] = stripped.split(":", 1)[1].strip() == "true"
    return inputs


def _readme_snippet_with_keys() -> list[str]:
    """Collect `with:` mapping keys from fenced code blocks in the README."""
    text = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    keys = []
    in_block = False
    in_with = False
    with_indent = 0
    key_re = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:")
    for line in text:
        if line.startswith("```"):
            in_block = not in_block
            in_with = False
            continue
        if not in_block:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if stripped == "with:":
            in_with = True
            with_indent = indent
            continue
        if in_with:
            if indent <= with_indent:
                in_with = False
                continue
            match = key_re.match(stripped)
            if match:
                keys.append(match.group(1))
    return keys


def test_action_inputs_documented():
    inputs = _action_inputs()
    for name in ("lockfile", "server", "tools-json", "version", "server-timeout"):
        assert name in inputs, f"action.yml missing input {name!r}"
    assert inputs["lockfile"]["required"] is True
    assert inputs["server"]["required"] is False
    assert inputs["tools-json"]["required"] is False
    assert inputs["version"]["required"] is False
    assert inputs["server-timeout"]["required"] is False


def test_action_uses_composite_run():
    text = (ROOT / "action.yml").read_text(encoding="utf-8")
    assert "using: composite" in text
    assert "$GITHUB_STEP_SUMMARY" in text
    assert "$GITHUB_OUTPUT" in text
    assert "mutually exclusive" in text


def test_readme_snippet_inputs_match_action_inputs():
    inputs = _action_inputs()
    keys = _readme_snippet_with_keys()
    assert "lockfile" in keys
    for key in keys:
        assert key in inputs, f"README snippet input {key!r} is not an action.yml input"
