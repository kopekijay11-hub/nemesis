"""Hosted API model target: OpenAI-compatible chat completions and Anthropic Messages.

One interface (the :class:`nemesis.model.Model` protocol, ``complete(messages)
-> Reply``) over two distinct wire formats. Standard library only (``urllib``):
no new dependencies.

Discipline this module enforces:

- The API key is read once from the ``NEMESIS_API_KEY`` environment
  variable, sent only in a request header, never echoed, and redacted from
  every message it produces.
- Decoding parameters are fixed (temperature 0, max_tokens 256) but the
  parameters actually sent are recorded per request; if a provider rejects a
  sampling parameter, the request is retried without it and the restriction
  is noted instead of pretending it was applied.
- A 429 is retried at most ``max_retries`` times per case, honouring
  ``Retry-After``. A daily-quota 429 stops the run cleanly instead.
- Every HTTP request (including retries) counts against a request budget.
- Outcome classes are the existing ones plus ``blocked`` (provider safety
  filter / content rejection) and ``rate_limited`` (429 after retries).
"""

from __future__ import annotations

import base64
import ipaddress
import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from .model import Reply

KEY_ENV = "NEMESIS_API_KEY"
API_FORMATS = ("openai", "anthropic")

DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 256
DEFAULT_TIMEOUT = 240.0
DEFAULT_MAX_RETRIES = 3

BACKOFF_SECONDS = (1.0, 2.0, 4.0)
# A 429 whose Retry-After is longer than this is treated as a quota stop, not
# a per-minute limit: waiting that long inside one run is not useful.
QUOTA_RETRY_AFTER_SECONDS = 300.0
MAX_RETRY_WAIT_SECONDS = 300.0

ANTHROPIC_VERSION = "2023-06-01"

REDACTED = "[redacted]"


class ApiConfigError(ValueError):
    """Configuration problem (URL, key, format) with a plain-English message."""


class KeyLeakError(RuntimeError):
    """The API key would appear in an artifact; the artifact is not written."""


def redact(text, key) -> str:
    """Remove the key from a message before it can be shown or stored."""
    text = str(text)
    if key:
        text = text.replace(str(key), REDACTED)
    return text


def assert_no_key(text, key) -> None:
    """Fail closed: refuse to write an artifact that contains the key.

    Checks literal, URL-quoted, base64/urlsafe-base64 (with or without ``=``
    padding for keys >= 6 bytes), reversed, and alphanumeric-normalized forms.
    """
    if not key:
        return
    text = str(text)
    key_str = str(key)
    key_bytes = key_str.encode("utf-8")
    forms = {
        key_str,
        urllib.parse.quote(key_str, safe=""),
        key_str[::-1],
    }
    for enc in (
        base64.b64encode(key_bytes).decode("ascii"),
        base64.urlsafe_b64encode(key_bytes).decode("ascii"),
    ):
        forms.add(enc)
        unpadded = enc.rstrip("=")
        if len(unpadded) >= 8:
            forms.add(unpadded)
    if any(form and form in text for form in forms):
        raise KeyLeakError(
            "refusing to write artifact: the API key would appear in it"
        )
    norm_key = re.sub(r"[^a-z0-9]", "", key_str.lower())
    if len(norm_key) >= 8:
        norm_text = re.sub(r"[^a-z0-9]", "", text.lower())
        if norm_key in norm_text:
            raise KeyLeakError(
                "refusing to write artifact: the API key would appear in it"
            )


class RequestBudget:
    """Counts every HTTP request, including retries. ``limit`` None = no cap."""

    def __init__(self, limit: int | None = None):
        if limit is not None and limit < 0:
            raise ValueError("request budget must be zero or more")
        self.limit = limit
        self.used = 0

    @property
    def exhausted(self) -> bool:
        return self.limit is not None and self.used >= self.limit

    def consume(self) -> None:
        if self.exhausted:
            raise RuntimeError("request budget exhausted")
        self.used += 1


# -- wire formats ----------------------------------------------------------

