"""Indicative mapping to the EU AI Act and the NIST AI Risk Management Framework.

NOT LEGAL ADVICE. This is a conversation starter for counsel and risk owners, not a
classification. References we are not certain of are marked "TODO: verify" deliberately
rather than guessed. See docs/tiering-methodology.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EUAIActIndication:
    category: str  # prohibited-screen | likely high-risk | transparency obligations | minimal
    references: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class NISTIndication:
    functions: list[str]
    subcategories: list[str]


ANNEX_III_AREAS = {
    "credit": "Annex III point 5(b): creditworthiness assessment / credit scoring of natural "
    "persons (fraud-detection carve-out applies)",
    "insurance": "Annex III point 5(c): risk assessment and pricing for life and health "
    "insurance only (other lines of business are not listed)",
    "employment": "Annex III point 4: employment, worker management and access to self-employment",
    "essential_services": "Annex III point 5(a): eligibility for essential public assistance "
    "benefits and services (TODO: verify whether a private-sector service is in scope)",
}


def eu_ai_act(answers: dict[str, Any]) -> EUAIActIndication:
    refs: list[str] = []
    notes: list[str] = []
    category = "minimal risk"

    if answers.get("uses_biometrics"):
        category = "prohibited-practice screen required"
        refs.append("Art. 5: prohibited practices (screen biometric uses before anything else)")
        refs.append("Annex III point 1: biometrics (where not prohibited)")
        notes.append("Biometric use cases need a specific legal review; do not rely on this tool.")

    access = answers.get("access_areas") or []
    decision_relevant = answers.get("decision_impact") in ("assistive", "consequential")
    if access and decision_relevant:
        if category == "minimal risk":
            category = "likely high-risk"
        for area in access:
            refs.append(ANNEX_III_AREAS[area])
        refs.append("Art. 26: obligations of deployers of high-risk AI systems")
        notes.append(
            "Art. 6(3) allows a system listed in Annex III not to be treated as high-risk where "
            "it does not pose a significant risk (e.g. narrow procedural task). TODO: verify "
            "applicability with counsel before relying on it."
        )

    transparency = []
    if answers.get("interacts_with_public_unlabelled") or (
        answers.get("audience") in ("external", "mixed")
        and answers.get("deployment_type") in ("assistant", "rag", "agent")
    ):
        transparency.append("Art. 50(1): people must be informed they are interacting with AI")
    if answers.get("generates_synthetic_media"):
        transparency.append("Art. 50(2)/(4): marking of synthetic content and deepfake disclosure")
    if transparency:
        refs.extend(transparency)
        if category == "minimal risk":
            category = "transparency obligations"

    notes.append(
        "General-purpose AI model obligations (Chapter V) fall mainly on model providers; a firm "
        "that only deploys a vendor model is usually a deployer. Fine-tuning or rebranding can "
        "change that. TODO: verify role per use case."
    )
    return EUAIActIndication(category=category, references=refs, notes=notes)


def nist_ai_rmf(answers: dict[str, Any], tier: int) -> NISTIndication:
    """Suggest which AI RMF functions and subcategories deserve attention.

    All four functions apply to every system; this highlights where to focus.
    """
    functions = ["GOVERN", "MAP"]
    subs = [
        "GOVERN 1.6: mechanisms to inventory AI systems (the register itself)",
        "MAP 1.1: intended purpose, context and impacts documented",
    ]
    if tier >= 2:
        functions.append("MEASURE")
        subs.append(
            "MEASURE 2.x: trustworthiness characteristics evaluated before deployment "
            "(TODO: verify exact subcategory per characteristic)"
        )
    if tier >= 3:
        functions.append("MANAGE")
        subs.append("MANAGE 4.1: post-deployment monitoring plans (TODO: verify ID)")
    if answers.get("data_classification") in ("confidential", "restricted"):
        subs.append("MEASURE 2.10: privacy risk examined and documented (TODO: verify ID)")
    if answers.get("access_areas"):
        subs.append("MEASURE 2.11: fairness and bias evaluated (TODO: verify ID)")
    if answers.get("deployment_type") == "embedded_vendor_feature":
        subs.append("GOVERN 6.1 / MANAGE 3.1: third-party AI risk (TODO: verify IDs)")
    if answers.get("can_take_external_actions") or answers.get("deployment_type") == "agent":
        subs.append("MEASURE 2.7: security and resilience evaluated (TODO: verify ID)")
    subs.append("NIST AI 600-1 (Generative AI Profile) for generative use cases")
    return NISTIndication(functions=functions, subcategories=subs)
