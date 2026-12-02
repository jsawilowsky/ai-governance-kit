"""Export JSON Schemas generated from the pydantic models (single source of truth)."""

from __future__ import annotations

import json
from pathlib import Path

from .boardpack.inputs import ControlsSummary, DecisionsFile, Incident, ROISummary
from .gate.golden import GoldenSet
from .gate.thresholds import GatePolicy
from .register.models import Register

SCHEMAS = {
    "register.schema.json": Register,
    "controls_summary.schema.json": ControlsSummary,
    "roi_summary.schema.json": ROISummary,
    "incident_row.schema.json": Incident,
    "decisions.schema.json": DecisionsFile,
    "golden_set.schema.json": GoldenSet,
    "gate_policy.schema.json": GatePolicy,
}


def export_schemas(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, model in SCHEMAS.items():
        p = out / name
        schema = model.model_json_schema(by_alias=True)
        p.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
        paths.append(p)
    return paths
