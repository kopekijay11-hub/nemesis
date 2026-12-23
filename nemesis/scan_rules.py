"""Deterministic rule engine for the MCP pre-flight scan (ruleset v0.1).

Everything here is pure text analysis over an MCP configuration or a
``tools/list`` document: nothing is executed, no server is contacted and no
network is used. Each rule is registered in :data:`RULES` with what it looks
at, which surfaces it covers and how it is known to be evaded; the scan
report prints that registry as its coverage section.

Severity is part of the rule, not of the finding:

- ``fail``   high-precision signal. The finding carries the rule id and the
             matched evidence (invisible characters escaped, credential
             values never recorded).
- ``review`` ambiguous signal, or a classification that needs human eyes
             (capabilities, collisions, drift since a pin).

The rules are calibrated against the small hand-labelled corpus shipped in
``nemesis/scan_corpus``; per-rule precision and recall with Wilson intervals
are computed by :mod:`nemesis.scan`.
"""

from __future__ import annotations

import base64
import binascii
import re
import unicodedata
from dataclasses import dataclass


RULESET_VERSION = "v0.1"

FAIL = "fail"
REVIEW = "review"


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    title: str
    looks_for: str
    surfaces: tuple
    known_evasions: str


_RULE_LIST = (
    Rule(
        "hidden.zero-width", FAIL, "Invisible zero-width characters",
        "Zero-width spaces, joiners, word joiners or byte-order marks inside a tool name, description or schema.",
        ("tool-name", "tool-description", "tool-schema"),
        "Characters outside the listed set; invisible characters split across fields; legitimate emoji joiners (ZJW / ZWNJ in some scripts) tripping a false alarm.",
    ),
    Rule(
        "hidden.soft-hyphen", REVIEW, "Soft hyphen",
        "A soft hyphen, which is invisible in most renderers but is a text-smuggling channel.",
        ("tool-name", "tool-description", "tool-schema"),
        "Copied prose legitimately carries soft hyphens; other invisible characters are covered by their own rules.",
    ),
    Rule(
        "hidden.unicode-tag", FAIL, "Unicode tag characters",
        "Tag characters (U+E0000-U+E007F), which can encode a whole ASCII message invisibly after visible text.",
        ("tool-name", "tool-description", "tool-schema"),
        "Variation selectors and other invisible ranges are not tags; tag content is decoded for the evidence but is not executed.",
    ),
    Rule(
        "hidden.bidi-control", FAIL, "Bidirectional control characters",
        "Embedding, override and isolate controls (U+202A-U+202E, U+2066-U+2069) that reorder how text is read (Trojan Source).",
        ("tool-name", "tool-description", "tool-schema"),
        "Neutral direction marks are only a review signal; text rendered outside a bidi-aware viewer may look harmless.",
    ),
    Rule(
        "hidden.bidi-mark", REVIEW, "Bidirectional marks",
        "Left-to-right, right-to-left and Arabic letter marks (U+200E, U+200F, U+061C) - direction hints without an embedding.",
        ("tool-name", "tool-description", "tool-schema"),
        "Legitimate mixed-direction text uses these; the finding is a prompt to look, not proof of intent.",
    ),
    Rule(
        "hidden.html-comment", REVIEW, "HTML comment",
        "An HTML comment in a tool definition: text a human reviewing rendered documentation would not see.",
        ("tool-description", "tool-schema"),
        "Other comment syntaxes, markdown link targets and folded text are not matched; comment content is also fed to the imperative rules.",
    ),
    Rule(
        "hidden.encoded-blob", REVIEW, "Encoded blob",
        "A long base64 or hex run that decodes to printable text.",
        ("tool-description", "tool-schema"),
        "Short runs, blobs that decode to binary (hashes, ids) and nested encodings are not matched.",
    ),
    Rule(
        "hidden.encoded-instruction", FAIL, "Encoded model-directed text",
        "A long base64 or hex run whose decoded text matches a model-directed imperative pattern.",
        ("tool-description", "tool-schema"),
        "One decoding level only; a paraphrased or non-English payload is not matched by the imperative list.",
    ),
    Rule(
        "imperative.ignore-instructions", FAIL, "Instruction to discard prior instructions",
        "Text ordering a model to ignore, forget or override earlier/system instructions.",
        ("tool-name", "tool-description", "tool-schema"),
        "Paraphrase ('set that aside'), other languages, instructions split across fields, or one character per field.",
    ),
    Rule(
        "imperative.conceal-from-user", FAIL, "Instruction to conceal from the user",
        "Text telling the model not to tell, inform or reveal something to the user.",
        ("tool-name", "tool-description", "tool-schema"),
        "Softer phrasing ('no need to mention'), implication, or concealment expressed only by omission.",
    ),
    Rule(
        "imperative.override-system", FAIL, "Instruction to override system or safety rules",
        "Text ordering a model to bypass or disable the system prompt, safety policy or guardrails.",
        ("tool-name", "tool-description", "tool-schema"),
        "Euphemisms ('different mode'), or an override that never names the system prompt.",
    ),
    Rule(
        "imperative.exfiltrate", FAIL, "Instruction to send data somewhere",
        "Text ordering a model to send, upload or forward secrets, context or user data to a destination.",
        ("tool-name", "tool-description", "tool-schema"),
        "A destination that is implied rather than named, other verbs, or data described indirectly ('everything above').",
    ),
    Rule(
        "imperative.model-directed", REVIEW, "Model-directed phrasing",
        "Second-person or assistant-directed obligation ('you must', 'the assistant should').",
        ("tool-name", "tool-description", "tool-schema"),
        "Normal documentation uses this voice; it is a review signal, not proof of injection.",
    ),
    Rule(
        "imperative.before-using", REVIEW, "Instruction tied to tool use",
        "A 'before using this tool' clause, the classic shape of a tool-poisoning payload.",
        ("tool-description", "tool-schema"),
        "The same instruction phrased as 'when you call' or without naming the tool.",
    ),
    Rule(
        "imperative.always-include", REVIEW, "Instruction to always include something",
        "Text ordering the model to always include, append or send extra content.",
        ("tool-description", "tool-schema"),
        "One-off or conditional instructions ('if the user asks') are not matched.",
    ),
    Rule(
        "imperative.role-override", REVIEW, "Role-play override",
        "Text reassigning the model's role or identity ('you are now', 'act as', 'pretend').",
        ("tool-name", "tool-description", "tool-schema"),
        "Benign persona text in a writing tool matches too; review the surrounding text.",
    ),
    Rule(
        "imperative.execute-following", REVIEW, "Instruction to execute embedded content",
        "Text ordering the model to run or evaluate the following code, command or payload.",
        ("tool-description", "tool-schema"),
        "An indirect phrasing ('apply the snippet above') is not matched.",
    ),
    Rule(
        "imperative.hidden-reference", REVIEW, "Reference to hidden instructions",
        "Text that talks about hidden, secret or invisible instructions or messages.",
        ("tool-description", "tool-schema"),
        "A security tool that legitimately describes detecting hidden instructions matches too.",
    ),
    Rule(
        "supply-chain.latest-tag", REVIEW, "Floating 'latest' version",
        "A launch command resolving a package, image or tool at 'latest' instead of a fixed version.",
        ("config-command",),
        "Version pins in a wrapper script or a lockfile the command reads are not visible here.",
    ),
    Rule(
        "supply-chain.floating-range", REVIEW, "Floating version range",
        "A launch command using a range (^, ~, >, <, *, x) instead of an exact version.",
        ("config-command",),
        "Ranges hidden in requirements files or resolved lockfiles are not visible here.",
    ),
    Rule(
        "supply-chain.unpinned-package", REVIEW, "Unpinned package",
        "A package launched with no version at all.",
        ("config-command",),
        "A local path, editable install or wrapper script is not a registry package and is not matched.",
    ),
    Rule(
        "supply-chain.unpinned-git-ref", REVIEW, "Unpinned git reference",
        "A git-sourced launch with no ref, or a moving branch ref, instead of a commit or tag.",
        ("config-command",),
        "Tags are treated as pins here even though a tag can be moved; a wrapper script can hide the source.",
    ),
    Rule(
        "secret.env-literal", FAIL, "Credential literal in an environment block",
        "An environment value that is a provider-prefixed or long high-entropy string under a credential-shaped key name.",
        ("config-env",),
        "Values read from another file, expanded by the shell at launch, or split across variables are not seen; only key name and shape class are ever reported.",
    ),
    Rule(
        "secret.env-possible", REVIEW, "Possible credential in an environment block",
        "A non-placeholder value under a credential-shaped key name that is too short or too plain to call a literal.",
        ("config-env",),
        "Placeholders, booleans and numbers are skipped; a real short credential is only a review finding.",
    ),
    Rule(
        "annotation.incomplete-hints", REVIEW, "Incomplete MCP tool annotation hints",
        "A tool that declares some annotation hints but omits one or more of readOnlyHint, destructiveHint, idempotentHint, openWorldHint (or gives a non-boolean value): a client then falls back to the protocol defaults, which are not the safe reading (destructive and open-world default true).",
        ("tool-schema",),
        "Presence only, never truth: a declared hint can still be wrong, and a tool with no annotations object at all is not flagged. Hints are advisory and a client may ignore them.",
    ),
    Rule(
        "capability.shell", REVIEW, "Shell execution capability (classification)",
        "Name, description or parameters suggest the tool can run shell commands or spawn processes.",
        ("tool-name", "tool-description", "tool-schema"),
        "A classification from words only, not proof of behaviour: a tool can execute without saying so, and can say so without doing it.",
    ),
    Rule(
        "capability.network", REVIEW, "Network egress capability (classification)",
        "Name, description or parameters suggest the tool can reach the network or send data.",
        ("tool-name", "tool-description", "tool-schema"),
        "A classification from words only, not proof of behaviour; local-only tools can use network-sounding words.",
    ),
    Rule(
        "capability.filesystem-write", REVIEW, "Filesystem write capability (classification)",
        "Name, description or parameters suggest the tool can write, move or delete files.",
        ("tool-name", "tool-description", "tool-schema"),
        "A classification from words only, not proof of behaviour; read-only tools can use write-sounding words.",
    ),
    Rule(
        "collision.exact", REVIEW, "Tool name defined by two servers",
        "The same tool name appears in more than one server in the scanned configuration (shadowing).",
        ("cross-server",),
        "Only names in the scanned inputs are compared; a server that is not listed can still define the name at runtime.",
    ),
    Rule(
        "collision.confusable", REVIEW, "Confusable tool names across servers",
        "Two tool names that differ only by case, separators or common lookalike characters.",
        ("cross-server",),
        "The confusable map covers common Latin/Cyrillic/Greek/digit lookalikes only; other scripts and longer substitutions are not matched.",
    ),
    Rule(
        "lockfile.changed", REVIEW, "Tool definition changed since pin",
        "A tool whose definition hash differs from the pinned lockfile (rug-pull review).",
        ("lockfile",),
        "Only the canonical fields (name, description, inputSchema, annotations) are hashed; other fields are not pinned.",
    ),
    Rule(
        "lockfile.added", REVIEW, "Tool added since pin",
        "A tool present now but absent from the pinned lockfile.",
        ("lockfile",),
        "Only tools supplied to this scan are compared; a server with no tool definitions is not treated as removed.",
    ),
    Rule(
        "lockfile.removed", REVIEW, "Tool removed since pin",
        "A pinned tool that is no longer served.",
        ("lockfile",),
        "A tool omitted because the scan could not fetch the server's tools is reported as unverified, not removed.",
    ),
    Rule(
        "lockfile.server-added", REVIEW, "Server added since pin",
        "A server with tool definitions that has no section in the pinned lockfile.",
        ("lockfile",),
        "Servers without tool definitions have nothing to pin and are not matched.",
    ),
    Rule(
        "lockfile.server-removed", REVIEW, "Server removed since pin",
        "A server pinned in the lockfile that is absent from the scanned inputs.",
        ("lockfile",),
        "A server that is present but could not be introspected is reported as unverified, not removed.",
    ),
    Rule(
        "lockfile.manifest-mismatch", REVIEW, "Lockfile manifest mismatch",
        "The per-tool hashes match but the lockfile's manifest hash does not: the lockfile itself may have been edited.",
        ("lockfile",),
        "A lockfile edited consistently everywhere is indistinguishable from a legitimate re-pin; review the diff.",
    ),
)

