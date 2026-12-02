"""Model backends and the factory that builds them from gate-policy config."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .anthropic import AnthropicBackend
from .base import Backend, BackendError, Completion
from .mock import MockBackend
from .openai_compat import OpenAICompatBackend

__all__ = [
    "AnthropicBackend",
    "Backend",
    "BackendError",
    "Completion",
    "MockBackend",
    "OpenAICompatBackend",
    "make_backend",
]


def make_backend(
    cfg: dict[str, Any],
    *,
    mock_responses: str | Path | None = None,
    references: dict[str, str] | None = None,
) -> Backend:
    kind = cfg.get("backend", "mock")
    model = cfg.get("model")
    opts = {k: v for k, v in cfg.items() if k not in ("backend", "model")}
    if kind == "mock":
        return MockBackend.from_file(model or "mock-v1", mock_responses, references)
    if kind in ("openai", "openai_compat"):
        if not model:
            raise BackendError("openai_compat backend needs a model")
        return OpenAICompatBackend(model, **opts)
    if kind == "anthropic":
        return AnthropicBackend(model, **opts)
    raise BackendError(f"unknown backend {kind!r} (use mock, openai_compat or anthropic)")
