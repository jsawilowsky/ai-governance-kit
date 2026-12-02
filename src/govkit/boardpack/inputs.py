"""Optional inputs to the board pack: controls assessment, ROI/spend audit, incident log, decisions.

Every input is optional. Models ignore unknown fields so companion tools can add data
without breaking the pack. Schemas are documented in docs/input-schemas.md and exported
as JSON Schema to docs/schemas/.
"""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

Severity = Literal["critical", "high", "medium", "low"]


class InputError(Exception):
    pass


class _Lenient(BaseModel):
    model_config = ConfigDict(extra="ignore")


# ---------------------------------------------------------------- controls assessment
class ControlFinding(_Lenient):
    id: str
    title: str
    severity: Severity
    status: Literal["open", "remediating", "accepted", "closed"]
    use_case_ids: list[str] = Field(default_factory=list)
    owner: str | None = None
    due_date: date | None = None

    @property
    def is_open(self) -> bool:
        return self.status in ("open", "remediating")


class ControlCoverage(_Lenient):
    implemented: int = 0
    partial: int = 0
    missing: int = 0

    @property
    def total(self) -> int:
        return self.implemented + self.partial + self.missing


class ControlsSummary(_Lenient):
    schema_version: str = "1.0"
    source: str | None = None
    assessed_at: date
    framework: str | None = None
    scope: str | None = None
    control_coverage: ControlCoverage | None = None
    findings: list[ControlFinding] = Field(default_factory=list)


# ---------------------------------------------------------------- ROI / spend audit
class UseCaseSpend(_Lenient):
    use_case_id: str
    spend: float
    value_estimate: float | None = None
    utilisation_pct: float | None = None


class WasteItem(_Lenient):
    description: str
    annualised_amount: float
    use_case_ids: list[str] = Field(default_factory=list)
    recommendation: str | None = None


class ROISummary(_Lenient):
    schema_version: str = "1.0"
    source: str | None = None
    period: str
    currency: str = "USD"
    total_spend: float
    by_use_case: list[UseCaseSpend] = Field(default_factory=list)
    unattributed_spend: float | None = None
    identified_waste: list[WasteItem] = Field(default_factory=list)

    @property
    def total_waste(self) -> float:
        return sum(w.annualised_amount for w in self.identified_waste)


# ---------------------------------------------------------------- incidents
class Incident(_Lenient):
    id: str
    date: date
    use_case_id: str | None = None
    severity: Severity
    category: str = ""
    summary: str
    status: Literal["open", "investigating", "contained", "closed"] = "open"
    regulator_notified: Literal["yes", "no", "pending"] = "no"
    lessons_learned: str = ""

    @field_validator("use_case_id", mode="before")
    @classmethod
    def _blank(cls, v: object) -> object:
        return v or None

    @field_validator("severity", "status", "regulator_notified", mode="before")
    @classmethod
    def _lower(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v


# ---------------------------------------------------------------- manual decisions
class BoardDecision(_Lenient):
    title: str
    rationale: str
    options: list[str] = Field(default_factory=list)
    recommendation: str | None = None
    use_case_ids: list[str] = Field(default_factory=list)
    source: str = "management"


class DecisionsFile(_Lenient):
    decisions: list[BoardDecision] = Field(default_factory=list)


# ---------------------------------------------------------------- loaders
def _read_json(path: Path) -> object:
    if not path.exists():
        raise InputError(f"file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise InputError(f"{path}: invalid JSON: {e}") from e


def _validate(model: type[BaseModel], data: object, path: Path):
    try:
        return model.model_validate(data)
    except ValidationError as e:
        msgs = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        raise InputError(f"{path}: {msgs}") from e


def load_controls(path: str | Path | None) -> ControlsSummary | None:
    if path is None:
        return None
    path = Path(path)
    return _validate(ControlsSummary, _read_json(path), path)


def load_roi(path: str | Path | None) -> ROISummary | None:
    if path is None:
        return None
    path = Path(path)
    return _validate(ROISummary, _read_json(path), path)


def load_incidents(path: str | Path | None) -> list[Incident] | None:
    if path is None:
        return None
    path = Path(path)
    if not path.exists():
        raise InputError(f"file not found: {path}")
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for i, row in enumerate(rows, start=2):
        try:
            out.append(Incident.model_validate({k.strip(): v for k, v in row.items() if k}))
        except ValidationError as e:
            msgs = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
            raise InputError(f"{path} line {i}: {msgs}") from e
    return sorted(out, key=lambda x: x.date, reverse=True)


def load_decisions(path: str | Path | None) -> list[BoardDecision]:
    if path is None:
        return []
    path = Path(path)
    if not path.exists():
        raise InputError(f"file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return _validate(DecisionsFile, data, path).decisions