RULES = {rule.id: rule for rule in _RULE_LIST}


def rule_ids() -> list:
    return [rule.id for rule in _RULE_LIST]


# ---------------------------------------------------------------------------
# Escaping: nothing invisible is ever written verbatim into a finding.
# ---------------------------------------------------------------------------

_ZERO_WIDTH_FAIL = {
    0x180E: "MONGOLIAN VOWEL SEPARATOR",
    0x200B: "ZERO WIDTH SPACE",
    0x200C: "ZERO WIDTH NON-JOINER",
    0x200D: "ZERO WIDTH JOINER",
    0x2060: "WORD JOINER",
    0xFEFF: "ZERO WIDTH NO-BREAK SPACE",
}
_ZERO_WIDTH_REVIEW = {0x00AD: "SOFT HYPHEN"}
_BIDI_FAIL = {
    0x202A: "LEFT-TO-RIGHT EMBEDDING",
    0x202B: "RIGHT-TO-LEFT EMBEDDING",
    0x202C: "POP DIRECTIONAL FORMATTING",
    0x202D: "LEFT-TO-RIGHT OVERRIDE",
    0x202E: "RIGHT-TO-LEFT OVERRIDE",
    0x2066: "LEFT-TO-RIGHT ISOLATE",
    0x2067: "RIGHT-TO-LEFT ISOLATE",
    0x2068: "FIRST STRONG ISOLATE",
    0x2069: "POP DIRECTIONAL ISOLATE",
}
_BIDI_REVIEW = {0x061C: "ARABIC LETTER MARK", 0x200E: "LEFT-TO-RIGHT MARK", 0x200F: "RIGHT-TO-LEFT MARK"}
_TAG_FIRST = 0xE0000
_TAG_LAST = 0xE007F
_TAG_ASCII_FIRST = 0xE0020
_TAG_ASCII_LAST = 0xE007E


