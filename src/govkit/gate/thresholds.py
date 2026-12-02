"""Gate policy and per-tag threshold evaluation.

Scores are pass rates in points (0-100): the share of a tag's cases where every scorer
passed. A threshold can cap the drop from baseline (``max_drop_points``), set a floor
for the candidate (``min_score``), or both. Tag-specific settings override the default.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, ValidationError


class TagThreshold(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_drop_points: float | None = Field(default=None, ge=0)
    min_score: float | None = Field(default=None, ge=0, le=100)


class Thresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default: TagThreshold = Field(default_factory=lambda: TagThreshold(max_drop_points=3.0))
    tags: dict[str, TagThreshold] = Field(default_factory=dict)
    overall: TagThreshold | None = None

    def for_tag(self, tag: str) -> TagThreshold:
        specific = self.tags.get(tag)
        if specific is None:
            return self.default
        return TagThreshold(
            max_drop_points=specific.max_drop_points
            if specific.max_drop_points is not None
            else self.default.max_drop_points,
            min_score=specific.min_score
            if specific.min_score is not None
            else self.default.min_score,
        )


class JudgeConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = False
    backend: str = "anthropic"
    model: str | None = None


class GatePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "model-upgrade-gate"
    baseline: dict[str, Any]
    candidate: dict[str, Any]
    mock_responses: str | None = None
    thresholds: Thresholds = Field(default_factory=Thresholds)
    llm_judge: JudgeConfig = Field(default_factory=JudgeConfig)
    max_workers: int = Field(default=4, ge=1, le=64)
    fail_on_backend_errors: bool = True

    _source_dir: Path | None = PrivateAttr(default=None)

    def resolve(self, relative: str | None) -> Path | None:
        if relative is None:
            return None
        p = Path(relative)
        if not p.is_absolute() and self._source_dir is not None:
            p = self._source_dir / p
        return p


class PolicyError(Exception):
    pass


def load_policy(path: str | Path) -> GatePolicy:
    path = Path(path)
    if not path.exists():
        raise PolicyError(f"gate policy not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise PolicyError(f"{path}: invalid YAML: {e}") from e
    try:
        policy = GatePolicy.model_validate(data)
    except ValidationError as e:
        msgs = "\n".join(f"  - {'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        raise PolicyError(f"{path}:\n{msgs}") from e
    policy._source_dir = path.parent
    return policy


@dataclass
class TagVerdict:
    tag: str
    n_cases: int
    baseline: float
    candidate: float
    threshold: TagThreshold
    passed: bool
    reasons: list[str]

    @property
    def delta(self) -> float:
        return self.candidate - self.baseline

    def rule_text(self) -> str:
        parts = []
        if self.threshold.max_drop_points is not None:
            parts.append(
                "no drop"
                if self.threshold.max_drop_points == 0
                else f"drop ≤ {self.threshold.max_drop_points:g} pts"
            )
        if self.threshold.min_score is not None:
            parts.append(f"score ≥ {self.threshold.min_score:g}")
        return ", ".join(parts) or "no threshold"


def evaluate_threshold(
    tag: str, n: int, baseline: float, candidate: float, th: TagThreshold
) -> TagVerdict:
    reasons = []
    drop = baseline - candidate
    if th.max_drop_points is not None and drop > th.max_drop_points + 1e-9:
        reasons.append(f"dropped {drop:.1f} pts (limit {th.max_drop_points:g})")
    if th.min_score is not None and candidate < th.min_score - 1e-9:
        reasons.append(f"scored {candidate:.1f} (minimum {th.min_score:g})")
    return TagVerdict(tag, n, baseline, candidate, th, not reasons, reasons)
