"""Pydantic models for the AI use-case register."""

from __future__ import annotations

from datetime import date, timedelta
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DeploymentType(StrEnum):
    ASSISTANT = "assistant"
    RAG = "rag"
    AGENT = "agent"
    EMBEDDED_VENDOR_FEATURE = "embedded_vendor_feature"


class DataClassification(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class Audience(StrEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"
    MIXED = "mixed"


class DecisionImpact(StrEnum):
    INFORMATIONAL = "informational"
    ASSISTIVE = "assistive"
    CONSEQUENTIAL = "consequential"


class AutonomyLevel(StrEnum):
    HUMAN_DECIDES = "human_decides"
    HUMAN_APPROVES = "human_approves"
    HUMAN_MONITORS = "human_monitors"
    AUTONOMOUS = "autonomous"


class Status(StrEnum):
    PROPOSED = "proposed"
    PILOT = "pilot"
    PRODUCTION = "production"
    RETIRED = "retired"


class AccessArea(StrEnum):
    """Areas where an AI output can affect an individual's access to something important."""

    CREDIT = "credit"
    INSURANCE = "insurance"
    EMPLOYMENT = "employment"
    ESSENTIAL_SERVICES = "essential_services"
    NONE = "none"


class UserPopulation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audience: Audience
    count: int = Field(ge=0, description="Approximate number of people using or exposed to it")


class RiskProfile(BaseModel):
    """Questionnaire answers that are not already captured by core register fields."""

    model_config = ConfigDict(extra="forbid")

    affects_individuals_access_to: list[AccessArea] = Field(
        default_factory=lambda: [AccessArea.NONE]
    )
    can_take_external_actions: bool = False
    interacts_with_public_unlabelled: bool = False
    generates_synthetic_media: bool = False
    outputs_reversible: bool = True
    regulated_activity: bool = False
    uses_biometrics: bool = False

    @field_validator("affects_individuals_access_to")
    @classmethod
    def _none_is_exclusive(cls, v: list[AccessArea]) -> list[AccessArea]:
        if not v:
            return [AccessArea.NONE]
        if AccessArea.NONE in v and len(v) > 1:
            raise ValueError("'none' cannot be combined with other access areas")
        return v

    @property
    def access_areas(self) -> list[AccessArea]:
        return [a for a in self.affects_individuals_access_to if a != AccessArea.NONE]


class TierOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tier: int = Field(ge=1, le=4)
    justification: str = Field(min_length=10)
    approved_by: str = Field(min_length=2)


class UseCase(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=False)

    id: str = Field(pattern=r"^UC-\d{3,}$")
    name: str = Field(min_length=3)
    description: str = ""
    business_owner: str | None = None
    technical_owner: str | None = None
    business_unit: str
    vendor: str
    model: str
    deployment_type: DeploymentType
    data_classification: DataClassification
    user_population: UserPopulation
    decision_impact: DecisionImpact
    autonomy_level: AutonomyLevel
    status: Status
    last_review_date: date | None = None
    review_cadence_days: int | None = Field(default=None, ge=7, le=730)
    linked_controls: list[str] = Field(default_factory=list)
    linked_eval_suites: list[str] = Field(default_factory=list)
    risk_profile: RiskProfile = Field(default_factory=RiskProfile)
    tier_override: TierOverride | None = None
    notes: str = ""

    @field_validator("business_owner", "technical_owner", mode="before")
    @classmethod
    def _blank_is_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @model_validator(mode="after")
    def _cross_field(self) -> UseCase:
        live = self.status in (Status.PILOT, Status.PRODUCTION)
        if live and self.review_cadence_days is None:
            raise ValueError(
                f"{self.id}: review_cadence_days is required for pilot and production use cases"
            )
        return self

    def next_review_due(self) -> date | None:
        if self.last_review_date is None or self.review_cadence_days is None:
            return None
        return self.last_review_date + timedelta(days=self.review_cadence_days)


class Register(BaseModel):
    model_config = ConfigDict(extra="forbid")

    firm: str
    as_of: date
    use_cases: list[UseCase]

    @model_validator(mode="after")
    def _unique_ids(self) -> Register:
        seen: set[str] = set()
        dupes = []
        for uc in self.use_cases:
            if uc.id in seen:
                dupes.append(uc.id)
            seen.add(uc.id)
        if dupes:
            raise ValueError(f"duplicate use-case ids: {', '.join(sorted(set(dupes)))}")
        return self

    def get(self, uc_id: str) -> UseCase | None:
        return next((u for u in self.use_cases if u.id == uc_id), None)
