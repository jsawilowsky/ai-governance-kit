"""Evaluate the tiering rules against a use case."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..register.models import UseCase
from .frameworks import EUAIActIndication, NISTIndication, eu_ai_act, nist_ai_rmf
from .questionnaire import answers_from_use_case
from .rules import RULES, TIER_EXPECTATIONS, Rule, tier_name


@dataclass
class FiredRule:
    rule: Rule
    drivers: list[str]


@dataclass
class TierResult:
    use_case_id: str
    computed_tier: int
    effective_tier: int
    fired: list[FiredRule]
    eu_ai_act: EUAIActIndication
    nist: NISTIndication
    override_note: str | None = None
    answers: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return tier_name(self.effective_tier)

    @property
    def expectations(self) -> str:
        return TIER_EXPECTATIONS[self.effective_tier]

    @property
    def deciding_rules(self) -> list[FiredRule]:
        """The fired rules that set the computed tier (the ones that actually drove it)."""
        return [f for f in self.fired if f.rule.min_tier == self.computed_tier]

    def explain(self) -> str:
        if not self.deciding_rules:
            return "No escalation rule fired; baseline Tier 1."
        parts = []
        for f in self.deciding_rules:
            parts.append(f"{f.rule.id} {f.rule.title} [{'; '.join(f.drivers)}]")
        return " | ".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.use_case_id,
            "tier": self.effective_tier,
            "tier_label": self.label,
            "computed_tier": self.computed_tier,
            "override": self.override_note,
            "fired_rules": [
                {
                    "id": f.rule.id,
                    "min_tier": f.rule.min_tier,
                    "title": f.rule.title,
                    "drivers": f.drivers,
                }
                for f in self.fired
            ],
            "eu_ai_act": {
                "category": self.eu_ai_act.category,
                "references": self.eu_ai_act.references,
                "notes": self.eu_ai_act.notes,
            },
            "nist_ai_rmf": {
                "functions": self.nist.functions,
                "subcategories": self.nist.subcategories,
            },
        }


def evaluate_answers(answers: dict[str, Any], use_case_id: str = "(intake)") -> TierResult:
    fired: list[FiredRule] = []
    for rule in RULES:
        if rule.fires(answers):
            fired.append(FiredRule(rule, [c.describe(answers) for c in rule.when]))
    computed = max((f.rule.min_tier for f in fired), default=1)
    fired.sort(key=lambda f: (-f.rule.min_tier, f.rule.id))
    return TierResult(
        use_case_id=use_case_id,
        computed_tier=computed,
        effective_tier=computed,
        fired=fired,
        eu_ai_act=eu_ai_act(answers),
        nist=nist_ai_rmf(answers, computed),
        answers=answers,
    )


def tier_use_case(uc: UseCase) -> TierResult:
    result = evaluate_answers(answers_from_use_case(uc), uc.id)
    if uc.tier_override is not None:
        o = uc.tier_override
        result.effective_tier = o.tier
        direction = "raised" if o.tier > result.computed_tier else "lowered"
        if o.tier == result.computed_tier:
            direction = "confirmed"
        result.override_note = (
            f"Tier {direction} from {result.computed_tier} to {o.tier} by {o.approved_by}: "
            f"{o.justification}"
        )
    return result