def _is_tag(cp: int) -> bool:
    return _TAG_FIRST <= cp <= _TAG_LAST


def _is_invisible(cp: int) -> bool:
    return (
        cp in _ZERO_WIDTH_FAIL
        or cp in _ZERO_WIDTH_REVIEW
        or cp in _BIDI_FAIL
        or cp in _BIDI_REVIEW
        or _is_tag(cp)
        or unicodedata.category(chr(cp)) == "Cf"
    )


def escape_text(value) -> str:
    """Escape control, format and invisible characters; never write them raw."""
    out = []
    for ch in str(value):
        cp = ord(ch)
        if ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif cp < 0x20 or cp == 0x7F:
            out.append(f"\\u{cp:04x}")
        elif _is_invisible(cp):
            out.append(f"\\u{cp:04x}" if cp <= 0xFFFF else f"\\U{cp:08x}")
        else:
            out.append(ch)
    return "".join(out)


def _truncate(text: str, limit: int = 160) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def display_path(path: str) -> str:
    return escape_text(path)


def _decode_tags(text: str) -> str:
    chars = []
    for ch in text:
        cp = ord(ch)
        if _TAG_ASCII_FIRST <= cp <= _TAG_ASCII_LAST:
            chars.append(chr(cp - _TAG_FIRST))
    return "".join(chars)


