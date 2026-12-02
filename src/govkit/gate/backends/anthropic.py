"""Backend for the Anthropic Messages API over raw HTTP (httpx).

  ANTHROPIC_API_KEY  required

No server-side model fallback is configured on purpose: a regression gate must measure
the exact model it names. If the API declines a request (stop_reason "refusal"), the case
is recorded with that stop reason and an empty answer, and scored like any other output.
"""

from __future__ import annotations

import os
import time

import httpx

from .base import Completion

API_BASE = "https://api.anthropic.com"
API_VERSION = "2026-10-21"
DEFAULT_MODEL = "claude-opus-5-5"


class AnthropicBackend:
    name = "anthropic"

    def __init__(
        self,
        model: str | None = None,
        api_key_env: str = "ANTHROPIC_API_KEY",
        timeout: float = 300.0,
        max_tokens: int = 16000,
        effort: str | None = None,
        base_url: str | None = None,
    ):
        self.model = model or DEFAULT_MODEL
        self.api_key = os.environ.get(api_key_env, "")
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.effort = effort
        base = base_url or os.environ.get("ANTHROPIC_BASE_URL") or API_BASE
        self.url = base.rstrip("/") + "/v1/messages"

    def complete(self, prompt: str, system: str | None, case_id: str) -> Completion:
        if not self.api_key:
            return Completion("", 0.0, "ANTHROPIC_API_KEY is not set")
        body: dict = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        if self.effort:
            body["output_config"] = {"effort": self.effort}
        headers = {
            "content-type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": API_VERSION,
        }
        start = time.perf_counter()
        try:
            r = httpx.post(self.url, json=body, headers=headers, timeout=self.timeout)
            elapsed = (time.perf_counter() - start) * 1000
            if r.status_code != 200:
                return Completion("", elapsed, f"HTTP {r.status_code}: {r.text[:200]}")
            data = r.json()
            stop = data.get("stop_reason")
            text = "".join(
                b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
            )
            if stop == "refusal":
                return Completion(text, elapsed, None, stop_reason="refusal")
            return Completion(text, elapsed, stop_reason=stop)
        except (httpx.HTTPError, ValueError) as e:
            return Completion("", (time.perf_counter() - start) * 1000, f"{type(e).__name__}: {e}")
