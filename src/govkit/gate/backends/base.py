"""Backend interface. A backend turns a prompt into a completion; nothing else."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Completion:
    text: str
    latency_ms: float = 0.0
    error: str | None = None
    stop_reason: str | None = None


class Backend(Protocol):
    name: str
    model: str

    def complete(self, prompt: str, system: str | None, case_id: str) -> Completion: ...


class BackendError(Exception):
    pass
