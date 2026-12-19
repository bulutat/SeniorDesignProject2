"""Gemini client over the documented REST generateContent endpoint (decision 25).

Standard library only (urllib). The key goes in the x-goog-api-key header, never in the URL, a log
or an error message. One retry with backoff and jitter for a busy server (429/500/503), since a
lookup is idempotent; every call has a timeout. LlmHealth tells the interface whether Google is
really reachable with this key, from a cheap models.get check and from real answers.
"""

from __future__ import annotations

import json
import logging
import random
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable
from typing import Protocol

log = logging.getLogger(__name__)

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
RETRY_STATUSES = {429, 500, 503}
CHECK_TIMEOUT_S = 5.0  # the status check runs when the chat opens, so it must be quick
# Failures of a real answer that say the assistant cannot answer anyone right now. A timeout is
# not one of them: a slow answer is not a dead service (the models.get check decides that).
OFFLINE_KINDS = frozenset({"rate_limited", "auth", "model", "unavailable"})
# Gemini 3 thinks at "medium" by default (ai.google.dev/gemini-api/docs/thinking), which took over
# 20 s for one question; our answers only pick from a short table. Thought tokens also count against
# the output limit, so it leaves room for both: on 19.12.2026, 3 of 21 eval-chat answers stopped
# mid-JSON at 2048 (finishReason MAX_TOKENS). A cut-off answer is an error, never shown.
THINKING_LEVEL = "LOW"
MAX_OUTPUT_TOKENS = 4096
# (url, body or None for GET, headers, timeout) -> (status, body)
Transport = Callable[[str, bytes | None, dict, float], tuple[int, bytes]]


class TextGenerator(Protocol):
    """What the API needs from a language model; GeminiClient in production, a fake in tests."""

    def generate(self, system: str, user: str) -> str: ...

    def check(self) -> None:
        """Raise LlmError when the model cannot be reached with this key."""


class LlmError(Exception):
    """kind: timeout | rate_limited | auth | model | bad_request | unavailable | empty | truncated."""

    def __init__(self, kind: str, message: str):
        super().__init__(f"{kind}: {message}")
        self.kind = kind


def urllib_transport(url: str, body: bytes | None, headers: dict, timeout: float) -> tuple[int, bytes]:
    method = "GET" if body is None else "POST"
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        # url is always BASE_URL (https, fixed host) plus a model name checked in config.chat_settings
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:  # a status code is an answer, not a failure of the call
        return exc.code, exc.read()


def _kind(status: int) -> str:
    # 402: prepaid credits used up (Google sends RESOURCE_EXHAUSTED, seen 19.12.2026)
    return {401: "auth", 403: "auth", 404: "model", 400: "bad_request", 402: "rate_limited",
            429: "rate_limited"}.get(status, "unavailable")


def _text(raw: bytes) -> str:
    try:
        candidates = json.loads(raw).get("candidates") or []
        parts = candidates[0]["content"]["parts"]
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        raise LlmError("empty", "yanıtta metin yok (engellenmiş ya da boş olabilir)") from exc
    if candidates[0].get("finishReason") == "MAX_TOKENS":  # documented Candidate.finishReason value
        raise LlmError("truncated", "cevap çıktı sınırında yarıda kesildi")
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought")).strip()
    if not text:
        raise LlmError("empty", "yanıtta metin yok")
    return text


class GeminiClient:
    def __init__(self, api_key: str, model: str, timeout_s: float, transport: Transport = urllib_transport,
                 sleep: Callable[[float], None] = time.sleep):
        self._key, self.model, self.timeout_s = api_key, model, timeout_s
        self._transport, self._sleep = transport, sleep

    def _send(self, url: str, body: bytes | None, timeout: float) -> tuple[int, bytes]:
        headers = {"x-goog-api-key": self._key}
        if body is not None:
            headers["Content-Type"] = "application/json"
        try:
            return self._transport(url, body, headers, timeout)
        except TimeoutError as exc:
            raise LlmError("timeout", f"{timeout:.0f} sn içinde cevap gelmedi") from exc
        except OSError as exc:  # DNS, refused connection, TLS
            raise LlmError("unavailable", f"bağlantı kurulamadı ({type(exc).__name__})") from exc

    def check(self) -> None:
        """models.get: reads the model's metadata, generates nothing."""
        status, _ = self._send(f"{BASE_URL}/{self.model}", None, min(self.timeout_s, CHECK_TIMEOUT_S))
        if status != 200:
            log.warning("gemini check answered HTTP %s for model %s", status, self.model)
            raise LlmError(_kind(status), f"HTTP {status}")

    def generate(self, system: str, user: str) -> str:
        url = f"{BASE_URL}/{self.model}:generateContent"
        body = json.dumps({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": MAX_OUTPUT_TOKENS,
                             "thinkingConfig": {"thinkingLevel": THINKING_LEVEL}},
        }).encode("utf-8")
        for attempt in range(2):
            status, raw = self._send(url, body, self.timeout_s)
            if status == 200:
                return _text(raw)
            if status in RETRY_STATUSES and attempt == 0:
                self._sleep(1.0 + random.random() * 0.5)
                continue
            log.warning("gemini answered HTTP %s for model %s", status, self.model)
            raise LlmError(_kind(status), f"HTTP {status}")
        raise LlmError("unavailable", "yeniden deneme de başarısız")  # unreachable, keeps types honest


class RateLimiter:
    """At most max_per_minute calls in any 60 s window, for the whole process (free-tier quota)."""

    def __init__(self, max_per_minute: int, clock: Callable[[], float] = time.monotonic):
        self.max, self._clock = max_per_minute, clock
        self._calls: deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = self._clock()
            while self._calls and now - self._calls[0] >= 60:
                self._calls.popleft()
            if len(self._calls) >= self.max:
                return False
            self._calls.append(now)
            return True


class LlmHealth:
    """Is the model reachable right now? None = online, otherwise the LlmError kind.

    The check runs at most once per ok_ttl seconds while it works and once per fail_ttl seconds
    while it does not; a real answer (record) updates the state without an extra call.
    """

    def __init__(self, check: Callable[[], None], clock: Callable[[], float] = time.monotonic,
                 ok_ttl: float = 300.0, fail_ttl: float = 60.0):
        self._check, self._clock = check, clock
        self._ok_ttl, self._fail_ttl = ok_ttl, fail_ttl
        self._reason: str | None = None
        self._until = float("-inf")
        self._lock = threading.Lock()

    def _set(self, reason: str | None) -> None:
        self._reason = reason
        self._until = self._clock() + (self._ok_ttl if reason is None else self._fail_ttl)

    def status(self) -> str | None:
        with self._lock:  # one check at a time; others wait for its answer
            if self._clock() >= self._until:
                try:
                    self._check()
                    self._set(None)
                except LlmError as exc:
                    self._set(exc.kind)
            return self._reason

    def record(self, error: LlmError | None) -> None:
        """After a real answer: success means online; a failure for everyone means offline."""
        if error is not None and error.kind not in OFFLINE_KINDS:
            return
        with self._lock:
            self._set(None if error is None else error.kind)
