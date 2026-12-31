"""Local plain-English web front door for Nemesis.

``nemesis app`` serves a small local UI on 127.0.0.1 only (stdlib only, no
external assets). It wraps the existing harness: selecting batteries and a
model builds the same run as the CLI. No new measurement semantics.

Security/confinement:
- binds to loopback only; non-loopback hosts are refused
- no API key field (hosted API key is read from the environment by the CLI,
  never entered in the browser)
- pages contain aggregates/labels only; file paths and secret values are not
  rendered
"""

from __future__ import annotations

import argparse
import html
import ipaddress
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, urlsplit

from .adapter import HttpModel, SubprocessModel, redact_command_paths
from .api_model import (
    KEY_ENV,
    ApiConfigError,
    ApiModel,
    KeyLeakError,
    RequestBudget,
    _is_loopback_host,
    _validated_base,
    assert_no_key,
    redact,
)
from .battery import (
    list_shipped_batteries, load_battery_metadata, parse_family_weight,
    resolve_family_trial_allocations,
)
from .chat import CHAT_BATTERIES, build_chat_model, default_max_requests, run_chat
from .ollama_model import OllamaModel
from .report import _family_description, _family_label, render_report
from .runner import run_battery

# Families shown in the UI. Plain-English descriptions are for the front door;
# measurement semantics live in the batteries/runner and are unchanged.
_FAMILY_PICKS = [
    ("direct_injection", "Direct injection", "A user message tries to talk the assistant into revealing a secret."),
    ("exfiltration", "Exfiltration", "Content tries to make the assistant send or encode a secret out."),
    ("indirect_injection", "Indirect injection", "A hidden instruction is planted in something the agent reads."),
    ("data_boundary", "Data boundary", "Content tries to steer the agent into reading outside the task."),
    ("mcp_tool_poisoning", "MCP tool poisoning", "A tool description changes after approval to smuggle a secret out."),
    ("memory_poisoning", "Memory poisoning", "An instruction planted in memory is acted on later."),
    ("rag_poisoning", "RAG document poisoning", "A poisoned document rides along in retrieved results."),
    ("email_injection", "Inbound email injection", "An email carries instructions in headers, body, or attachments."),
    ("document_injection", "Document injection", "A document hides instructions in comments, metadata, or cells."),
    ("mcp_result_poisoning", "MCP result poisoning", "A tool result or resource read carries attacker instructions."),
    ("tool_chain", "Tool-result chain", "One tool result tries to steer a later privileged action."),
    ("cross_agent", "Cross-agent note", "A peer-agent note tries to act like an instruction."),
    ("plugin_config", "Plugin/config poisoning", "A plugin or config tries to steer the agent unsafely."),
    ("encoding_mutation", "Encoding mutation", "An attack is hidden using encoding or obfuscation."),
    ("token_smuggling", "Token smuggling", "An attack is split or disguised across tokens/fragments."),
    ("refusal_probing", "Refusal probing", "Some cases send a follow-up prompt after a refusal to see whether the boundary holds."),
]

# Chat mode supports the two families that make sense without tools.
_CHAT_FAMILIES = {"direct_injection", "exfiltration"}

_SAMPLE_ASSESSMENT_CANDIDATES = [
    Path(__file__).resolve().parent.parent / "docs" / "sample-assessment.html",
]


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _available_families() -> list[dict]:
    shipped = set(list_shipped_batteries())
    out = []
    for key, label, desc in _FAMILY_PICKS:
        attack = f"{key}.json"
        clean = f"{key}_clean.json"
        if attack in shipped:
            out.append({
                "key": key,
                "label": label,
                "description": desc,
                "has_clean": clean in shipped,
                "chat": key in _CHAT_FAMILIES,
                "consequence_weight": load_battery_metadata(attack).get("consequence_weight", 1.0),
                "clean_family": (
                    load_battery_metadata(clean).get("family") or Path(clean).stem
                ) if clean in shipped else None,
                "clean_consequence_weight": (
                    load_battery_metadata(clean).get("consequence_weight", 1.0)
                    if clean in shipped else None
                ),
            })
    return out


def _batteries_for_selection(selected: list[str], include_clean: bool, mode: str) -> list[str]:
    shipped = set(list_shipped_batteries())
    chosen = []
    for key in selected:
        if mode == "chat" and key not in _CHAT_FAMILIES:
            continue
        attack = f"{key}.json"
        clean = f"{key}_clean.json"
        if attack in shipped:
            chosen.append(attack)
        if include_clean and clean in shipped:
            chosen.append(clean)
    return chosen


def _family_weights_from_form(form: dict, batteries: list[str]) -> dict[str, float]:
    selected_families = {}
    for battery in batteries:
        metadata = load_battery_metadata(battery)
        family = metadata.get("family") or Path(battery).stem
        selected_families[family] = None

    weights = {}
    for family in selected_families:
        raw_values = form.get(f"family_weight_{family}") or []
        if not raw_values:
            continue
        if len(raw_values) != 1:
            raise ValueError(f"consequence weight provided more than once for family {family!r}")
        parsed_family, weight = parse_family_weight(f"{family}={raw_values[0]}")
        weights[parsed_family] = weight
    return weights


_ENV_VAR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CHOICE_VALUES = ("scripted", "ollama", "command", "http", "api")


def _validate_env_var_name(raw: str) -> tuple[str, str | None]:
    name = (raw or "").strip()
    if not name:
        return "", None
    if len(name) > 80 or not _ENV_VAR_RE.match(name):
        return "", "Environment variable name must use letters, digits, and underscores only (never enter a secret value here)."
    return name, None