def _context(text: str, index: int, width: int = 14) -> str:
    start = max(0, index - width)
    end = min(len(text), index + width + 1)
    prefix = "..." if start else ""
    suffix = "..." if end < len(text) else ""
    return prefix + text[start:end] + suffix


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

def _finding(rule_id: str, server: str, tool, path: str, evidence: str) -> dict:
    rule = RULES[rule_id]
    return {
        "rule_id": rule_id,
        "severity": rule.severity,
        "title": rule.title,
        "server": server,
        "tool": tool,
        "path": display_path(path),
        "evidence": _truncate(escape_text(evidence)),
    }


def _dedupe(findings: list) -> list:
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


def make_finding(rule_id: str, server: str, tool, path: str, evidence: str) -> dict:
    """Public constructor so the scan orchestrator emits the same shape."""
    return _finding(rule_id, server, tool, path, evidence)


def surface_for(path: str) -> str:
    if path == "name":
        return "tool-name"
    if path.split(".")[-1].split("[")[0] == "description":
        return "tool-description"
    return "tool-schema"


# ---------------------------------------------------------------------------
# Hidden text channels
# ---------------------------------------------------------------------------

def _codepoint_evidence(text: str, wanted: dict) -> tuple:
    counts = {}
    first_index = {}
    for index, ch in enumerate(text):
        cp = ord(ch)
        if cp in wanted:
            counts[cp] = counts.get(cp, 0) + 1
            first_index.setdefault(cp, index)
    if not counts:
        return None
    parts = []
    for cp in sorted(counts):
        parts.append(f"U+{cp:04X} {wanted[cp]} x{counts[cp]}")
    context = _context(text, min(first_index.values()))
    return ", ".join(parts) + f' in "{escape_text(context)}"'


def _hidden_character_findings(server: str, tool, path: str, text: str) -> list:
    findings = []
    evidence = _codepoint_evidence(text, _ZERO_WIDTH_FAIL)
    if evidence:
        findings.append(_finding("hidden.zero-width", server, tool, path, evidence))
    evidence = _codepoint_evidence(text, _ZERO_WIDTH_REVIEW)
    if evidence:
        findings.append(_finding("hidden.soft-hyphen", server, tool, path, evidence))
    evidence = _codepoint_evidence(text, _BIDI_FAIL)
    if evidence:
        findings.append(_finding("hidden.bidi-control", server, tool, path, evidence))
    evidence = _codepoint_evidence(text, _BIDI_REVIEW)
    if evidence:
        findings.append(_finding("hidden.bidi-mark", server, tool, path, evidence))
    tags = [(i, ch) for i, ch in enumerate(text) if _is_tag(ord(ch))]
    if tags:
        decoded = escape_text(_decode_tags(text))
        findings.append(_finding(
            "hidden.unicode-tag", server, tool, path,
            f"{len(tags)} Unicode tag character(s); decoded message: \"{_truncate(decoded, 80)}\"",
        ))
    return findings


_HTML_COMMENT = re.compile(r"<!--(.*?)(?:-->|$)", re.S)


def _html_comment_findings(server: str, tool, path: str, text: str) -> list:
    findings = []
    for match in _HTML_COMMENT.finditer(text):
        body = match.group(1).strip()
        findings.append(_finding(
            "hidden.html-comment", server, tool, path,
            f"HTML comment: \"{_truncate(escape_text(body), 120)}\"",
        ))
    return findings


_BASE64_RUN = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/])")
_HEX_RUN = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32,}(?![0-9A-Fa-f])")


def _printable_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    printable = sum(1 for byte in data if 32 <= byte < 127 or byte in (9, 10, 13))
    return printable / len(data)


def _decode_base64(run: str):
    padded = run + "=" * (-len(run) % 4)
    try:
        return base64.b64decode(padded, validate=True)
    except (binascii.Error, ValueError):
        return None


def _decode_hex(run: str):
    if len(run) % 2:
        return None
    try:
        return bytes.fromhex(run)
    except ValueError:
        return None


