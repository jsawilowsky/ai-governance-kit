from __future__ import annotations

from datetime import date

import pytest
import yaml

from govkit.register.checks import run_checks
from govkit.register.io import RegisterError, load_register, save_register
from govkit.register.models import Register

from .conftest import make_uc


def _write(tmp_path, data, name="reg.yaml"):
    p = tmp_path / name
    p.write_text(yaml.safe_dump(data))
    return p


def _reg(*ucs, as_of="2026-09-30"):
    return {
        "firm": "Test Co (fictional)",
        "as_of": as_of,
        "use_cases": [u.model_dump(mode="json", exclude_none=True) for u in ucs],
    }


def test_demo_register_is_valid(demo_dir):
    reg = load_register(demo_dir / "register.yaml")
    assert len(reg.use_cases) == 15
    assert "fictional" in reg.firm


def test_bad_enum_reports_use_case_id(tmp_path):
    data = _reg(make_uc())
    data["use_cases"][0]["deployment_type"] = "chatbot"
    with pytest.raises(RegisterError) as e:
        load_register(_write(tmp_path, data))
    assert "UC-900.deployment_type" in str(e.value)


def test_duplicate_ids_rejected(tmp_path):
    with pytest.raises(RegisterError, match="duplicate"):
        load_register(_write(tmp_path, _reg(make_uc(), make_uc())))


def test_bad_id_pattern(tmp_path):
    data = _reg(make_uc())
    data["use_cases"][0]["id"] = "usecase-1"
    with pytest.raises(RegisterError, match="id"):
        load_register(_write(tmp_path, data))


def test_unknown_field_rejected(tmp_path):
    data = _reg(make_uc())
    data["use_cases"][0]["owner"] = "typo field"
    with pytest.raises(RegisterError, match="owner"):
        load_register(_write(tmp_path, data))


def test_live_use_case_needs_cadence():
    with pytest.raises(ValueError, match="review_cadence_days"):
        make_uc(review_cadence_days=None)


def test_none_access_area_is_exclusive():
    with pytest.raises(ValueError, match="none"):
        make_uc(risk_profile={"affects_individuals_access_to": ["none", "credit"]})


def test_missing_file_and_bad_extension(tmp_path):
    with pytest.raises(RegisterError, match="not found"):
        load_register(tmp_path / "missing.yaml")
    p = tmp_path / "reg.txt"
    p.write_text("x")
    with pytest.raises(RegisterError, match="unsupported"):
        load_register(p)


def test_csv_round_trip(tmp_path, demo_dir):
    reg = load_register(demo_dir / "register.yaml")
    csv_path = tmp_path / "register.csv"
    save_register(reg, csv_path)
    again = load_register(csv_path)
    assert again.firm == reg.firm and again.as_of == reg.as_of
    assert [u.model_dump() for u in again.use_cases] == [u.model_dump() for u in reg.use_cases]


def test_yaml_round_trip(tmp_path, demo_dir):
    reg = load_register(demo_dir / "register.yaml")
    p = tmp_path / "out.yaml"
    save_register(reg, p)
    assert load_register(p) == reg


# ---------------------------------------------------------------- hygiene checks
def _checks(*ucs, today="2026-09-30"):
    reg = Register.model_validate(_reg(*ucs))
    return {(f.check_id, f.use_case_id): f for f in run_checks(reg, date.fromisoformat(today))}


def test_clean_use_case_has_no_findings():
    assert _checks(make_uc()) == {}


def test_missing_owners():
    f = _checks(make_uc(business_owner=None, technical_owner="  "))
    assert ("GOV-001", "UC-900") in f and ("GOV-002", "UC-900") in f


def test_overdue_review():
    f = _checks(make_uc(last_review_date="2026-01-01", review_cadence_days=90))
    assert f[("GOV-003", "UC-900")].severity == "medium"
    assert "182 days overdue" in f[("GOV-003", "UC-900")].detail


def test_overdue_review_high_tier_is_high():
    f = _checks(make_uc(data_classification="restricted", last_review_date="2026-01-01"))
    assert f[("GOV-003", "UC-900")].severity == "high"


def test_high_tier_without_controls_or_evals():
    f = _checks(
        make_uc(data_classification="restricted", linked_controls=[], linked_eval_suites=[])
    )
    assert f[("GOV-004", "UC-900")].severity == "high"
    assert f[("GOV-005", "UC-900")].severity == "high"


def test_tier4_production_without_evals_is_critical():
    f = _checks(make_uc(risk_profile={"uses_biometrics": True}, linked_eval_suites=[]))
    assert f[("GOV-005", "UC-900")].severity == "critical"


def test_low_tier_without_controls_is_fine():
    assert _checks(make_uc(linked_controls=[], linked_eval_suites=[])) == {}


def test_production_without_review():
    f = _checks(make_uc(last_review_date=None))
    assert ("GOV-006", "UC-900") in f


def test_pilot_without_review_is_not_gov006():
    assert ("GOV-006", "UC-900") not in _checks(make_uc(status="pilot", last_review_date=None))


def test_retired_and_proposed_skip_live_checks():
    assert _checks(make_uc(status="retired", last_review_date=None, review_cadence_days=None)) == {}
    f = _checks(
        make_uc(
            status="proposed",
            data_classification="restricted",
            linked_controls=[],
            last_review_date=None,
        )
    )
    assert not any(k[0] in ("GOV-004", "GOV-006") for k in f)


def test_cadence_too_long_for_tier():
    f = _checks(make_uc(data_classification="restricted", review_cadence_days=180))
    assert f[("GOV-007", "UC-900")].severity == "low"


def test_demo_register_findings(demo_dir):
    reg = load_register(demo_dir / "register.yaml")
    found = {(f.check_id, f.use_case_id) for f in run_checks(reg)}
    assert ("GOV-005", "UC-004") in found
    assert ("GOV-006", "UC-009") in found
    assert ("GOV-001", "UC-015") in found