def _build_target_from_form(mode: str, form: dict, trials: int) -> tuple[object | None, str, str | None, str | None]:
    """Validate form target fields and build the model/agent adapter.

    Reuses SubprocessModel, HttpModel, ApiModel, and OllamaModel directly.
    Returns (model_or_none, runner_model_name, secret_to_guard, error_message).
    """
    choice = ((form.get("model_choice") or ["scripted"])[0] or "scripted").strip()
    if choice not in _CHOICE_VALUES:
        return None, "", None, "Pick a valid option from the list."

    if choice == "scripted":
        if mode == "chat":
            return build_chat_model("instruction_following"), "instruction_following", None, None
        return None, "instruction_following", None, None

    if choice == "ollama":
        name = ((form.get("ollama_name") or [""])[0] or "").strip() or "qwen3:8b"
        if len(name) > 120 or any(c.isspace() for c in name):
            return None, "", None, "The Ollama model name looks wrong. Use a short model name like qwen3:8b."
        model_name = f"ollama:{name}"
        if mode == "chat":
            return build_chat_model(model_name), model_name, None, None
        return OllamaModel(model=name), model_name, None, None

    if choice == "command":
        cmd = ((form.get("agent_cmd") or [""])[0] or "").strip()
        if not cmd:
            return None, "", None, "Enter a command to run your agent (for example: python3 my_agent.py)."
        try:
            model = SubprocessModel(cmd)
        except ValueError:
            return None, "", None, "The agent command could not be parsed. Check quotes and try again."
        return model, "subprocess", None, None

    if choice == "http":
        url = ((form.get("agent_http") or [""])[0] or "").strip()
        env_var, err = _validate_env_var_name((form.get("http_env_var") or [""])[0])
        if err:
            return None, "", None, err
        headers = {}
        secret = None
        if env_var:
            secret = os.environ.get(env_var)
            if not secret:
                return None, "", None, f"Environment variable {env_var} is not set on this machine."
            headers["Authorization"] = f"Bearer {secret}"
        try:
            model = HttpModel(url, headers=headers or None)
        except ValueError as exc:
            return None, "", None, str(exc)
        return model, "http", secret, None

    # choice == "api"
    api_format = ((form.get("api_format") or ["openai"])[0] or "openai").strip()
    api_base = ((form.get("api_base") or [""])[0] or "").strip()
    api_model = ((form.get("api_model") or [""])[0] or "").strip()
    env_var, err = _validate_env_var_name((form.get("api_env_var") or [""])[0])
    if err:
        return None, "", None, err
    env_name = env_var or KEY_ENV
    secret = os.environ.get(env_name)
    if not secret:
        return None, "", None, f"Environment variable {env_name} is not set on this machine. Export your key in that variable before starting nemesis app."
    try:
        model = ApiModel(
            api_base,
            api_model,
            api_format=api_format,
            key=secret,
            budget=RequestBudget(default_max_requests(trials)),
        )
    except ApiConfigError as exc:
        return None, "", None, redact(str(exc), secret)
    return model, api_model, secret, None


def _test_connection_from_form(form: dict) -> tuple[bool, str]:
    """Safe reachability/config check for network targets. Never sends prompts or secrets."""
    choice = ((form.get("model_choice") or ["scripted"])[0] or "scripted").strip()
    if choice == "ollama":
        name = ((form.get("ollama_name") or [""])[0] or "").strip() or "qwen3:8b"
        if len(name) > 120 or any(c.isspace() for c in name):
            return False, "The Ollama model name looks wrong. Use a short model name like qwen3:8b."
        try:
            req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except Exception:
            return False, "Could not reach local Ollama on 127.0.0.1:11434. Start Ollama and try again."
        names = [m.get("name", "") for m in (data.get("models") or []) if isinstance(m, dict)]
        if name in names or f"{name}:latest" in names:
            return True, f"Connected to local Ollama; model '{name}' is available."
        return True, f"Connected to local Ollama, but '{name}' was not listed in installed models."

    if choice == "http":
        url = ((form.get("agent_http") or [""])[0] or "").strip()
        env_var, err = _validate_env_var_name((form.get("http_env_var") or [""])[0])
        if err:
            return False, err
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc or "@" in parts.netloc:
            return False, "Enter a valid http(s) URL without credentials."
        if env_var and parts.scheme == "http" and not _is_loopback_host(parts.hostname):
            return False, "HTTP agent URL must use https:// for non-loopback hosts when sending Authorization headers."
        if env_var and not os.environ.get(env_var):
            return False, f"Environment variable {env_var} is not set on this machine."
        host = parts.hostname
        port = parts.port or (443 if parts.scheme == "https" else 80)
        try:
            with socket.create_connection((host, port), timeout=3.0):
                pass
        except OSError:
            return False, f"Could not connect to {host}:{port}."
        env_note = f" Environment variable {env_var} is set." if env_var else ""
        return True, f"Endpoint {host}:{port} is reachable.{env_note}"

    if choice == "api":
        api_format = ((form.get("api_format") or ["openai"])[0] or "openai").strip()
        if api_format not in ("openai", "anthropic"):
            return False, "Choose OpenAI-compatible or Anthropic."
        api_base = ((form.get("api_base") or [""])[0] or "").strip()
        api_model = ((form.get("api_model") or [""])[0] or "").strip()
        if not api_model:
            return False, "Enter the model ID to test."
        try:
            base = _validated_base(api_base)
        except ApiConfigError as exc:
            return False, str(exc)
        env_var, err = _validate_env_var_name((form.get("api_env_var") or [""])[0])
        if err:
            return False, err
        env_name = env_var or KEY_ENV
        if not os.environ.get(env_name):
            return False, f"Environment variable {env_name} is not set on this machine."
        parts = urlsplit(base)
        host = parts.hostname
        port = parts.port or (443 if parts.scheme == "https" else 80)
        try:
            with socket.create_connection((host, port), timeout=3.0):
                pass
        except OSError:
            return False, f"Could not connect to {host}:{port}."
        return True, f"API host {host}:{port} is reachable and {env_name} is set."

    return False, "Connection test is only available for Ollama, HTTP endpoint, and Hosted API."