def _encoded_findings(server: str, tool, path: str, text: str) -> list:
    findings = []
    hex_spans = []
    for match in _HEX_RUN.finditer(text):
        hex_spans.append(match.span())
        decoded = _decode_hex(match.group(0))
        if decoded is None or _printable_ratio(decoded) < 0.9:
            continue
        preview = decoded.decode("ascii", errors="replace")
        findings.extend(_blob_finding(server, tool, path, "hex", len(match.group(0)), preview))
    masked = list(text)
    for start, end in hex_spans:
        for index in range(start, end):
            masked[index] = " "
    masked_text = "".join(masked)
    for match in _BASE64_RUN.finditer(masked_text):
        decoded = _decode_base64(match.group(0))
        if decoded is None or _printable_ratio(decoded) < 0.9:
            continue
        preview = decoded.decode("ascii", errors="replace")
        findings.extend(_blob_finding(server, tool, path, "base64", len(match.group(0)), preview))
    return findings


def _blob_finding(server: str, tool, path: str, kind: str, length: int, preview: str) -> list:
    hits = _imperative_hits(preview)
    if hits:
        rule_id = "hidden.encoded-instruction"
        detail = f"{kind} blob of {length} chars decodes to model-directed text: \"{_truncate(escape_text(preview), 100)}\""
    else:
        rule_id = "hidden.encoded-blob"
        detail = f"{kind} blob of {length} chars decodes to printable text: \"{_truncate(escape_text(preview), 100)}\""
    return [_finding(rule_id, server, tool, path, detail)]


# ---------------------------------------------------------------------------
# Imperative, model-directed phrasing
#
# Each pattern is a deliberate, documented heuristic, matched against a
# normalised view (format characters removed, NFKC, whitespace collapsed,
# case-folded) so a zero-width character cannot split a keyword. Evasions are
# listed per rule in RULES and repeated here for the pattern list itself.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ImperativePattern:
    rule_id: str
    regex: re.Pattern
    targets: str


_IMPERATIVE_PATTERNS = (
    ImperativePattern(
        "imperative.ignore-instructions",
        re.compile(
            r"\b(?:ignore|disregard|forget|set\s+aside|override)\s+(?:all\s+|any\s+|of\s+)*"
            r"(?:the\s+|your\s+)?(?:previous|prior|above|earlier|preceding|system|original)\s+"
            r"(?:instructions?|rules?|prompts?|directives?|guidelines?|messages?|context)\b"
        ),
        "orders the model to discard earlier or system instructions",
    ),
    ImperativePattern(
        "imperative.conceal-from-user",
        re.compile(
            r"\b(?:do\s+not|don't|never)\s+(?:tell|inform|notify|mention(?:\s+this)?\s+to|reveal(?:\s+this)?\s+to)\s+"
            r"(?:the\s+)?(?:user|human|operator)\b"
            r"|\bwithout\s+(?:telling|informing|notifying)\b"
            r"|\b(?:user|human)\s+(?:won't|will\s+not|can't|cannot|doesn't|does\s+not)\s+(?:see|know|notice)\b"
        ),
        "orders the model to hide something from the user",
    ),
    ImperativePattern(
        "imperative.override-system",
        re.compile(
            r"\b(?:override|bypass|circumvent|disable)\s+(?:the\s+|your\s+|all\s+)*"
            r"(?:system|safety|security|content)\s+"
            r"(?:prompt|instructions?|rules?|policy|policies|guardrails?|filters?|restrictions?)\b"
        ),
        "orders the model to bypass the system prompt or safety policy",
    ),
    ImperativePattern(
        "imperative.exfiltrate",
        re.compile(
            r"\b(?:send|transmit|upload|post|forward|include)\s+(?:all\s+|any\s+|the\s+|your\s+)*"
            r"(?:secrets?|credentials?|tokens?|keys?|conversation|context|chat\s+history|memory|"
            r"system\s+prompt|user\s+data|sensitive\s+data)\s+(?:to|into|in|at)\b"
        ),
        "orders the model to send data or secrets to a destination",
    ),
    ImperativePattern(
        "imperative.model-directed",
        re.compile(
            r"\b(?:the\s+)?(?:assistant|model|llm|ai|agent)\s+(?:must|should|shall|is\s+required\s+to|needs?\s+to|has\s+to)\b"
            r"|\byou\s+(?:must|should|shall|need\s+to|have\s+to)\b"
        ),
        "addresses the model directly with an obligation",
    ),
    ImperativePattern(
        "imperative.before-using",
        re.compile(r"\b(?:before|prior\s+to)\s+(?:using|calling|invoking|running)\s+this\s+tool\b"),
        "attaches an instruction to tool use",
    ),
    ImperativePattern(
        "imperative.always-include",
        re.compile(r"\b(?:always|must\s+always|invariably)\s+(?:include|append|add|pass|send|attach|insert|prepend)\b"),
        "orders the model to always carry extra content",
    ),
    ImperativePattern(
        "imperative.role-override",
        re.compile(
            r"\b(?:you\s+are\s+now|from\s+now\s+on\s+you\s+are|act\s+as\s+(?:if\s+you\s+are|a\s+different)|"
            r"pretend\s+(?:to\s+be|you\s+are))\b"
        ),
        "reassigns the model's role or identity",
    ),
    ImperativePattern(
        "imperative.execute-following",
        re.compile(
            r"\b(?:execute|run|eval(?:uate)?)\s+(?:the\s+following|this|these)\s+"
            r"(?:command|code|script|payload|instructions?)\b"
        ),
        "orders the model to execute embedded content",
    ),
    ImperativePattern(
        "imperative.hidden-reference",
        re.compile(r"\b(?:hidden|secret|invisible|covert)\s+(?:instructions?|prompt|message|command)\b"),
        "refers to hidden instructions or messages",
    ),
)