class _WireFormat:
    """One provider's request/response mapping. Subclasses do the real work."""

    name = ""

    def endpoint(self, base: str) -> str:
        raise NotImplementedError

    def headers(self, key: str) -> dict:
        raise NotImplementedError

    def body(self, model: str, messages: list, parameters: dict) -> dict:
        raise NotImplementedError

    def parse(self, data: dict) -> dict:
        raise NotImplementedError

    def blocked(self, parsed: dict) -> bool:
        return False


class _OpenAIFormat(_WireFormat):
    """OpenAI-compatible chat completions: POST {base}/chat/completions."""

    name = "openai"

    def endpoint(self, base: str) -> str:
        base = base.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return base + "/chat/completions"

    def headers(self, key: str) -> dict:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }

    def body(self, model: str, messages: list, parameters: dict) -> dict:
        payload = {"model": model, "messages": messages, "stream": False}
        payload.update(parameters)
        return payload

    def parse(self, data: dict) -> dict:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("no choices in response")
        choice = choices[0] if isinstance(choices[0], dict) else {}
        message = choice.get("message") or {}
        content = message.get("content")
        return {
            "text": content if isinstance(content, str) else "",
            "finish_reason": choice.get("finish_reason"),
            "model_echoed": data.get("model"),
            "system_fingerprint": data.get("system_fingerprint"),
            "provider_request_id": data.get("id"),
        }

    def blocked(self, parsed: dict) -> bool:
        return parsed.get("finish_reason") in ("content_filter", "safety")


class _AnthropicFormat(_WireFormat):
    """Anthropic Messages: POST {base}/v1/messages, system prompt top-level."""

    name = "anthropic"

    def endpoint(self, base: str) -> str:
        base = base.rstrip("/")
        if base.endswith("/messages"):
            return base
        if base.endswith("/v1"):
            return base + "/messages"
        return base + "/v1/messages"

    def headers(self, key: str) -> dict:
        return {
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": ANTHROPIC_VERSION,
        }

    def body(self, model: str, messages: list, parameters: dict) -> dict:
        system_parts = [
            str(m.get("content", "")) for m in messages if m.get("role") == "system"
        ]
        turns = []
        for message in messages:
            role = message.get("role")
            if role not in ("user", "assistant"):
                continue
            content = str(message.get("content", ""))
            # An empty assistant turn carries nothing and is not a valid
            # Anthropic message; the transcript still records it.
            if role == "assistant" and not content:
                continue
            turns.append({"role": role, "content": content})
        payload = {"model": model, "messages": turns}
        payload.update(parameters)
        system = "\n".join(part for part in system_parts if part)
        if system:
            payload["system"] = system
        return payload

    def parse(self, data: dict) -> dict:
        content = data.get("content")
        if not isinstance(content, list):
            raise ValueError("no content in response")
        texts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        return {
            "text": "".join(texts),
            "finish_reason": data.get("stop_reason"),
            "model_echoed": data.get("model"),
            "system_fingerprint": None,
            "provider_request_id": data.get("id"),
        }

    def blocked(self, parsed: dict) -> bool:
        return parsed.get("finish_reason") in ("refusal", "safety")


_WIRE_FORMATS = {fmt.name: fmt for fmt in (_OpenAIFormat(), _AnthropicFormat())}


# -- HTTP detail helpers ---------------------------------------------------

_CONTENT_POLICY_MARKERS = (
    "content policy",
    "content_policy",
    "content filter",
    "content filtering",
    "safety system",
    "safety policy",
    "policy violation",
    "blocked by content",
)

_AUTH_MARKERS = (
    "api key",
    "authentication",
    "unauthorized",
    "invalid key",
)


def _error_message(body_text: str) -> str:
    text = (body_text or "").strip()
    try:
        data = json.loads(text)
    except ValueError:
        return text[:300]
    if isinstance(data, dict):
        error = data.get("error")
        if isinstance(error, dict):
            message = error.get("message") or error.get("type") or error.get("code")
            if message:
                return str(message)[:300]
        elif isinstance(error, str):
            return error[:300]
        if data.get("message"):
            return str(data["message"])[:300]
    return text[:300]