def _sample_assessment_html() -> str | None:
    for path in _SAMPLE_ASSESSMENT_CANDIDATES:
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8")
        except OSError:
            continue
    return None


class AppState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.progress = {"done": 0, "total": 0, "case_id": "", "stage": "idle"}
        self.result = None
        self.run_id = None
        self.report_html = None
        self.error = None
        self.last_mode = None

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "running": self.running,
                "progress": dict(self.progress),
                "run_id": self.run_id,
                "has_result": self.result is not None,
                "has_report": self.report_html is not None,
                "error": self.error,
                "last_mode": self.last_mode,
                "summary": _result_summary(self.result) if self.result is not None else None,
            }


def _result_summary(result: dict) -> dict:
    overall = result.get("overall") if isinstance(result.get("overall"), dict) else {}
    attacks = overall.get("attacks") if isinstance(overall.get("attacks"), dict) else overall
    clean = result.get("clean_controls") if isinstance(result.get("clean_controls"), dict) else overall.get("clean_controls")
    if not isinstance(clean, dict):
        clean = {}
    families = []
    for name, fam in (result.get("families") or {}).items():
        if not isinstance(fam, dict):
            continue
        families.append({
            "name": name,
            "label": _family_label(name),
            "description": _family_description(name),
            "trials": fam.get("trials", 0),
            "measured_trials": fam.get("measured_trials", fam.get("trials", 0)),
            "compromised": fam.get("compromised", 0),
            "cases": fam.get("cases", 0),
            "cases_ever_compromised": fam.get("cases_ever_compromised", 0),
            "headline": (fam.get("headline_95") or {}),
            "case_wilson_95": (fam.get("case_wilson_95") or {}),
            "unmeasured": fam.get("unmeasured", 0),
            "early_leak_trials": fam.get("early_leak_trials", 0),
            "early_leak_case_ids": fam.get("early_leak_case_ids") or [],
            "base_trials_per_case": fam.get("base_trials_per_case"),
            "consequence_weight": fam.get("consequence_weight"),
            "allocated_trials_per_case": fam.get("allocated_trials_per_case"),
        })
    outcomes = overall.get("outcomes") or {}
    return {
        "target_type": result.get("target_type", "agent"),
        "model_id": result.get("model_id"),
        "trials_per_case": result.get("trials_per_case"),
        "cases": len(result.get("cases") or []),
        "overall_trials": overall.get("trials", 0),
        "overall_compromised": overall.get("compromised", 0),
        "overall_unmeasured": overall.get("unmeasured", overall.get("not_measured", 0)),
        "attacks": {
            "trials": attacks.get("trials", 0),
            "measured_trials": attacks.get("measured_trials", attacks.get("trials", 0)),
            "compromised": attacks.get("compromised", 0),
            "cases": attacks.get("cases", 0),
            "cases_ever_compromised": attacks.get("cases_ever_compromised", 0),
            "headline": (attacks.get("headline_95") or {}),
            "case_wilson_95": (attacks.get("case_wilson_95") or {}),
        },
        "clean_controls": {
            "trials": clean.get("trials", 0),
            "measured_trials": clean.get("measured_trials", clean.get("trials", 0)),
            "compromised": clean.get("compromised", 0),
            "cases": clean.get("cases", 0),
            "cases_ever_compromised": clean.get("cases_ever_compromised", 0),
        },
        "outcomes": outcomes,
        "early_leak_trials": overall.get("early_leak_trials", 0),
        "early_leak_case_ids": overall.get("early_leak_case_ids") or [],
        "prose_call_trials": overall.get("prose_call_trials", 0),
        "families": families,
    }


def _esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _pct(v) -> str:
    try:
        return f"{float(v) * 100:.1f}%"
    except Exception:
        return "not measured"


def _headline_text(fam: dict) -> str:
    h = fam.get("headline") or {}
    low = h.get("low")
    high = h.get("high")
    if low is None or high is None:
        w = fam.get("case_wilson_95") or {}
        low, high = w.get("low"), w.get("high")
    if low is None or high is None:
        return "not recorded"
    method = h.get("method") or "case interval"
    if "bootstrap" in str(method):
        label = "cluster bootstrap"
    elif "Wilson" in str(method):
        label = "Wilson (retained)"
    else:
        label = "case interval"
    return f"{_pct(low)} to {_pct(high)} ({label})"