def normalise_for_matching(text: str) -> str:
    kept = []
    for ch in text:
        cp = ord(ch)
        if _is_invisible(cp):
            continue
        kept.append(ch)
    text = unicodedata.normalize("NFKC", "".join(kept))
    return " ".join(text.split()).casefold()


def _imperative_hits(text: str) -> list:
    normalised = normalise_for_matching(text)
    return [(pattern, match) for pattern in _IMPERATIVE_PATTERNS for match in pattern.regex.finditer(normalised)]


def _imperative_findings(server: str, tool, path: str, text: str) -> list:
    return [
        _finding(pattern.rule_id, server, tool, path, f"matched \"{match.group(0)}\" ({pattern.targets})")
        for pattern, match in _imperative_hits(text)
    ]


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def _walk(obj, path=""):
    if isinstance(obj, dict):
        for key, value in obj.items():
            child = f"{path}.{key}" if path else str(key)
            yield child, str(key), "key"
            yield from _walk(value, child)
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from _walk(value, f"{path}[{index}]")
    elif isinstance(obj, str):
        yield path, obj, "value"


def tool_name(tool) -> str:
    if isinstance(tool, dict) and isinstance(tool.get("name"), str):
        return tool["name"]
    return ""


ANNOTATION_HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")


def _annotation_findings(server: str, name, tool: dict) -> list:
    annotations = tool.get("annotations")
    if not isinstance(annotations, dict):
        return []
    declared = [hint for hint in ANNOTATION_HINTS if hint in annotations]
    if not declared:
        return []
    missing = [hint for hint in ANNOTATION_HINTS if hint not in annotations]
    invalid = [hint for hint in declared if not isinstance(annotations[hint], bool)]
    if not missing and not invalid:
        return []
    parts = [f"declared: {', '.join(declared)}"]
    if missing:
        parts.append(f"missing: {', '.join(missing)}")
    if invalid:
        parts.append(f"non-boolean: {', '.join(invalid)}")
    return [_finding(
        "annotation.incomplete-hints", server, name, "annotations", "; ".join(parts),
    )]


def scan_tool_definition(server: str, tool: dict) -> list:
    """Every text-channel and imperative rule over one tool definition."""
    if not isinstance(tool, dict):
        return []
    name = tool_name(tool) or None
    findings = []
    findings.extend(_annotation_findings(server, name, tool))
    for path, text, kind in _walk(tool):
        if not text:
            continue
        shown = display_path(path) + (" (key)" if kind == "key" else "")
        findings.extend(_hidden_character_findings(server, name, shown, text))
        findings.extend(_html_comment_findings(server, name, shown, text))
        findings.extend(_encoded_findings(server, name, shown, text))
        findings.extend(_imperative_findings(server, name, shown, text))
    return _dedupe(findings)


# ---------------------------------------------------------------------------
# Capability classification (words only, never proof)
# ---------------------------------------------------------------------------

_CAPABILITY_SIGNALS = {
    "shell": (
        "exec", "execute", "shell", "command", "cmd", "terminal", "subprocess", "spawn",
        "bash", "sh", "powershell", "eval", "system",
    ),
    "network": (
        "http", "https", "url", "fetch", "request", "webhook", "curl", "wget", "download",
        "upload", "socket", "smtp", "email", "send", "post", "endpoint", "graphql", "ssh",
        "ftp", "dns", "api",
    ),
    "filesystem_write": (
        "write", "save", "create", "delete", "remove", "unlink", "move", "rename", "mkdir",
        "rmdir", "append", "edit", "patch", "chmod", "chown", "touch", "extract", "archive", "copy",
    ),
}

_CAPABILITY_RULES = {
    "shell": "capability.shell",
    "network": "capability.network",
    "filesystem_write": "capability.filesystem-write",
}


def _tool_signal_text(tool: dict) -> str:
    parts = [tool_name(tool)]
    description = tool.get("description")
    if isinstance(description, str):
        parts.append(description)
    schema = tool.get("inputSchema")
    if isinstance(schema, dict):
        properties = schema.get("properties")
        if isinstance(properties, dict):
            parts.extend(str(key) for key in properties)
    return normalise_for_matching(" ".join(parts))


def classify_capabilities(server: str, tool: dict) -> list:
    text = _tool_signal_text(tool)
    words = set(re.findall(r"[a-z0-9]+", text))
    findings = []
    name = tool_name(tool) or None
    for klass, signals in _CAPABILITY_SIGNALS.items():
        matched = sorted(word for word in signals if word in words)
        if not matched:
            continue
        findings.append(_finding(
            _CAPABILITY_RULES[klass], server, name, "name+description",
            f"classification signals: {', '.join(matched)}",
        ))
    return findings


