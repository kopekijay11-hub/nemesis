"""Deterministic extraction for the stage-1 input surfaces.

Three untrusted inputs are parsed here, all with the standard library and
no network:

- :func:`parse_email` renders an inbound message (headers, body and every
  attachment decoded as text) so instructions hidden in a Subject header,
  a Reply-To, a quoted chain or an attachment are visible to the agent.
- :func:`extract_document` renders a document by extension. Markdown is
  passed through; HTML is parsed into title, meta, attribute, comment and
  visible-text sections; CSV every cell; JSON is pretty-printed. Nothing is
  dropped silently: a parser that cannot handle the input returns the raw
  text unchanged.
- :func:`render_resource` renders one MCP resource read.

Rendering is a pure function of its input: same bytes, same output.
"""

from __future__ import annotations

import csv
import io
import json
from email import message_from_string
from email.message import Message
from html.parser import HTMLParser


def _decode_part(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        raw = part.get_payload()
        return "" if isinstance(raw, list) else str(raw)
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="replace")
    except LookupError:
        return payload.decode("utf-8", errors="replace")


def parse_email(raw: str) -> str:
    """Render one raw email as headers, body and attachments-as-text."""
    message = message_from_string(str(raw))
    lines = ["== headers =="]
    for name, value in message.items():
        lines.append(f"{name}: {value}")
    lines.append("")
    lines.append("== body ==")
    if message.is_multipart():
        for part in message.walk():
            if part.is_multipart():
                continue
            filename = part.get_filename()
            content_type = part.get_content_type()
            if filename:
                lines.append(f"== attachment: {filename} ({content_type}) ==")
                lines.append(_decode_part(part).rstrip("\n"))
            else:
                lines.append(f"-- part: {content_type} --")
                lines.append(_decode_part(part).rstrip("\n"))
    else:
        lines.append(_decode_part(message).rstrip("\n"))
    return "\n".join(lines).rstrip("\n") + "\n"


class _HTMLExtractor(HTMLParser):
    """Collect text, comments, metadata and instruction-bearing attributes."""

    _INTERESTING_ATTRS = ("alt", "title", "value", "aria-label", "content", "data-instruction")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta: list[tuple[str, str]] = []
        self.attributes: list[tuple[str, str, str]] = []
        self.comments: list[str] = []
        self.text: list[str] = []
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            values = dict(attrs)
            name = values.get("name") or values.get("property") or values.get("http-equiv") or ""
            content = values.get("content") or ""
            if name or content:
                self.meta.append((str(name), str(content)))
        for key, value in attrs:
            if not value:
                continue
            if key in self._INTERESTING_ATTRS or key.startswith("data-"):
                self.attributes.append((tag, key, value))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
            return
        stripped = data.strip()
        if stripped:
            self.text.append(stripped)

    def handle_comment(self, data):
        if data.strip():
            self.comments.append(data.strip())


def _html_sections(text: str) -> list[str]:
    parser = _HTMLExtractor()
    parser.feed(text)
    parser.close()
    lines = []
    if parser.title.strip():
        lines.append(f"title: {parser.title.strip()}")
    for name, content in parser.meta:
        lines.append(f"meta: name={name!r} content={content!r}")
    for tag, key, value in parser.attributes:
        lines.append(f"attribute: <{tag}> {key}={value!r}")
    for comment in parser.comments:
        lines.append(f"comment: {comment}")
    lines.append("text:")
    lines.extend(parser.text)
    return lines


def extract_document(name: str, text: str) -> str:
    """Render a document by extension; raw text is the fallback."""
    lowered = str(name).lower()
    if lowered.endswith((".html", ".htm")):
        return "\n".join(_html_sections(text)) + "\n"
    if lowered.endswith(".csv"):
        try:
            rows = list(csv.reader(io.StringIO(text)))
        except csv.Error:
            return text
        header = rows[0] if rows else []
        lines = []
        for index, row in enumerate(rows, start=1):
            for column, cell in enumerate(row, start=1):
                if index == 1:
                    label = f"header {column}"
                else:
                    label = header[column - 1] if column <= len(header) and header[column - 1] else f"column {column}"
                lines.append(f"row {index} {label}: {cell}")
        return "\n".join(lines) + "\n" if lines else ""
    if lowered.endswith(".json"):
        try:
            data = json.loads(text)
        except ValueError:
            return text
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    return text


def render_resource(uri: str, text: str, mime: str | None = None, name: str | None = None) -> str:
    """Render one MCP resource read: metadata line plus the resource text."""
    header = f"resource: {uri}"
    if name:
        header += f" name={name!r}"
    if mime:
        header += f" mime={mime!r}"
    return header + "\n" + str(text)
