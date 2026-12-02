"""Deterministic mock backend for CI and demos.

It replays canned outputs from a YAML file keyed by model name and case id. A case with no
canned output for the model falls back to the model's ``default`` entry, then to the case's
``reference`` answer. Same inputs always give the same outputs; no network, no keys.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from .base import BackendError, Completion


class MockBackend:
    name = "mock"

    def __init__(
        self,
        model: str,
        responses: dict[str, str] | None = None,
        references: dict[str, str] | None = None,
    ):
        self.model = model
        self.responses = responses or {}
        self.references = references or {}

    @classmethod
    def from_file(
        cls, model: str, path: str | Path | None, references: dict[str, str] | None = None
    ) -> MockBackend:
        responses: dict[str, str] = {}
        if path is not None:
            path = Path(path)
            if not path.exists():
                raise BackendError(f"mock responses file not found: {path}")
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            models = data.get("models", {})
            if model not in models:
                raise BackendError(
                    f"mock model {model!r} not in {path} (available: {', '.join(models) or 'none'})"
                )
            responses = {str(k): str(v) for k, v in (models[model] or {}).items()}
        return cls(model, responses, references)

    def complete(self, prompt: str, system: str | None, case_id: str) -> Completion:
        if case_id in self.responses:
            text = self.responses[case_id]
        elif case_id in self.references:
            text = self.references[case_id]
        elif "default" in self.responses:
            text = self.responses["default"]
        else:
            text = ""
        return Completion(text=text.strip(), latency_ms=0.0, stop_reason="end_turn")