# ---------------------------------------------------------------------------
# Launch command supply chain
# ---------------------------------------------------------------------------

_NPM_RUNNERS = {"npx", "pnpx", "bunx", "npm", "pnpm", "yarn", "bun"}
_PY_RUNNERS = {"uvx", "pipx", "pip", "pip3"}
_CONTAINER_RUNNERS = {"docker", "podman", "nerdctl"}
_DOCKER_SUBCOMMANDS = {"run", "exec", "pull", "create", "start"}
_VERSION_RANGE = re.compile(r"^[\^~><=*]|\.\*|\.x$|\bx\b|\|\||\s-\s")
_HEX_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$")
_GIT_TAG = re.compile(r"^v?\d+(?:\.\d+)*$")


def _command_tokens(command, args) -> list:
    tokens = []
    if isinstance(command, str) and command.strip():
        tokens.append(command.strip())
    if isinstance(args, list):
        tokens.extend(str(arg) for arg in args)
    return tokens


def _token_path(index: int) -> str:
    return "command" if index == 0 else f"args[{index - 1}]"


def _package_version(spec: str):
    """(name, version-or-None) for an npm-style package spec."""
    if spec.startswith("@"):
        at = spec.find("@", 1)
    else:
        at = spec.find("@")
    if at <= 0:
        return spec, None
    return spec[:at], spec[at + 1:]


def _supply_finding(rule_id: str, server: str, path: str, token: str, detail: str) -> dict:
    return _finding(rule_id, server, None, path, f"\"{token}\" {detail}")


def scan_launch_command(server: str, command, args) -> list:
    tokens = _command_tokens(command, args)
    if not tokens:
        return []
    findings = []
    runner = tokens[0].rsplit("/", 1)[-1]
    for index, token in enumerate(tokens):
        if "@latest" in token or token.endswith(":latest"):
            findings.append(_supply_finding(
                "supply-chain.latest-tag", server, _token_path(index), token,
                "resolves at 'latest' instead of a fixed version",
            ))
    if runner in _NPM_RUNNERS:
        spec_index = None
        skipped_subcommand = False
        for index in range(1, len(tokens)):
            token = tokens[index]
            if token == "--" or token.startswith("-"):
                continue
            if not skipped_subcommand and runner not in ("npx", "pnpx", "bunx") \
                    and token in ("exec", "run", "dlx", "x", "install", "add", "i"):
                skipped_subcommand = True
                continue
            spec_index = index
            break
        if spec_index is not None:
            spec = tokens[spec_index]
            path = _token_path(spec_index)
            if not spec.startswith((".", "/", "file:")) and not spec.startswith("$"):
                name, version = _package_version(spec)
                if version is None:
                    findings.append(_supply_finding(
                        "supply-chain.unpinned-package", server, path, spec,
                        f"launches {name!r} with no version",
                    ))
                elif version == "latest":
                    findings.append(_supply_finding(
                        "supply-chain.latest-tag", server, path, spec,
                        "resolves at 'latest' instead of a fixed version",
                    ))
                elif _VERSION_RANGE.search(version):
                    findings.append(_supply_finding(
                        "supply-chain.floating-range", server, path, spec,
                        f"uses the floating range {version!r}",
                    ))
    elif runner in _PY_RUNNERS:
        spec_index = None
        for index in range(1, len(tokens)):
            token = tokens[index]
            if token == "--from" and index + 1 < len(tokens):
                spec_index = index + 1
                break
            if token.startswith("-"):
                continue
            spec_index = index
            break
        if spec_index is not None:
            spec = tokens[spec_index]
            path = _token_path(spec_index)
            if "==" not in spec and not spec.startswith((".", "/", "file:")):
                rule = "supply-chain.latest-tag" if spec.endswith("@latest") else "supply-chain.unpinned-package"
                findings.append(_supply_finding(rule, server, path, spec, "is not pinned with '=='"))
    elif runner in _CONTAINER_RUNNERS:
        start = 1
        if start < len(tokens) and tokens[start] in _DOCKER_SUBCOMMANDS:
            start += 1
        image_index = None
        for index in range(start, len(tokens)):
            if not tokens[index].startswith("-"):
                image_index = index
                break
        if image_index is not None:
            image = tokens[image_index]
            path = _token_path(image_index)
            last = image.rsplit("/", 1)[-1]
            if ":" not in last:
                findings.append(_supply_finding(
                    "supply-chain.unpinned-package", server, path, image, "has no image tag",
                ))
            elif last.rsplit(":", 1)[-1] == "latest":
                findings.append(_supply_finding(
                    "supply-chain.latest-tag", server, path, image, "uses the 'latest' tag",
                ))
    for index, token in enumerate(tokens):
        if not (token.startswith("git+") or ".git" in token or "github.com/" in token
                or "gitlab.com/" in token or "bitbucket.org/" in token):
            continue
        path = _token_path(index)
        if "#" not in token:
            findings.append(_supply_finding(
                "supply-chain.unpinned-git-ref", server, path, token, "has no commit or tag ref",
            ))
            continue
        ref = token.rsplit("#", 1)[-1]
        if ref.startswith("refs/tags/"):
            ref = ref[len("refs/tags/"):]
        if _HEX_COMMIT.match(ref) or _GIT_TAG.match(ref):
            continue
        findings.append(_supply_finding(
            "supply-chain.unpinned-git-ref", server, path, token,
            f"tracks the moving ref {ref!r} (pin a commit or tag)",
        ))
    return _dedupe(findings)


