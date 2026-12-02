"""The risk-tiering questionnaire.

One definition drives the interactive intake CLI, the rule engine's answer set and the
methodology docs, so the questions a business owner answers are exactly the inputs the
rules read. Every answer key here is a key the rules in ``rules.py`` may reference.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..register.models import UseCase


@dataclass(frozen=True)
class Question:
    key: str
    prompt: str
    kind: str  # "choice" | "multi" | "bool" | "int"
    options: tuple[str, ...] = ()
    help: str = ""
    register_field: str = ""  # dotted path in UseCase the answer is stored in
    option_help: dict[str, str] = field(default_factory=dict)


QUESTIONS: tuple[Question, ...] = (
    Question(
        key="deployment_type",
        prompt="How is the AI deployed?",
        kind="choice",
        options=("assistant", "rag", "agent", "embedded_vendor_feature"),
        register_field="deployment_type",
        option_help={
            "assistant": "chat or drafting assistant; a person reads every output",
            "rag": "answers grounded in a document corpus (retrieval-augmented)",
            "agent": "can plan and call tools or systems across multiple steps",
            "embedded_vendor_feature": "AI switched on inside a SaaS product you already use",
        },
    ),
    Question(
        key="data_classification",
        prompt="What is the most sensitive data the system can see or produce?",
        kind="choice",
        options=("public", "internal", "confidential", "restricted"),
        register_field="data_classification",
        help="Restricted = client PII, account data, MNPI, privileged legal material.",
    ),
    Question(
        key="audience",
        prompt="Who uses it, or receives its outputs directly?",
        kind="choice",
        options=("internal", "external", "mixed"),
        register_field="user_population.audience",
    ),
    Question(
        key="user_count",
        prompt="Roughly how many people use it or receive its outputs?",
        kind="int",
        register_field="user_population.count",
    ),
    Question(
        key="decision_impact",
        prompt="What role do its outputs play in decisions?",
        kind="choice",
        options=("informational", "assistive", "consequential"),
        register_field="decision_impact",
        option_help={
            "informational": "background information; no decision rests on it",
            "assistive": "a person uses it as an input to their decision",
            "consequential": "the output is, or directly determines, a decision about a "
            "person, a transaction or money",
        },
    ),
    Question(
        key="autonomy_level",
        prompt="Who is in control of acting on the output?",
        kind="choice",
        options=("human_decides", "human_approves", "human_monitors", "autonomous"),
        register_field="autonomy_level",
        option_help={
            "human_decides": "a person forms the decision; AI is advisory",
            "human_approves": "AI proposes; a person approves each action",
            "human_monitors": "AI acts; a person reviews samples or exceptions after the fact",
            "autonomous": "AI acts with no routine human review",
        },
    ),
    Question(
        key="access_areas",
        prompt="Can the output affect an individual's access to any of these?",
        kind="multi",
        options=("credit", "insurance", "employment", "essential_services", "none"),
        register_field="risk_profile.affects_individuals_access_to",
    ),
    Question(
        key="can_take_external_actions",
        prompt="Can it take actions in other systems (send email, move money, change records)?",
        kind="bool",
        register_field="risk_profile.can_take_external_actions",
    ),
    Question(
        key="outputs_reversible",
        prompt="If it gets something wrong, can the effect be cheaply and fully reversed?",
        kind="bool",
        register_field="risk_profile.outputs_reversible",
    ),
    Question(
        key="regulated_activity",
        prompt="Is it used in a regulated activity (advice, lending, KYC/AML, trading, reporting)?",
        kind="bool",
        register_field="risk_profile.regulated_activity",
    ),
    Question(
        key="interacts_with_public_unlabelled",
        prompt="Could members of the public interact with it without being told it is AI?",
        kind="bool",
        register_field="risk_profile.interacts_with_public_unlabelled",
    ),
    Question(
        key="generates_synthetic_media",
        prompt="Does it generate synthetic audio, images or video of people?",
        kind="bool",
        register_field="risk_profile.generates_synthetic_media",
    ),
    Question(
        key="uses_biometrics",
        prompt="Does it process biometric data (face, voice print, fingerprint) to identify "
        "or categorise people?",
        kind="bool",
        register_field="risk_profile.uses_biometrics",
    ),
)

QUESTION_BY_KEY = {q.key: q for q in QUESTIONS}


def answers_from_use_case(uc: UseCase) -> dict[str, Any]:
    """Project a register entry onto the questionnaire's answer keys."""
    rp = uc.risk_profile
    return {
        "deployment_type": uc.deployment_type.value,
        "data_classification": uc.data_classification.value,
        "audience": uc.user_population.audience.value,
        "user_count": uc.user_population.count,
        "decision_impact": uc.decision_impact.value,
        "autonomy_level": uc.autonomy_level.value,
        "access_areas": [a.value for a in rp.access_areas],
        "can_take_external_actions": rp.can_take_external_actions,
        "outputs_reversible": rp.outputs_reversible,
        "regulated_activity": rp.regulated_activity,
        "interacts_with_public_unlabelled": rp.interacts_with_public_unlabelled,
        "generates_synthetic_media": rp.generates_synthetic_media,
        "uses_biometrics": rp.uses_biometrics,
    }
