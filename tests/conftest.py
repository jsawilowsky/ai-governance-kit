from __future__ import annotations

from pathlib import Path

import pytest

from govkit.register.models import UseCase

DEMO = Path(__file__).resolve().parent.parent / "src" / "govkit" / "data" / "demo"


def make_uc(**overrides) -> UseCase:
    """A Tier 1 baseline use case; tests override only the fields they care about."""
    data = {
        "id": "UC-900",
        "name": "Test use case",
        "business_owner": "Owner",
        "technical_owner": "Tech owner",
        "business_unit": "Ops",
        "vendor": "Vendor",
        "model": "model-1",
        "deployment_type": "assistant",
        "data_classification": "internal",
        "user_population": {"audience": "internal", "count": 10},
        "decision_impact": "informational",
        "autonomy_level": "human_decides",
        "status": "production",
        "last_review_date": "2026-09-01",
        "review_cadence_days": 90,
        "linked_controls": ["CTL-1"],
        "linked_eval_suites": ["EVAL-1"],
    }
    rp = overrides.pop("risk_profile", None)
    data.update(overrides)
    if rp is not None:
        data["risk_profile"] = rp
    return UseCase.model_validate(data)


@pytest.fixture
def demo_dir() -> Path:
    return DEMO
