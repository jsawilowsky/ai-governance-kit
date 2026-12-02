"""Table-driven tests: each row is (description, overrides, expected tier, rule ids that must fire)."""

from __future__ import annotations

import pytest

from govkit.tiering.engine import evaluate_answers, tier_use_case
from govkit.tiering.questionnaire import QUESTIONS, answers_from_use_case
from govkit.tiering.rules import RULES, RULES_BY_ID

from .conftest import make_uc

CASES = [
    ("baseline internal informational", {}, 1, []),
    # Tier 2
    ("confidential data", {"data_classification": "confidential"}, 2, ["R201"]),
    ("external audience", {"user_population": {"audience": "external", "count": 50}}, 2, ["R202"]),
    ("mixed audience", {"user_population": {"audience": "mixed", "count": 50}}, 2, ["R202"]),
    (
        "public may not know it's AI",
        {"risk_profile": {"interacts_with_public_unlabelled": True}},
        2,
        ["R203"],
    ),
    ("synthetic media", {"risk_profile": {"generates_synthetic_media": True}}, 2, ["R204"]),
    ("agent deployment", {"deployment_type": "agent"}, 2, ["R205"]),
    (
        "1,000 users exactly",
        {"user_population": {"audience": "internal", "count": 1000}},
        2,
        ["R206"],
    ),
    ("999 users stays Tier 1", {"user_population": {"audience": "internal", "count": 999}}, 1, []),
    (
        "assistive, human monitors",
        {"decision_impact": "assistive", "autonomy_level": "human_monitors"},
        2,
        ["R207"],
    ),
    ("assistive, human decides stays Tier 1", {"decision_impact": "assistive"}, 1, []),
    # Tier 3
    (
        "assists credit decisions",
        {
            "decision_impact": "assistive",
            "risk_profile": {"affects_individuals_access_to": ["credit"]},
        },
        3,
        ["R301"],
    ),
    (
        "access area but informational only",
        {"risk_profile": {"affects_individuals_access_to": ["employment"]}},
        1,
        [],
    ),
    (
        "consequential with approval",
        {"decision_impact": "consequential", "autonomy_level": "human_approves"},
        3,
        ["R302"],
    ),
    ("consequential, human decides", {"decision_impact": "consequential"}, 3, ["R302"]),
    (
        "external actions, human monitors",
        {"autonomy_level": "human_monitors", "risk_profile": {"can_take_external_actions": True}},
        3,
        ["R303"],
    ),
    (
        "external actions but each approved",
        {"autonomy_level": "human_approves", "risk_profile": {"can_take_external_actions": True}},
        1,
        [],
    ),
    (
        "external users with confidential data",
        {
            "data_classification": "confidential",
            "user_population": {"audience": "external", "count": 5},
        },
        3,
        ["R304", "R201", "R202"],
    ),
    ("restricted data", {"data_classification": "restricted"}, 3, ["R305"]),
    (
        "irreversible assistive",
        {"decision_impact": "assistive", "risk_profile": {"outputs_reversible": False}},
        3,
        ["R306"],
    ),
    ("irreversible but informational", {"risk_profile": {"outputs_reversible": False}}, 1, []),
    (
        "regulated activity, assistive",
        {"decision_impact": "assistive", "risk_profile": {"regulated_activity": True}},
        3,
        ["R307"],
    ),
    ("regulated activity, informational", {"risk_profile": {"regulated_activity": True}}, 1, []),
    # Tier 4
    (
        "consequential and autonomous",
        {"decision_impact": "consequential", "autonomy_level": "autonomous"},
        4,
        ["R401"],
    ),
    (
        "consequential, human monitors",
        {"decision_impact": "consequential", "autonomy_level": "human_monitors"},
        4,
        ["R401"],
    ),
    (
        "consequential credit decisions with approval",
        {
            "decision_impact": "consequential",
            "autonomy_level": "human_approves",
            "risk_profile": {"affects_individuals_access_to": ["credit", "insurance"]},
        },
        4,
        ["R402", "R302"],
    ),
    (
        "agent acting on restricted data unsupervised",
        {
            "data_classification": "restricted",
            "autonomy_level": "autonomous",
            "risk_profile": {"can_take_external_actions": True},
        },
        4,
        ["R403", "R303", "R305"],
    ),
    ("biometrics", {"risk_profile": {"uses_biometrics": True}}, 4, ["R404"]),
]


