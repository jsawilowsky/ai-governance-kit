"""Golden-set schema: the cases a model must keep getting right."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

ScorerType = Literal["exact", "contains", "regex", "json_schema", "numeric", "llm_judge"]


class ScorerSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: ScorerType
    # exact / contains
    value: str | None = None
    values: list[str] | None = None
    mode: Literal["any", "all"] = "all"
    negate: bool = False
    case_sensitive: bool = False
    # regex
    pattern: str | None = None
    must_match: bool = True
    # json_schema
    json_schema: dict[str, Any] | None = Field(default=None, alias="schema")
    # numeric
    expected: float | None = None
    tolerance: float = 0.0
    relative: bool = False
    json_path: str | None = None  # dotted path if the output is JSON, else first number in text
    # llm_judge
    rubric: str | None = None
    pass_threshold: float = 0.7

    @model_validator(mode="after")
    def _required(self) -> ScorerSpec:
        need = {
            "exact": self.value is not None,
            "contains": self.value is not None or bool(self.values),
            "regex": self.pattern is not None,
            "json_schema": self.json_schema is not None,
            "numeric": self.expected is not None,
            "llm_judge": bool(self.rubric),
        }
        if not need[self.type]:
            field = {
                "exact": "value",
                "contains": "value or values",
                "regex": "pattern",
                "json_schema": "schema",
                "numeric": "expected",
                "llm_judge": "rubric",
            }
            raise ValueError(f"{self.type} scorer requires '{field[self.type]}'")
        return self

    def describe(self) -> str:
        neg = "not " if self.negate else ""
        match self.type:
            case "exact":
                return f"exact match {self.value!r}"
            case "contains":
                vals = self.values or [self.value]
                return f"{neg}contains {self.mode} of {vals}"
            case "regex":
                return f"{'matches' if self.must_match else 'does not match'} /{self.pattern}/"
            case "json_schema":
                return "valid JSON matching schema"
            case "numeric":
                tol = f"±{self.tolerance * 100:g}%" if self.relative else f"±{self.tolerance:g}"
                return f"number {self.expected:g} {tol}" + (
                    f" at {self.json_path}" if self.json_path else ""
                )
            case "llm_judge":
                return f"LLM judge ≥ {self.pass_threshold:g}"
        return self.type


class GoldenCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    input: str
    system: str | None = None
    tags: list[str] = Field(min_length=1)
    scorers: list[ScorerSpec] = Field(min_length=1)
    reference: str | None = Field(
        default=None, description="An ideal answer, for reviewers and the judge. Optional."
    )
    notes: str = ""


class GoldenSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str = ""
    system: str | None = Field(default=None, description="Default system prompt for all cases")
    cases: list[GoldenCase] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> GoldenSet:
        ids = [c.id for c in self.cases]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise ValueError(f"duplicate case ids: {sorted(dupes)}")
        return self

    @property
    def tags(self) -> list[str]:
        return sorted({t for c in self.cases for t in c.tags})


class GoldenSetError(Exception):
    pass


def load_golden(path: str | Path) -> GoldenSet:
    path = Path(path)
    if not path.exists():
        raise GoldenSetError(f"golden set not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise GoldenSetError(f"{path}: invalid YAML: {e}") from e
    try:
        return GoldenSet.model_validate(data)
    except ValidationError as e:
        msgs = "\n".join(f"  - {'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        raise GoldenSetError(f"{path}:\n{msgs}") from e
