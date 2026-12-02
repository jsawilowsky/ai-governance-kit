"""Load and save registers as YAML (primary) or CSV (flat, ';'-separated lists)."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .models import Register, UseCase


class RegisterError(Exception):
    """Raised when a register file cannot be parsed or validated. Message is human-readable."""


LIST_FIELDS = {
    "linked_controls",
    "linked_eval_suites",
    "risk_profile.affects_individuals_access_to",
}
BOOL_FIELDS = {
    "risk_profile.can_take_external_actions",
    "risk_profile.interacts_with_public_unlabelled",
    "risk_profile.generates_synthetic_media",
    "risk_profile.outputs_reversible",
    "risk_profile.regulated_activity",
    "risk_profile.uses_biometrics",
}
CSV_COLUMNS = [
    "id",
    "name",
    "description",
    "business_owner",
    "technical_owner",
    "business_unit",
    "vendor",
    "model",
    "deployment_type",
    "data_classification",
    "user_population.audience",
    "user_population.count",
    "decision_impact",
    "autonomy_level",
    "status",
    "last_review_date",
    "review_cadence_days",
    "linked_controls",
    "linked_eval_suites",
    "risk_profile.affects_individuals_access_to",
    "risk_profile.can_take_external_actions",
    "risk_profile.interacts_with_public_unlabelled",
    "risk_profile.generates_synthetic_media",
    "risk_profile.outputs_reversible",
    "risk_profile.regulated_activity",
    "risk_profile.uses_biometrics",
    "notes",
]


def _with_ids(exc: ValidationError, data: dict[str, Any], source: str) -> str:
    """Replace use_cases.<n> with the use-case id so errors point at something a human recognises."""
    ucs = data.get("use_cases") or []
    lines = [f"{source}: {exc.error_count()} validation error(s)"]
    for err in exc.errors():
        loc = list(err["loc"])
        if len(loc) >= 2 and loc[0] == "use_cases" and isinstance(loc[1], int):
            idx = loc[1]
            uc_id = (
                ucs[idx].get("id", f"#{idx + 1}")
                if idx < len(ucs) and isinstance(ucs[idx], dict)
                else f"#{idx + 1}"
            )
            loc = [f"{uc_id}", *loc[2:]]
        lines.append(f"  - {'.'.join(str(p) for p in loc)}: {err['msg']}")
    return "\n".join(lines)


def load_register(path: str | Path) -> Register:
    path = Path(path)
    if not path.exists():
        raise RegisterError(f"register file not found: {path}")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            raise RegisterError(f"{path}: invalid YAML: {e}") from e
    elif suffix == ".csv":
        data = _csv_to_dict(path)
    else:
        raise RegisterError(f"{path}: unsupported register format (use .yaml, .yml or .csv)")
    if not isinstance(data, dict):
        raise RegisterError(f"{path}: expected a mapping with firm, as_of and use_cases")
    try:
        return Register.model_validate(data)
    except ValidationError as e:
        raise RegisterError(_with_ids(e, data, str(path))) from e


def _csv_to_dict(path: Path) -> dict[str, Any]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    use_cases = []
    for row in rows:
        uc: dict[str, Any] = {}
        for key, raw in row.items():
            if key is None:
                continue
            key = key.strip()
            value: Any = (raw or "").strip()
            if key in LIST_FIELDS:
                value = [v.strip() for v in value.split(";") if v.strip()]
            elif key in BOOL_FIELDS:
                if value == "":
                    continue
                value = value.lower() in {"true", "yes", "y", "1"}
            elif value == "":
                value = None
            _set_dotted(uc, key, value)
        use_cases.append(uc)
    firm = "Unnamed firm"
    as_of = date.today().isoformat()
    meta = path.with_suffix(".meta.yaml")
    if meta.exists():
        m = yaml.safe_load(meta.read_text(encoding="utf-8")) or {}
        firm = m.get("firm", firm)
        as_of = str(m.get("as_of", as_of))
    return {"firm": firm, "as_of": as_of, "use_cases": use_cases}


def _set_dotted(target: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    for p in parts[:-1]:
        target = target.setdefault(p, {})
    if value is not None:
        target[parts[-1]] = value


def register_to_dict(register: Register) -> dict[str, Any]:
    return register.model_dump(mode="json", exclude_none=True)


def save_register(register: Register, path: str | Path) -> None:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        _save_csv(register, path)
        return
    text = yaml.safe_dump(
        register_to_dict(register), sort_keys=False, allow_unicode=True, width=100
    )
    path.write_text(text, encoding="utf-8")


def _save_csv(register: Register, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for uc in register.use_cases:
            writer.writerow(_flatten(uc))
    meta = path.with_suffix(".meta.yaml")
    meta.write_text(
        yaml.safe_dump({"firm": register.firm, "as_of": register.as_of.isoformat()}),
        encoding="utf-8",
    )


def _flatten(uc: UseCase) -> dict[str, str]:
    d = uc.model_dump(mode="json")
    out: dict[str, str] = {}
    for col in CSV_COLUMNS:
        cur: Any = d
        for p in col.split("."):
            cur = cur.get(p) if isinstance(cur, dict) else None
        if isinstance(cur, list):
            out[col] = ";".join(str(x) for x in cur)
        elif isinstance(cur, bool):
            out[col] = "true" if cur else "false"
        elif cur is None:
            out[col] = ""
        else:
            out[col] = str(cur)
    return out