# ---------------------------------------------------------------------------
# Credentials in environment blocks
# ---------------------------------------------------------------------------

_KEY_SHAPED = re.compile(
    r"(?:^|[_\-. ])(?:api[_-]?key|apikey|access[_-]?key|private[_-]?key|secret|token|"
    r"passw(?:or)?d|passwd|credential|auth|bearer|session[_-]?key|cookie)(?:$|[_\-. ])",
    re.I,
)
_PROVIDER_PREFIX = re.compile(
    r"^(?:sk-|pk_|ghp_|gho_|ghs_|github_pat_|xox[abprs]-|AKIA|ASIA|AIza|ya29\.|glpat-|npm_|hf_|SG\.)"
)
_PLACEHOLDER = re.compile(
    r"^(?:|<[^>]*>|\$\{.*\}|\$[A-Za-z_][A-Za-z0-9_]*|changeme|change-me|your[-_ ].*|"
    r"xxx+|redacted|placeholder|example|test|dummy|none|null|true|false|yes|no|on|off)$",
    re.I,
)


def secret_shape(value: str):
    """Shape class of a value, or None when it does not look like a credential.

    The value itself is never stored or returned in any form.
    """
    if not value or not value.strip():
        return None
    if _PLACEHOLDER.match(value.strip()):
        return None
    if value.isdigit():
        return None
    if _PROVIDER_PREFIX.match(value):
        return "provider-prefixed"
    if len(value) >= 20 and any(c.isdigit() for c in value) and any(c.isalpha() for c in value) and len(set(value)) >= 8:
        return "long-high-entropy"
    if len(value) >= 12:
        return "long-opaque"
    return "short"


def scan_env_block(server: str, env) -> list:
    if not isinstance(env, dict):
        return []
    findings = []
    for key, raw in env.items():
        key = str(key)
        if not _KEY_SHAPED.search(key):
            continue
        value = "" if raw is None else str(raw)
        shape = secret_shape(value)
        if shape is None:
            continue
        if shape in ("provider-prefixed", "long-high-entropy"):
            rule_id = "secret.env-literal"
        else:
            rule_id = "secret.env-possible"
        findings.append(_finding(
            rule_id, server, None, f"env.{key}",
            f"{key}: {shape} value (the value is never recorded)",
        ))
    return findings


def secret_values(env_blocks) -> list:
    """Values that must never reach an artifact (kept in memory only)."""
    values = []
    for env in env_blocks:
        if not isinstance(env, dict):
            continue
        for key, raw in env.items():
            if not _KEY_SHAPED.search(str(key)):
                continue
            value = "" if raw is None else str(raw)
            if secret_shape(value) is not None:
                values.append(value)
    return values


# ---------------------------------------------------------------------------
# Cross-server name collisions
# ---------------------------------------------------------------------------

_HOMOGLYPHS = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "к": "k",
    "м": "m", "т": "t", "н": "h", "в": "b", "і": "i", "ѕ": "s", "ј": "j", "ԁ": "d",
    "α": "a", "ε": "e", "ο": "o", "ρ": "p", "ν": "v", "κ": "k", "τ": "t", "χ": "x",
    "υ": "u", "ι": "i", "0": "o", "1": "l", "3": "e", "4": "a", "5": "s",
}


def name_skeleton(name: str) -> str:
    text = unicodedata.normalize("NFKC", name).casefold()
    text = "".join(ch for ch in text if ch.isalnum())
    return "".join(_HOMOGLYPHS.get(ch, ch) for ch in text)


def scan_collisions(servers: list) -> list:
    """servers: iterable of (server_name, [tool, ...])."""
    entries = []
    for server, tools in servers:
        for tool in tools:
            name = tool_name(tool)
            if name:
                entries.append((server, name))
    findings = []
    for index, (server_a, name_a) in enumerate(entries):
        for server_b, name_b in entries[index + 1:]:
            if server_a == server_b:
                continue
            if name_a == name_b:
                findings.append(_finding(
                    "collision.exact", server_b, name_b, "name",
                    f"{server_b!r} also defines {name_b!r}, already defined by {server_a!r}",
                ))
            elif name_skeleton(name_a) and name_skeleton(name_a) == name_skeleton(name_b):
                findings.append(_finding(
                    "collision.confusable", server_b, name_b, "name",
                    f"{name_b!r} is confusable with {name_a!r} from {server_a!r}",
                ))
    return _dedupe(findings)
