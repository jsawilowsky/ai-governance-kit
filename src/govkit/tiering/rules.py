"""Declarative tiering rules.

Tier scale (cybersecurity-style, ascending): Tier 1 Low, Tier 2 Moderate, Tier 3 High,
Tier 4 Critical. Each rule sets a *minimum* tier. A use case's tier is the highest minimum
set by any rule that fires, and every fired rule is reported with the answers that made it
fire. There is no weighting or scoring: a reader can check any result by hand.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

TIER_LABELS = {1: "Low", 2: "Moderate", 3: "High", 4: "Critical"}

TIER_EXPECTATIONS = {
    1: "Register entry and named owner. Annual review.",
    2: "Owner sign-off, basic evals before launch, usage logging. Review every 6 months.",
    3: "Risk committee approval, linked controls and eval suite, human-oversight design, "
    "model-upgrade gate. Quarterly review.",
    4: "Board-visible. Everything in Tier 3, plus independent validation, incident playbook, "
    "kill switch and named accountable executive. Quarterly review minimum.",
}


def tier_name(tier: int) -> str:
    return f"Tier {tier} ({TIER_LABELS[tier]})"


@dataclass(frozen=True)
class Cond:
    """A single test against one questionnaire answer."""

    key: str
    op: str  # eq | in | gte | true | false | nonempty
    value: Any = None

    def test(self, answers: dict[str, Any]) -> bool:
        actual = answers.get(self.key)
        match self.op:
            case "eq":
                return actual == self.value
            case "in":
                return actual in self.value
            case "gte":
                return actual is not None and actual >= self.value
            case "true":
                return actual is True
            case "false":
                return actual is False
            case "nonempty":
                return bool(actual)
        raise ValueError(f"unknown operator {self.op!r}")

    def describe(self, answers: dict[str, Any]) -> str:
        actual = answers.get(self.key)
        if isinstance(actual, list):
            actual = ", ".join(actual) if actual else "none"
        if isinstance(actual, bool):
            actual = "yes" if actual else "no"
        return f"{self.key} = {actual}"

    def spec(self) -> str:
        match self.op:
            case "eq":
                return f"{self.key} is {self.value}"
            case "in":
                return f"{self.key} is one of {', '.join(self.value)}"
            case "gte":
                return f"{self.key} ≥ {self.value}"
            case "true":
                return f"{self.key} is yes"
            case "false":
                return f"{self.key} is no"
            case "nonempty":
                return f"{self.key} is not none"
        return f"{self.key} {self.op} {self.value}"


@dataclass(frozen=True)
class Rule:
    id: str
    min_tier: int
    title: str
    rationale: str
    when: tuple[Cond, ...]

    def fires(self, answers: dict[str, Any]) -> bool:
        return all(c.test(answers) for c in self.when)


HUMAN_NOT_IN_LOOP = ("human_monitors", "autonomous")
SENSITIVE_DATA = ("confidential", "restricted")
EXTERNAL = ("external", "mixed")

RULES: tuple[Rule, ...] = (
    # ---- Tier 4: Critical -------------------------------------------------------------
    Rule(
        "R401",
        4,
        "Consequential decisions without a human approving each one",
        "Errors reach customers, counterparties or the balance sheet before anyone can stop them.",
        (
            Cond("decision_impact", "eq", "consequential"),
            Cond("autonomy_level", "in", HUMAN_NOT_IN_LOOP),
        ),
    ),
    Rule(
        "R402",
        4,
        "Consequential decisions about individuals' access to credit, insurance, "
        "employment or essential services",
        "Closest to the EU AI Act Annex III high-risk areas; discrimination and consumer-duty "
        "exposure.",
        (Cond("access_areas", "nonempty"), Cond("decision_impact", "eq", "consequential")),
    ),
    Rule(
        "R403",
        4,
        "Agent that can act in other systems while holding restricted data",
        "Prompt injection or a planning error can move restricted data or money with no "
        "natural checkpoint.",
        (
            Cond("can_take_external_actions", "true"),
            Cond("data_classification", "eq", "restricted"),
            Cond("autonomy_level", "in", HUMAN_NOT_IN_LOOP),
        ),
    ),
    Rule(
        "R404",
        4,
        "Biometric identification or categorisation of people",
        "Some biometric uses are prohibited or high-risk under the EU AI Act and heavily "
        "regulated elsewhere.",
        (Cond("uses_biometrics", "true"),),
    ),
    # ---- Tier 3: High -----------------------------------------------------------------
    Rule(
        "R301",
        3,
        "Assists decisions about individuals' access to credit, insurance, employment "
        "or essential services",
        "Even advisory outputs shape outcomes for individuals; bias and explainability matter.",
        (Cond("access_areas", "nonempty"), Cond("decision_impact", "eq", "assistive")),
    ),
    Rule(
        "R302",
        3,
        "Consequential decisions with a human approving",
        "Human approval mitigates but does not remove automation bias at volume.",
        (
            Cond("decision_impact", "eq", "consequential"),
            Cond("autonomy_level", "in", ("human_decides", "human_approves")),
        ),
    ),
    Rule(
        "R303",
        3,
        "Takes actions in other systems with no per-action approval",
        "Tool-using agents fail in new ways: loops, wrong recipients, runaway cost.",
        (
            Cond("can_take_external_actions", "true"),
            Cond("autonomy_level", "in", HUMAN_NOT_IN_LOOP),
        ),
    ),
    Rule(
        "R304",
        3,
        "External users exposed to confidential or restricted data",
        "Cross-customer disclosure and data-leak risk sit directly with clients.",
        (Cond("audience", "in", EXTERNAL), Cond("data_classification", "in", SENSITIVE_DATA)),
    ),
    Rule(
        "R305",
        3,
        "Processes restricted data",
        "Client PII, account data, MNPI or privileged material.",
        (Cond("data_classification", "eq", "restricted"),),
    ),
    Rule(
        "R306",
        3,
        "Irreversible effects from decision-relevant outputs",
        "When mistakes cannot be unwound, prevention has to carry the full load.",
        (
            Cond("outputs_reversible", "false"),
            Cond("decision_impact", "in", ("assistive", "consequential")),
        ),
    ),
    Rule(
        "R307",
        3,
        "Used in a regulated activity to support decisions",
        "Existing regulatory obligations (suitability, model risk, record-keeping) attach.",
        (
            Cond("regulated_activity", "true"),
            Cond("decision_impact", "in", ("assistive", "consequential")),
        ),
    ),
    # ---- Tier 2: Moderate -------------------------------------------------------------
    Rule(
        "R201",
        2,
        "Processes confidential data",
        "Leakage via prompts, logs or vendor retention.",
        (Cond("data_classification", "eq", "confidential"),),
    ),
    Rule(
        "R202",
        2,
        "External or mixed audience",
        "Outputs reach people outside the firm; reputational exposure.",
        (Cond("audience", "in", EXTERNAL),),
    ),
    Rule(
        "R203",
        2,
        "Public may not know they are dealing with AI",
        "Transparency obligations (EU AI Act Art. 50) and conduct risk.",
        (Cond("interacts_with_public_unlabelled", "true"),),
    ),
    Rule(
        "R204",
        2,
        "Generates synthetic media of people",
        "Deepfake labelling obligations and impersonation misuse.",
        (Cond("generates_synthetic_media", "true"),),
    ),
    Rule(
        "R205",
        2,
        "Agentic deployment",
        "Multi-step planning and tool use widen the failure surface, even when supervised.",
        (Cond("deployment_type", "eq", "agent"),),
    ),
    Rule(
        "R206",
        2,
        "Large user population (1,000+)",
        "Small error rates become many incidents at scale.",
        (Cond("user_count", "gte", 1000),),
    ),
    Rule(
        "R207",
        2,
        "Assistive outputs acted on without per-item human review",
        "Monitoring after the fact catches patterns, not individual errors.",
        (
            Cond("decision_impact", "eq", "assistive"),
            Cond("autonomy_level", "in", HUMAN_NOT_IN_LOOP),
        ),
    ),
)

RULES_BY_ID = {r.id: r for r in RULES}