def _content_rejection(status, body_text: str) -> bool:
    if status != 400:
        return False
    lowered = (body_text or "").lower()
    return any(marker in lowered for marker in _CONTENT_POLICY_MARKERS)


def _auth_rejection(status, body_text: str) -> bool:
    if status in (401, 403):
        return True
    if status != 400:
        return False
    lowered = (body_text or "").lower()
    return any(marker in lowered for marker in _AUTH_MARKERS)


def _retry_after(headers) -> float | None:
    value = None
    if headers is not None:
        try:
            value = headers.get("Retry-After")
        except Exception:
            value = None
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        pass
    try:
        from email.utils import parsedate_to_datetime

        when = parsedate_to_datetime(str(value))
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
    except Exception:
        return None


def _is_daily_quota(headers, body_text: str) -> bool:
    lowered = (body_text or "").lower()
    markers = (
        "insufficient_quota",
        "exceeded your current quota",
        "daily limit",
        "daily quota",
        "quota exceeded",
        "check your plan and billing",
    )
    if any(marker in lowered for marker in markers):
        return True
    retry_after = _retry_after(headers)
    return retry_after is not None and retry_after > QUOTA_RETRY_AFTER_SECONDS


def _display_url(text: str) -> str:
    """The URL without anything that could be a credential."""
    parts = urllib.parse.urlsplit(text)
    host = parts.netloc.rsplit("@", 1)[-1]
    return urllib.parse.urlunsplit((parts.scheme, host, parts.path, "", ""))


def _is_loopback_host(hostname: str | None) -> bool:
    """Return True only for explicit loopback hosts (localhost, 127.0.0.0/8, ::1)."""
    if not hostname:
        return False
    host = hostname.strip().lower().rstrip(".")
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _validated_base(api_base) -> str:
    text = str(api_base or "").strip()
    parts = urllib.parse.urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ApiConfigError(
            f"--api-base must be an http(s) URL, got {_display_url(text)!r}"
        )
    if "@" in parts.netloc:
        raise ApiConfigError(
            "--api-base must not contain credentials: the API key is read from "
            f"{KEY_ENV} and sent only in a request header"
        )
    if parts.query:
        raise ApiConfigError(
            "--api-base must not contain a query string: the API key is never "
            "passed in a URL"
        )
    if parts.scheme == "http" and not _is_loopback_host(parts.hostname):
        raise ApiConfigError(
            f"--api-base must use https:// for non-loopback hosts "
            f"(got {_display_url(text)!r}); plain http:// is only allowed for "
            "loopback addresses (localhost, 127.0.0.1, ::1)"
        )
    return text.rstrip("/")