@pytest.mark.parametrize(
    ("desc", "overrides", "tier", "must_fire"), CASES, ids=[c[0] for c in CASES]
)
def test_tier_table(desc, overrides, tier, must_fire):
    result = tier_use_case(make_uc(**overrides))
    fired = {f.rule.id for f in result.fired}
    assert result.effective_tier == tier, f"{desc}: fired {sorted(fired)}"
    assert set(must_fire) <= fired
    if tier == 1:
        assert not fired


def test_every_rule_is_exercised_by_the_table():
    fired_anywhere = set()
    for _, overrides, _, _ in CASES:
        fired_anywhere |= {f.rule.id for f in tier_use_case(make_uc(**overrides)).fired}
    assert fired_anywhere == set(RULES_BY_ID)


def test_deciding_rules_and_drivers_are_reported():
    r = tier_use_case(
        make_uc(
            data_classification="restricted",
            decision_impact="assistive",
            risk_profile={"regulated_activity": True},
        )
    )
    assert r.effective_tier == 3
    assert {f.rule.id for f in r.deciding_rules} == {"R305", "R307"}
    drivers = {d for f in r.fired for d in f.drivers}
    assert "data_classification = restricted" in drivers
    assert "regulated_activity = yes" in drivers
    assert "R305" in r.explain()


def test_override_is_applied_and_explained():
    uc = make_uc(
        data_classification="restricted",
        tier_override={
            "tier": 2,
            "justification": "Synthetic test data only, sandbox",
            "approved_by": "Risk Committee",
        },
    )
    r = tier_use_case(uc)
    assert r.computed_tier == 3
    assert r.effective_tier == 2
    assert "lowered from 3 to 2" in r.override_note


def test_rule_ids_are_unique_and_tiers_match_prefix():
    ids = [r.id for r in RULES]
    assert len(ids) == len(set(ids))
    for r in RULES:
        assert int(r.id[1]) == r.min_tier


def test_rules_only_reference_questionnaire_keys():
    keys = {q.key for q in QUESTIONS}
    for r in RULES:
        for c in r.when:
            assert c.key in keys, f"{r.id} references unknown answer {c.key}"


def test_answers_cover_every_question():
    assert set(answers_from_use_case(make_uc())) == {q.key for q in QUESTIONS}


@pytest.mark.parametrize(
    ("answers", "category"),
    [
        ({"access_areas": ["credit"], "decision_impact": "assistive"}, "likely high-risk"),
        ({"access_areas": ["employment"], "decision_impact": "informational"}, "minimal risk"),
        ({"generates_synthetic_media": True}, "transparency obligations"),
        ({"audience": "external", "deployment_type": "rag"}, "transparency obligations"),
        ({"uses_biometrics": True}, "prohibited-practice screen required"),
        ({}, "minimal risk"),
    ],
)
def test_eu_ai_act_indication(answers, category):
    base = answers_from_use_case(make_uc())
    base.update(answers)
    assert evaluate_answers(base).eu_ai_act.category == category


def test_unverified_mappings_are_flagged_not_guessed():
    base = answers_from_use_case(make_uc())
    base.update(access_areas=["essential_services"], decision_impact="assistive")
    r = evaluate_answers(base)
    assert any("TODO: verify" in ref for ref in r.eu_ai_act.references)
    assert any("TODO: verify" in n for n in r.eu_ai_act.notes)
