"""Backend for any OpenAI-compatible chat-completions endpoint (OpenAI, Azure-style gateways,
vLLM, Ollama, LiteLLM and similar).

Configuration comes from environment variables so keys never live in config files:
  OPENAI_API_KEY   bearer token (optional for local servers)
  OPENAI_BASE_URL  defaults to https://api.openai.com/v1
"""

from __future__ import annotations

import os
import time

import httpx

from .base import Completion


class OpenAICompatBackend:
    name = "openai_compat"

    def __init__(
        self,
        model: str,
        base_url: str | None = None,
        api_key_env: str = "OPENAI_API_KEY",
        timeout: float = 120.0,
        max_tokens: int = 4096,
        temperature: float | None = 0.0,
    ):
        self.model = model
        self.base_url = (
            base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.api_key = os.environ.get(api_key_env, "")
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature

    def complete(self, prompt: str, system: str | None, case_id: str) -> Completion:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body: dict = {"model": self.model, "messages": messages, "max_tokens": self.max_tokens}
        if self.temperature is not None:
            body["temperature"] = self.temperature
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        start = time.perf_counter()
        try:
            r = httpx.post(
                f"{self.base_url}/chat/completions",
                json=body,
                headers=headers,
                timeout=self.timeout,
            )
            elapsed = (time.perf_counter() - start) * 1000
            if r.status_code != 200:
                return Completion("", elapsed, f"HTTP {r.status_code}: {r.text[:200]}")
            data = r.json()
            choice = data["choices"][0]
            return Completion(
                choice["message"].get("content") or "",
                elapsed,
                stop_reason=choice.get("finish_reason"),
            )
        except (httpx.HTTPError, KeyError, ValueError) as e:
            return Completion("", (time.perf_counter() - start) * 1000, f"{type(e).__name__}: {e}")