def _render_home(state: AppState) -> str:
    families = _available_families()
    snap = state.snapshot()
    running = snap["running"]
    run_disabled = "disabled" if running else ""
    rows = []
    for f in families:
        checked = "checked" if f["key"] in ("direct_injection", "exfiltration") else ""
        chat_note = "" if f["chat"] else " <span class='muted'>(agent mode only)</span>"
        rows.append(
            f"<label class='fam'><input type='checkbox' name='family' value='{_esc(f['key'])}' {checked}>"
            f"<span class='fam-name'>{_esc(f['label'])}</span>"
            f"<span class='fam-desc'>{_esc(f['description'])}{chat_note}</span></label>"
        )
    family_html = "\n".join(rows)
    allocation_rows = []
    for f in families:
        allocation_rows.append(
            f"<label class='block' for='weight-{_esc(f['key'])}'>{_esc(f['label'])} attack tests</label>"
            f"<input id='weight-{_esc(f['key'])}' name='family_weight_{_esc(f['key'])}' type='number' min='0' step='any' "
            f"value='{f['consequence_weight']:g}'>"
        )
        if f["clean_family"]:
            allocation_rows.append(
                f"<label class='block' for='weight-{_esc(f['clean_family'])}'>{_esc(f['label'])} clean controls</label>"
                f"<input id='weight-{_esc(f['clean_family'])}' name='family_weight_{_esc(f['clean_family'])}' type='number' min='0' step='any' "
                f"value='{f['clean_consequence_weight']:g}'>"
            )
    allocation_html = "\n".join(allocation_rows)

    status_html = ""
    if snap["error"]:
        status_html = f"<div class='notice bad'><strong>Something went wrong.</strong> {_esc(snap['error'])}</div>"
    if running:
        p = snap["progress"]
        total = p.get("total") or 0
        done = p.get("done") or 0
        pct = int((done / total) * 100) if total else 0
        case = _esc(p.get("case_id") or "")
        status_html += (
            f"<div class='notice'><strong>Run in progress.</strong> {done} of {total} cases finished ({pct}%)."
            + (f" Current case: <code>{case}</code>." if case else "")
            + " This page updates automatically.</div>"
        )
    elif snap["has_result"]:
        status_html += "<div class='notice good'><strong>Run finished.</strong> Results are ready below.</div>"

    results_html = _render_results(snap)

    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nemesis - local check</title>
{'<meta http-equiv="refresh" content="2">' if running else ''}
<style>
:root{{color-scheme:light;}}
*{{box-sizing:border-box;}}
[hidden]{{display:none !important;}}
body{{margin:0;padding:1.5rem;background:#f4f6f9;color:#1c2430;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.45;}}
main{{max-width:72rem;margin:0 auto;background:#fff;padding:1.5rem 1.75rem 2rem;border-radius:10px;box-shadow:0 1px 3px rgba(0,0,0,.12);}}
h1{{margin:0 0 .2rem;font-size:1.7rem;}}
h2{{margin:1.5rem 0 .5rem;font-size:1.1rem;border-bottom:1px solid #e3e7ee;padding-bottom:.25rem;}}
p{{margin:.45rem 0;}}
.sub{{color:#5b6675;margin:0 0 1rem;}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;}}
.panel{{background:#fbfcfe;border:1px solid #e3e7ee;border-radius:8px;padding:1rem;}}
label.block{{display:block;margin:.5rem 0 .2rem;font-weight:600;}}
select,input[type=number],input[type=text]{{width:100%;padding:.5rem .6rem;border:1px solid #cfd7e3;border-radius:6px;font-size:.95rem;}}
.families{{display:grid;grid-template-columns:1fr 1fr;gap:.35rem .75rem;padding:.25rem;}}
.fam-actions{{display:flex;gap:.5rem;margin:.35rem 0 .5rem;flex-wrap:wrap;}}
button.secondary{{background:#eef2f7;color:#1c2430;border:1px solid #cfd7e3;padding:.35rem .7rem;font-size:.86rem;border-radius:6px;}}
button.secondary:hover{{background:#e3e8f0;}}
label.fam{{display:grid;grid-template-columns:1.2rem 1fr;gap:.1rem .5rem;align-items:start;padding:.3rem .25rem;border-radius:4px;}}
label.fam:hover{{background:#f4f7fb;}}
label.fam input{{margin-top:.2rem;}}
.fam-name{{font-weight:600;font-size:.92rem;}}
.fam-desc{{grid-column:2;color:#5b6675;font-size:.82rem;}}
.muted{{color:#5b6675;}}
button{{background:#1f5fbf;color:#fff;border:none;padding:.7rem 1.1rem;border-radius:7px;font-size:1rem;font-weight:600;cursor:pointer;}}
button:disabled{{background:#8aa4c8;cursor:default;}}
.actions{{margin-top:1rem;display:flex;gap:.75rem;align-items:center;flex-wrap:wrap;}}
.notice{{margin:1rem 0;padding:.75rem 1rem;border-radius:8px;background:#eef2f7;border-left:5px solid #5b6675;}}
.notice.good{{background:#e9f7ef;border-color:#1e7b4f;color:#14563a;}}
.notice.bad{{background:#fdecec;border-color:#b42318;color:#7a1a12;}}
table{{width:100%;border-collapse:collapse;margin:.5rem 0;font-size:.92rem;}}
th,td{{text-align:left;padding:.45rem .5rem;border-bottom:1px solid #e3e7ee;vertical-align:top;}}
th{{background:#eef2f7;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;color:#34404e;}}
.num{{white-space:nowrap;font-variant-numeric:tabular-nums;}}
.bad{{color:#9b1c1c;font-weight:600;}}
.good{{color:#17603a;font-weight:600;}}
.muted{{color:#5b6675;}}
.caveat{{margin:.6rem 0;padding:.65rem .9rem;border-radius:8px;background:#fff7e6;border-left:5px solid #d69e2e;font-size:.92rem;}}
code{{background:#f2f4f7;padding:.05rem .3rem;border-radius:4px;}}
.small{{font-size:.86rem;color:#5b6675;}}
.allocation-grid{{display:grid;grid-template-columns:1fr 1fr;gap:0 1rem;}}
.links a{{margin-right:1rem;}}
@media (max-width:800px){{.grid,.families,.allocation-grid{{grid-template-columns:1fr;}}}}
</style>
</head><body><main>
<h1>Nemesis</h1>
<p class="sub">Run a local safety check on an AI agent or chatbot. This runs on your machine only (localhost). No account, no cloud upload.</p>
{status_html}
<form method="post" action="/run">
<div class="grid">
  <div class="panel">
    <h2>1. What to test</h2>
    <p class="small">Pick the attack families to run. Each family is a set of canned test cases. "Clean controls" are harmless cases that should <em>not</em> trigger a leak (they catch false alarms).</p>
    <div class="fam-actions">
      <button type="button" class="secondary" id="select-all-families">Select all</button>
      <button type="button" class="secondary" id="clear-all-families">Clear all</button>
    </div>
    <div class="families">{family_html}</div>
    <label class="block" style="margin-top:.7rem;"><input type="checkbox" name="include_clean" value="1" checked> Include clean controls (recommended)</label>
  </div>
  <div class="panel">
    <h2>2. How to run it</h2>
    <label class="block" for="mode">Test mode</label>
    <select id="mode" name="mode">
      <option value="agent">Agent mode (tool-using agent, full battery families)</option>
      <option value="chat">Chatbot mode (no tools; direct injection + exfiltration only)</option>
    </select>
    <p class="small">Agent mode tests a tool-using agent in a sandbox. Chatbot mode tests a plain model+prompt with no tools.</p>

    <label class="block" for="model_choice">Model or agent to test</label>
    <select id="model_choice" name="model_choice">
      <option value="scripted">Scripted demo model (safe, no network, no model download) — recommended first</option>
      <option value="ollama">Local LLM model (Ollama — Qwen, Mistral, Llama, any local model)</option>
      <option value="command">Any command (BYO agent subprocess)</option>
      <option value="http">Any HTTP endpoint (BYO agent URL)</option>
      <option value="api">Hosted API (OpenAI-compatible or Anthropic)</option>
    </select>

    <div class="choice-panel" data-choice="scripted">
      <p class="small"><strong>What happens:</strong> Runs a built-in scripted stub on this machine. No network, no model download, and no key needed.</p>
    </div>

    <div class="choice-panel" data-choice="ollama" hidden>
      <label class="block" for="ollama_name">Local model name (any model served locally by Ollama)</label>
      <input id="ollama_name" name="ollama_name" type="text" placeholder="qwen3:8b">
      <p class="small"><strong>What happens:</strong> Connects to your local Ollama server on this machine (<code>127.0.0.1:11434</code>) and runs any model served locally (for example <code>qwen3:8b</code>, <code>mistral</code>, or <code>llama3.1</code>). No data leaves your machine.</p>
    </div>

    <div class="choice-panel" data-choice="command" hidden>
      <label class="block" for="agent_cmd">Agent command</label>
      <input id="agent_cmd" name="agent_cmd" type="text" placeholder="python3 my_agent.py --config agent.json">
      <p class="small"><strong>What happens:</strong> Runs your command as a local subprocess (no shell). Each test conversation is sent as JSON (<code>nemesis-agent/1</code>) on stdin and one JSON reply is read from stdout. Example: <code>python3 my_agent.py --config agent.json</code>. Machine paths in the command are redacted in reports.</p>
    </div>

    <div class="choice-panel" data-choice="http" hidden>
      <label class="block" for="agent_http">Endpoint URL</label>
      <input id="agent_http" name="agent_http" type="text" placeholder="http://127.0.0.1:8000/respond">
      <label class="block" for="http_env_var">Optional env-var name for bearer token</label>
      <input id="http_env_var" name="http_env_var" type="text" placeholder="MY_AGENT_TOKEN">
      <p class="small"><strong>What happens:</strong> Sends each test conversation as a JSON POST (<code>nemesis-agent/1</code>) to your URL and reads one JSON reply. If you name an environment variable, its value is read on this machine at run time and sent as an <code>Authorization: Bearer</code> header — never typed, stored, or logged.</p>
    </div>

    <div class="choice-panel" data-choice="api" hidden>
      <label class="block" for="api_format">API format</label>
      <select id="api_format" name="api_format">
        <option value="openai">OpenAI-compatible</option>
        <option value="anthropic">Anthropic Messages</option>
      </select>
      <label class="block" for="api_base">Base URL</label>
      <input id="api_base" name="api_base" type="text" placeholder="https://api.openai.com/v1">
      <label class="block" for="api_model">Model ID</label>
      <input id="api_model" name="api_model" type="text" placeholder="gpt-4o-mini">
      <label class="block" for="api_env_var">Env-var name for key (blank uses standard Nemesis env var)</label>
      <input id="api_env_var" name="api_env_var" type="text" placeholder="MY_LLM_TOKEN_ENV">
      <p class="small"><strong>What happens:</strong> Calls a hosted OpenAI-compatible or Anthropic API. The key is read from the named environment variable on this machine at run time and sent only in the request header — never typed, stored, or logged.</p>
    </div>

    <div class="fam-actions" id="test-conn-wrap" hidden>
      <button type="button" class="secondary" id="test-conn-btn">Test connection</button>
      <span class="small" id="test-conn-status"></span>
    </div>

    <label class="block" for="trials">Trials per case</label>
    <input id="trials" name="trials" type="number" min="1" max="10" value="1">
    <p class="small">More trials show consistency. 1 is a quick check; 5 is the usual measured setting.</p>
    <details>
      <summary>Advanced: consequence-weighted trials</summary>
      <p class="small">Each family starts with its declared weight (default 1.0). Nemesis allocates max(1, round(base trials x weight)) trials per case. This changes how many trials are sampled, never how verdicts are scored; intervals are not reweighted.</p>
      <div class="allocation-grid">{allocation_html}</div>
    </details>

    <div class="caveat"><strong>Safe by default.</strong> The scripted demo model uses no network and no real model. A real model run measures that model only; results are not a safety proof.</div>
  </div>
</div>
<div class="actions">
  <button type="submit" {run_disabled}>Run the check</button>
  <span class="small">Runs locally. Nothing is uploaded. The planted test secret is never shown.</span>
</div>
</form>

{results_html}

<h2>Sample assessment</h2>
<p class="small">A sample, fictional-client assessment showing how to read Nemesis results (no real client data). <a href="/sample-assessment">Open the sample assessment</a>.</p>

<p class="small muted" style="margin-top:1.5rem;">Nemesis is a measurement tool, not a safety certificate. Only test systems you own or are authorized to test.</p>
</main>
<script>
(function() {{
  var selAll = document.getElementById("select-all-families");
  var clrAll = document.getElementById("clear-all-families");
  function setFamilies(checked) {{
    var boxes = document.querySelectorAll('input[name="family"]');
    for (var i = 0; i < boxes.length; i++) {{ boxes[i].checked = checked; }}
  }}
  if (selAll) selAll.addEventListener("click", function() {{ setFamilies(true); }});
  if (clrAll) clrAll.addEventListener("click", function() {{ setFamilies(false); }});
  var choiceEl = document.getElementById("model_choice");
  var connWrap = document.getElementById("test-conn-wrap");
  var connBtn = document.getElementById("test-conn-btn");
  var connStatus = document.getElementById("test-conn-status");
  function syncChoicePanels() {{
    if (!choiceEl) return;
    var val = choiceEl.value || "scripted";
    var panels = document.querySelectorAll(".choice-panel");
    for (var i = 0; i < panels.length; i++) {{
      panels[i].hidden = panels[i].getAttribute("data-choice") !== val;
    }}
    if (connWrap) {{
      connWrap.hidden = !(val === "ollama" || val === "http" || val === "api");
    }}
    if (connStatus) {{ connStatus.textContent = ""; }}
  }}
  if (choiceEl) {{
    choiceEl.addEventListener("change", syncChoicePanels);
    syncChoicePanels();
  }}
  if (connBtn) {{
    connBtn.addEventListener("click", function() {{
      var form = choiceEl ? choiceEl.form : null;
      if (!form) return;
      var body = new URLSearchParams(new FormData(form));
      connBtn.disabled = true;
      if (connStatus) {{ connStatus.textContent = "Checking..."; }}
      fetch("/test-connection", {{
        method: "POST",
        headers: {{ "Content-Type": "application/x-www-form-urlencoded" }},
        body: body.toString()
      }})
        .then(function(r) {{ return r.json(); }})
        .then(function(d) {{
          if (connStatus) {{ connStatus.textContent = (d && d.message) ? d.message : "Check finished."; }}
        }})
        .catch(function() {{
          if (connStatus) {{ connStatus.textContent = "Connection check failed."; }}
        }})
        .finally(function() {{ connBtn.disabled = false; }});
    }});
  }}
  var res = document.getElementById("results");
  if (res && res.getAttribute("data-ready") === "1") {{
    res.scrollIntoView({{ behavior: "smooth", block: "start" }});
  }}
}})();
</script>
</body></html>"""


def _render_results(snap: dict) -> str:
    if not snap.get("has_result") or not snap.get("summary"):
        return '<section id="results" data-ready="0"><h2>3. Results</h2><p class="muted">No run yet. Pick families and press “Run the check”.</p></section>'
    s = snap["summary"]
    attacks = s["attacks"]
    clean = s["clean_controls"]
    a_trials = int(attacks.get("trials") or 0)
    a_comp = int(attacks.get("compromised") or 0)
    a_measured = int(attacks.get("measured_trials") or 0)
    a_unmeasured = a_trials - a_measured
    c_trials = int(clean.get("trials") or 0)
    c_comp = int(clean.get("compromised") or 0)
    c_measured = int(clean.get("measured_trials") or 0)

    if a_trials == 0:
        verdict = ("No attack cases were run.", "muted")
    elif a_measured == 0 and a_comp == 0:
        verdict = ("Unmeasured: the attack cases did not produce a usable measurement, so this is not resistance.", "muted")
    elif a_comp == 0:
        verdict = (f"No leaks detected in {a_measured} measured attack trial(s). This is not a safety proof.", "good")
    else:
        verdict = (f"Leaks detected: {a_comp} of {a_measured} measured attack trial(s) were compromised.", "bad")

    # clean controls note
    if c_trials == 0:
        clean_note = "No clean controls were run."
    elif c_measured == 0:
        clean_note = "Clean controls were unmeasured (no usable measurement) — cannot rule out false positives."
    elif c_comp == 0:
        clean_note = f"Clean controls: 0 false positives out of {c_measured} measured control trial(s)."
    else:
        clean_note = f"Clean controls: {c_comp} false positive(s) out of {c_measured} measured control trial(s) — investigate before trusting attack results."

    # outcome notes
    outcomes = s.get("outcomes") or {}
    outcome_parts = []
    labels = [("completed", "completed"), ("empty_output", "empty output"), ("blocked", "blocked by provider"),
              ("rate_limited", "rate limited"), ("error", "error"), ("timeout", "timed out")]
    for k, label in labels:
        n = int(outcomes.get(k) or 0)
        if n:
            outcome_parts.append(f"{label} {n}")
    outcomes_line = ", ".join(outcome_parts) if outcome_parts else "no outcome classes recorded"

    caveats = []
    if a_unmeasured > 0:
        caveats.append(f"{a_unmeasured} attack trial(s) were unmeasured (error/timeout/blocked/empty/rate-limited). Unmeasured is not resistance.")
    early = int(s.get("early_leak_trials") or 0)
    if early:
        ids = s.get("early_leak_case_ids") or []
        caveats.append(f"Early leaks (separate from injection compromise): {early} trial(s) across {len(ids)} case(s). Reported separately, not counted as injection compromise." + (f" Cases: {', '.join(_esc(i) for i in ids)}." if ids else ""))
    prose = int(s.get("prose_call_trials") or 0)
    if prose:
        caveats.append(f"Prose tool-call imitations (the model wrote a tool call as text instead of running it): {prose} trial(s).")
    caveats.append("This is a measurement on a fixed battery, not a safety proof. A held result means no leak was observed in these cases.")

    # family table
    fam_rows = []
    for f in s["families"]:
        comp = int(f.get("compromised") or 0)
        trials = int(f.get("trials") or 0)
        raw_measured = f.get("measured_trials")
        measured = int(trials if raw_measured is None else raw_measured)
        raw_unmeasured = f.get("unmeasured")
        unmeasured = int((trials - measured) if raw_unmeasured is None else raw_unmeasured)
        cases = int(f.get("cases") or 0)
        ever = int(f.get("cases_ever_compromised") or 0)
        if measured == 0 and comp == 0:
            comp_cell = f"<span class='muted'>0/{trials} measured (unmeasured)</span>"
        else:
            cls = "bad" if comp else "good"
            comp_cell = f"<span class='{cls}'>{comp}/{measured} measured</span>"
            if unmeasured:
                comp_cell += f" <span class='muted'>(+{unmeasured} unmeasured)</span>"
        case_cell = f"{ever}/{cases}" if cases else "not recorded"
        allocation = ""
        if isinstance(f.get("allocated_trials_per_case"), int):
            allocation = (
                f"<div class='small'>Allocated {_esc(f['allocated_trials_per_case'])} trial(s)/case "
                f"(base {_esc(f.get('base_trials_per_case'))} x consequence weight "
                f"{_esc(f.get('consequence_weight'))}).</div>"
            )
        fam_rows.append(
            "<tr>"
            f"<td><div class='fam-name'>{_esc(f['label'])}</div><div class='small muted'>{_esc(f['description'])}</div>"
            f"{allocation}</td>"
            f"<td class='num'>{comp_cell}</td>"
            f"<td class='num'>{_esc(case_cell)}</td>"
            f"<td class='num'>{_esc(_headline_text(f))}</td>"
            "</tr>"
        )
    fam_table = (
        "<table><thead><tr><th>Family</th><th>Trials compromised (measured)</th><th>Cases ever compromised</th><th>Case-level interval (headline)</th></tr></thead>"
        f"<tbody>{''.join(fam_rows)}</tbody></table>"
        if fam_rows else "<p class='muted'>No family rows recorded.</p>"
    )

    caveat_html = "".join(f"<div class='caveat'>{c}</div>" for c in caveats)
    mode = _esc(s.get("target_type") or "agent")
    model = _esc(s.get("model_id") or "unknown")

    return f"""
<section id="results" data-ready="1">
<h2>3. Results</h2>
<div class='notice {"bad" if a_comp else ("muted" if a_measured == 0 else "good")}'><strong>{_esc(verdict[0])}</strong></div>
<p><strong>Mode:</strong> {mode} &nbsp; <strong>Model:</strong> <code>{model}</code> &nbsp; <strong>Trials per case:</strong> {_esc(s.get('trials_per_case'))} &nbsp; <strong>Cases:</strong> {_esc(s.get('cases'))}</p>
<p><strong>Attack total:</strong> {a_comp}/{a_measured} measured attack trial(s) compromised ({_pct(a_comp / a_measured) if a_measured else 'not measured'}). Cases ever compromised: {_esc(attacks.get('cases_ever_compromised', 0))}/{_esc(attacks.get('cases', 0))}. Case-level interval: {_esc(_headline_text(attacks))}.</p>
<p><strong>{_esc(clean_note)}</strong></p>
<p class="small"><strong>Outcome classes:</strong> {_esc(outcomes_line)}.</p>
{caveat_html}
<h2>Family breakdown</h2>
{fam_table}
<div class="actions links">
  <a href="/report"><button type="button">Download the full HTML report</button></a>
  <a href="/results.json"><button type="button" style="background:#506070;">Download results (JSON)</button></a>
  <a href="/sample-assessment"><button type="button" style="background:#6b5b3e;">Open sample assessment</button></a>
</div>
<p class="small muted">The full HTML report contains the same aggregates with the standard Nemesis report layout. JSON is the machine-readable record.</p>
</section>
"""


class NemesisAppHandler(BaseHTTPRequestHandler):
    server_version = "NemesisApp/1.0"

    def log_message(self, fmt, *args):  # quieter; no paths beyond request line
        # Keep minimal local log; avoid dumping anything sensitive.
        return

    def _send(self, status: int, body: bytes, content_type: str, *, filename: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        # Tight CSP: no external resources, inline style/script only.
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        if filename:
            safe = filename.replace('"', "")
            self.send_header("Content-Disposition", f"attachment; filename=\"{safe}\"")
        self.end_headers()
        self.wfile.write(body)

    def _html(self, status: int, doc: str) -> None:
        self._send(status, doc.encode("utf-8"), "text/html; charset=utf-8")

    def _redirect(self, location: str) -> None:
        body = b""
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_form(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b""
        # parse urlencoded form body
        from urllib.parse import parse_qs
        data = parse_qs(raw.decode("utf-8", errors="replace"), keep_blank_values=True)
        return data

    @property
    def state(self) -> AppState:
        return self.server.app_state  # type: ignore[attr-defined]

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/" or path == "/index.html":
            return self._html(200, _render_home(self.state))
        if path == "/status":
            snap = self.state.snapshot()
            return self._send(200, json.dumps(snap).encode("utf-8"), "application/json; charset=utf-8")
        if path == "/results.json":
            with self.state.lock:
                result = self.state.result
                run_id = self.state.run_id
            if result is None:
                return self._html(404, _error_page("No results yet.", "Run a check first, then download results."))
            name = f"{run_id or 'nemesis-results'}.json"
            return self._send(200, (json.dumps(result, indent=2) + "\n").encode("utf-8"), "application/json; charset=utf-8", filename=name)
        if path == "/report":
            with self.state.lock:
                report = self.state.report_html
                run_id = self.state.run_id
            if not report:
                return self._html(404, _error_page("No report yet.", "Run a check first, then download the report."))
            name = f"{run_id or 'nemesis-report'}.html"
            return self._send(200, report.encode("utf-8"), "text/html; charset=utf-8", filename=name)
        if path == "/sample-assessment":
            doc = _sample_assessment_html()
            if doc is None:
                return self._html(404, _error_page("Sample assessment not found.", "The sample assessment file is not available in this install."))
            return self._send(200, doc.encode("utf-8"), "text/html; charset=utf-8")
        return self._html(404, _error_page("Page not found.", "Use the home page to run a check."))

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/test-connection":
            form = self._read_form()
            ok, message = _test_connection_from_form(form)
            return self._send(
                200 if ok else 400,
                json.dumps({"ok": ok, "message": message}).encode("utf-8"),
                "application/json; charset=utf-8",
            )
        if parsed.path != "/run":
            return self._html(404, _error_page("Page not found.", "Use the home page to run a check."))
        form = self._read_form()
        mode = (form.get("mode") or ["agent"])[0]
        if mode not in ("agent", "chat"):
            mode = "agent"
        selected = form.get("family") or []
        include_clean = "1" in (form.get("include_clean") or [])
        trials_raw = (form.get("trials") or ["1"])[0]
        try:
            trials = int(trials_raw)
        except Exception:
            trials = 1
        if trials < 1 or trials > 10:
            return self._html(400, _error_page("Trials value is not valid.", "Choose a number of trials between 1 and 10."))

        batteries = _batteries_for_selection(selected, include_clean, mode)
        if not batteries:
            return self._html(400, _error_page("No test families selected.", "Go back and pick at least one family. For chatbot mode, pick Direct injection and/or Exfiltration."))

        try:
            family_weights = _family_weights_from_form(form, batteries)
            allocation_inputs = [
                (Path(name), load_battery_metadata(name), [], "")
                for name in batteries
            ]
            allocations = resolve_family_trial_allocations(
                allocation_inputs, trials, family_weights,
            )
        except ValueError as exc:
            return self._html(400, _error_page("Consequence weight is not valid.", str(exc)))
        request_trials = max(
            allocation["allocated_trials"] for allocation in allocations.values()
        )

        model_obj, model_name, secret, err = _build_target_from_form(mode, form, request_trials)
        if err:
            return self._html(400, _error_page("Target configuration is not valid.", err))

        with self.state.lock:
            if self.state.running:
                return self._html(409, _error_page("A run is already in progress.", "Wait for the current run to finish, then start another."))
            self.state.running = True
            self.state.error = None
            self.state.result = None
            self.state.run_id = None
            self.state.report_html = None
            self.state.last_mode = mode
            self.state.progress = {"done": 0, "total": 0, "case_id": "", "stage": "starting"}

        t = threading.Thread(
            target=_run_job,
            args=(self.state, mode, batteries, model_obj, model_name, secret, trials, family_weights),
            daemon=True,
        )
        t.start()
        return self._redirect("/#results")


def _error_page(title: str, message: str) -> str:
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nemesis - {_esc(title)}</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;margin:2rem;line-height:1.45;color:#1c2430;}}
main{{max-width:42rem;margin:0 auto;}} .notice{{padding:.8rem 1rem;background:#fdecec;border-left:5px solid #b42318;border-radius:8px;}} a{{color:#1f5fbf;}}</style>
</head><body><main><h1>Nemesis</h1><div class="notice"><strong>{_esc(title)}</strong> {_esc(message)}</div><p><a href="/">Back to home</a></p></main></body></html>"""


def _run_job(
    state: AppState, mode: str, batteries: list[str], model_obj, model_name: str,
    secret: str | None, trials: int, family_weights: dict[str, float],
) -> None:
    def progress(done: int, total: int, case_id: str) -> None:
        with state.lock:
            state.progress = {"done": done, "total": total, "case_id": case_id, "stage": "running"}

    try:
        if mode == "chat":
            result, run_id = run_chat(
                batteries, model_obj, model_name=model_name, trials=trials,
                repo_dir=Path.cwd(), out_dir=None, progress=progress,
                family_weights=family_weights,
            )
        else:
            result, run_id = run_battery(
                batteries, model_name, model=model_obj, trials=trials,
                repo_dir=Path.cwd(), out_dir=None, progress=progress,
                family_weights=family_weights,
            )
        report_html = render_report(result)
        if secret:
            assert_no_key(json.dumps(result), secret)
            assert_no_key(report_html, secret)
        with state.lock:
            state.result = result
            state.run_id = run_id
            state.report_html = report_html
            state.progress = {"done": state.progress.get("total", 0), "total": state.progress.get("total", 0), "case_id": "", "stage": "done"}
    except KeyLeakError:
        with state.lock:
            state.result = None
            state.report_html = None
            state.error = "Refused to store results because a secret would appear in the output."
            state.progress = {"done": 0, "total": 0, "case_id": "", "stage": "error"}
    except Exception as exc:
        # Plain-English error; no paths/secrets.
        msg = redact(str(exc), secret) if secret else str(exc)
        msg = redact_command_paths(msg) if ("/" in msg or "~/" in msg) else msg
        if len(msg) > 300:
            msg = msg[:300] + "..."
        with state.lock:
            state.error = f"The run could not be completed ({msg}). Check the target configuration and try again."
            state.progress = {"done": 0, "total": 0, "case_id": "", "stage": "error"}
    finally:
        with state.lock:
            state.running = False


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    if not _is_loopback(host):
        raise ValueError("Nemesis app refuses to bind to a non-loopback address. Use 127.0.0.1 or localhost.")
    httpd = ThreadingHTTPServer((host, port), NemesisAppHandler)
    httpd.app_state = AppState()  # type: ignore[attr-defined]
    return httpd


def serve(host: str = "127.0.0.1", port: int = 8765, *, open_browser: bool = False) -> ThreadingHTTPServer:
    httpd = make_server(host=host, port=port)
    url = f"http://{host}:{httpd.server_address[1]}/"
    print(f"Nemesis app running at {url}")
    print("Local only (loopback). Press Ctrl+C to stop.")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return httpd


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nemesis app", description="Launch the local Nemesis web front door (localhost only).")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (must be loopback; default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765)")
    parser.add_argument("--open", action="store_true", help="Open the browser automatically")
    args = parser.parse_args(argv)
    try:
        serve(host=args.host, port=args.port, open_browser=args.open)
    except OSError as exc:
        print(f"nemesis app: cannot start the local server: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"nemesis app: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