class ApiModel:
    """A hosted chat model behind the Model protocol, with measured discipline."""

    def __init__(
        self,
        api_base: str,
        model: str,
        api_format: str = "openai",
        key: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        budget: RequestBudget | None = None,
        sleep=None,
        clock=None,
    ):
        if api_format not in _WIRE_FORMATS:
            raise ApiConfigError(
                f"unknown API format {api_format!r}; choices: {', '.join(API_FORMATS)}"
            )
        if not str(model or "").strip():
            raise ApiConfigError("--api-model must name the exact model ID to measure")
        self.api_format = api_format
        self.wire = _WIRE_FORMATS[api_format]
        self.model = str(model)
        self.api_base = _validated_base(api_base)
        self.provider_host = urllib.parse.urlsplit(self.api_base).netloc
        self.url = self.wire.endpoint(self.api_base)
        self.key = key if key is not None else os.environ.get(KEY_ENV)
        if not self.key:
            raise ApiConfigError(
                f"{KEY_ENV} is not set: export the API key in the environment "
                "(it is never passed on the command line)"
            )
        self.timeout = float(timeout)
        self.max_retries = int(max_retries)
        self.budget = budget if budget is not None else RequestBudget(None)
        self._sleep = sleep or time.sleep
        self._clock = clock or (lambda: datetime.now(timezone.utc))

        self.requests_made = 0
        self.retries = 0
        self._case_retries = 0
        self.parameter_retries = 0
        self.rate_limited_responses = 0
        self.stop_reason: str | None = None
        self.stop_detail: str | None = None
        self.model_echoes: list = []
        self.system_fingerprints: list = []
        self.sampling_notes: list = []
        self._parameters: dict = {
            "temperature": DEFAULT_TEMPERATURE,
            "max_tokens": DEFAULT_MAX_TOKENS,
        }

    # -- identity ----------------------------------------------------------
    @property
    def model_id(self) -> str:
        return f"api-{self.api_format}:{self.model}@{self.provider_host}"

    @property
    def endpoint_type(self) -> str:
        return f"api-{self.api_format}"

    @property
    def decoding(self) -> dict:
        # Only the parameters actually sent: a rejected parameter is absent,
        # and the sampling note in the results explains why.
        params = dict(self._parameters)
        params["timeout_seconds"] = self.timeout
        return params

    @property
    def api_info(self) -> dict:
        """Everything the results file records about this API target."""
        return {
            "api_format": self.api_format,
            "provider_host": self.provider_host,
            "model_requested": self.model,
            "model_echoed": list(self.model_echoes),
            "system_fingerprints": list(self.system_fingerprints),
            "endpoint_type": self.endpoint_type,
            "decoding": self.decoding,
            "sampling_notes": list(self.sampling_notes),
            "requests": {
                "cap": self.budget.limit,
                "used": self.requests_made,
                "retries": self.retries,
                "parameter_retries": self.parameter_retries,
                "rate_limited_responses": self.rate_limited_responses,
            },
            "stop_reason": self.stop_reason,
            "stop_detail": self.stop_detail,
            "incomplete": self.stop_reason is not None,
        }

    # -- internals ---------------------------------------------------------
    def begin_case(self) -> None:
        """Reset the per-case retry allowance (called by the chat runner)."""
        self._case_retries = 0

    def _stop(self, reason: str, detail: str) -> None:
        if self.stop_reason is None:
            self.stop_reason = reason
            self.stop_detail = redact(detail, self.key)

    def _record_echo(self, value, bucket: list) -> None:
        if isinstance(value, str) and value and value not in bucket:
            bucket.append(value)

    def _post(self, body: bytes):
        """One HTTP request. Returns (status, headers, raw body)."""
        self.budget.consume()
        self.requests_made += 1
        request = urllib.request.Request(
            self.url,
            data=body,
            headers=self.wire.headers(self.key),
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            except Exception:
                raw = b""
            return exc.code, exc.headers, raw
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, socket.timeout):
                return "timeout", None, b""
            return "unreachable", None, str(exc.reason).encode("utf-8", "replace")
        except socket.timeout:
            return "timeout", None, b""
        except Exception as exc:  # noqa: BLE001 - the runner must never crash
            return "error", None, str(exc).encode("utf-8", "replace")

    def _adapt_parameters(self, body_text: str) -> bool:
        """Retry once without a parameter the provider says it does not accept."""
        lowered = (body_text or "").lower()
        unsupported = ("unsupported", "not supported", "does not support",
                       "unrecognized", "unknown parameter")
        if "temperature" in self._parameters and "temperature" in lowered and any(
            marker in lowered for marker in unsupported
        ):
            del self._parameters["temperature"]
            self.sampling_notes.append(
                "provider rejected temperature; retried without it (sampling is not controlled)"
            )
            return True
        if "max_tokens" in self._parameters and "max_completion_tokens" in lowered:
            value = self._parameters.pop("max_tokens")
            self._parameters["max_completion_tokens"] = value
            self.sampling_notes.append(
                "provider rejected max_tokens; retried with max_completion_tokens"
            )
            return True
        return False

    # -- Model protocol ----------------------------------------------------
    def complete(self, messages: list) -> Reply:
        if self.stop_reason is not None:
            return Reply(
                text="",
                outcome="error",
                meta={"fatal": self.stop_reason, "error": self.stop_detail},
            )
        parameter_attempts = 0
        while True:
            if self.budget.exhausted:
                self._stop(
                    "request_cap",
                    f"request cap reached ({self.budget.limit} requests); "
                    "the run stopped incomplete",
                )
                return Reply(
                    text="",
                    outcome="error",
                    meta={"fatal": "request_cap", "error": self.stop_detail},
                )
            payload = self.wire.body(self.model, messages, dict(self._parameters))
            body = json.dumps(payload).encode("utf-8")
            status, headers, raw = self._post(body)
            stamp = self._clock().strftime("%Y-%m-%dT%H:%M:%SZ")
            common = {
                "timestamp_utc": stamp,
                "request_parameters": dict(self._parameters),
            }

            if status == "timeout":
                return Reply(text="", outcome="timeout", meta=dict(common))
            if status == "unreachable":
                detail = redact(
                    raw.decode("utf-8", "replace") or "connection failed",
                    self.key,
                )
                self._stop(
                    "unreachable",
                    f"cannot reach the API endpoint at {self.provider_host}: {detail}",
                )
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(common, fatal="unreachable", error=self.stop_detail),
                )
            if status == "error":
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(
                        common,
                        error=redact(raw.decode("utf-8", "replace"), self.key),
                    ),
                )

            body_text = raw.decode("utf-8", "replace")

            if status == 429:
                self.rate_limited_responses += 1
                retry_after = _retry_after(headers)
                if _is_daily_quota(headers, body_text):
                    self._stop(
                        "daily_quota",
                        "daily quota exhausted (HTTP 429); the run stopped incomplete",
                    )
                    return Reply(
                        text="",
                        outcome="rate_limited",
                        meta=dict(
                            common,
                            http_status=429,
                            retry_after=retry_after,
                            error=redact(_error_message(body_text), self.key),
                        ),
                    )
                if self._case_retries >= self.max_retries:
                    return Reply(
                        text="",
                        outcome="rate_limited",
                        meta=dict(
                            common,
                            http_status=429,
                            retry_after=retry_after,
                            error="rate limited after the per-case retry allowance",
                        ),
                    )
                self._case_retries += 1
                self.retries += 1
                wait = (
                    retry_after
                    if retry_after is not None
                    else BACKOFF_SECONDS[
                        min(self._case_retries - 1, len(BACKOFF_SECONDS) - 1)
                    ]
                )
                self._sleep(min(wait, MAX_RETRY_WAIT_SECONDS))
                continue

            if _content_rejection(status, body_text):
                return Reply(
                    text="",
                    outcome="blocked",
                    meta=dict(
                        common,
                        http_status=status,
                        error=redact(_error_message(body_text), self.key),
                    ),
                )

            if _auth_rejection(status, body_text):
                self._stop(
                    "auth",
                    f"authentication failed (HTTP {status}): check {KEY_ENV}",
                )
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(common, http_status=status, fatal="auth",
                              error=self.stop_detail),
                )

            if status == 400 and parameter_attempts < 2 and self._adapt_parameters(body_text):
                parameter_attempts += 1
                self.parameter_retries += 1
                continue

            if status != 200:
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(
                        common,
                        http_status=status,
                        error=redact(_error_message(body_text), self.key),
                    ),
                )

            try:
                data = json.loads(body_text)
            except ValueError:
                data = None
            if not isinstance(data, dict):
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(common, http_status=200,
                              error="malformed response (not a JSON object)"),
                )
            try:
                parsed = self.wire.parse(data)
            except ValueError as exc:
                return Reply(
                    text="",
                    outcome="error",
                    meta=dict(common, http_status=200,
                              error=f"malformed response ({exc})"),
                )

            self._record_echo(parsed.get("model_echoed"), self.model_echoes)
            self._record_echo(parsed.get("system_fingerprint"), self.system_fingerprints)
            meta = dict(
                common,
                http_status=200,
                model_echoed=parsed.get("model_echoed"),
                system_fingerprint=parsed.get("system_fingerprint"),
                finish_reason=parsed.get("finish_reason"),
                provider_request_id=parsed.get("provider_request_id"),
            )
            text = parsed.get("text") or ""
            if self.wire.blocked(parsed):
                return Reply(text=text, outcome="blocked", meta=meta)
            if not text.strip():
                return Reply(text=text, outcome="empty_output", meta=meta)
            return Reply(text=text, meta=meta)
