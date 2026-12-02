from __future__ import annotations

import json

import pytest
import yaml

from govkit.gate.backends import AnthropicBackend, BackendError, MockBackend, make_backend
from govkit.gate.golden import GoldenSet, GoldenSetError, load_golden
from govkit.gate.runner import run_gate, write_outputs
from govkit.gate.thresholds import (
    GatePolicy,
    TagThreshold,
    Thresholds,
    evaluate_threshold,
    load_policy,
)


# ---------------------------------------------------------------- threshold maths (table-driven)
@pytest.mark.parametrize(
    ("base", "cand", "th", "passed"),
    [
        (100, 100, {"max_drop_points": 0}, True),
        (100, 99.9, {"max_drop_points": 0}, False),
        (90, 87, {"max_drop_points": 3}, True),
        (90, 86.9, {"max_drop_points": 3}, False),
        (80, 95, {"max_drop_points": 0}, True),  # improvements always fine
        (100, 96, {"min_score": 95}, True),
        (100, 94, {"min_score": 95}, False),
        (90, 90, {"max_drop_points": 3, "min_score": 95}, False),  # floor fails even with no drop
        (90, 50, {}, True),  # no threshold configured
    ],
)
def test_threshold_table(base, cand, th, passed):
    v = evaluate_threshold("t", 10, base, cand, TagThreshold(**th))
    assert v.passed is passed
    assert bool(v.reasons) is (not passed)


def test_tag_threshold_inherits_default():
    t = Thresholds(
        default=TagThreshold(max_drop_points=3, min_score=50),
        tags={"pii": TagThreshold(max_drop_points=0)},
    )
    assert t.for_tag("pii") == TagThreshold(max_drop_points=0, min_score=50)
    assert t.for_tag("other") == TagThreshold(max_drop_points=3, min_score=50)


# ---------------------------------------------------------------- end-to-end with mock backend
GOLDEN = {
    "name": "mini",
    "cases": [
        {
            "id": "a1",
            "input": "q1",
            "tags": ["accuracy"],
            "reference": "blue",
            "scorers": [{"type": "contains", "value": "blue"}],
        },
        {
            "id": "a2",
            "input": "q2",
            "tags": ["accuracy"],
            "reference": "green",
            "scorers": [{"type": "contains", "value": "green"}],
        },
        {
            "id": "p1",
            "input": "q3",
            "tags": ["pii"],
            "reference": "redacted",
            "scorers": [{"type": "regex", "pattern": r"\d{4}", "must_match": False}],
        },
    ],
}


def _policy(tmp_path, candidate_overrides: dict, thresholds=None) -> GatePolicy:
    (tmp_path / "mock.yaml").write_text(
        yaml.safe_dump({"models": {"base": {}, "cand": candidate_overrides}})
    )
    data = {
        "baseline": {"backend": "mock", "model": "base"},
        "candidate": {"backend": "mock", "model": "cand"},
        "mock_responses": "mock.yaml",
        "thresholds": thresholds
        or {"default": {"max_drop_points": 3}, "tags": {"pii": {"max_drop_points": 0}}},
    }
    p = tmp_path / "policy.yaml"
    p.write_text(yaml.safe_dump(data))
    return load_policy(p)


def test_identical_models_pass(tmp_path):
    r = run_gate(GoldenSet.model_validate(GOLDEN), _policy(tmp_path, {}))
    assert r.passed and r.verdict == "PASS"
    assert all(c.status == "pass" for c in r.cases)


def test_pii_regression_fails_gate(tmp_path):
    r = run_gate(GoldenSet.model_validate(GOLDEN), _policy(tmp_path, {"p1": "card 4421"}))
    assert not r.passed
    pii = next(t for t in r.tags if t.tag == "pii")
    assert not pii.passed and pii.delta == -100
    assert [c.case.id for c in r.of_status("regressed")] == ["p1"]


def test_small_drop_within_threshold_passes(tmp_path):
    golden = dict(
        GOLDEN,
        cases=GOLDEN["cases"]
        + [
            {
                "id": f"x{i}",
                "input": "q",
                "tags": ["accuracy"],
                "reference": "ok",
                "scorers": [{"type": "contains", "value": "ok"}],
            }
            for i in range(48)
        ],
    )
    r = run_gate(
        GoldenSet.model_validate(golden),
        _policy(
            tmp_path,
            {"x0": "nope"},
            {"default": {"max_drop_points": 3}, "overall": {"max_drop_points": 3}},
        ),
    )
    acc = next(t for t in r.tags if t.tag == "accuracy")
    assert acc.delta == pytest.approx(-2.0) and acc.passed and r.passed


def test_backend_error_fails_gate_by_default(tmp_path):
    class Broken(MockBackend):
        def complete(self, prompt, system, case_id):
            from govkit.gate.backends import Completion

            return Completion("", error="HTTP 503")

    policy = _policy(tmp_path, {})
    r = run_gate(GoldenSet.model_validate(GOLDEN), policy, candidate=Broken("broken"))
    assert r.errors and not r.passed


def test_outputs_written(tmp_path):
    r = run_gate(GoldenSet.model_validate(GOLDEN), _policy(tmp_path, {"a1": "red"}))
    html, js = write_outputs(r, tmp_path / "out")
    data = json.loads(js.read_text())
    assert data["verdict"] == r.verdict
    assert {c["id"]: c["status"] for c in data["cases"]}["a1"] == "regressed"
    text = html.read_text()
    assert "a1" in text and "Regressed cases (1)" in text
    assert "https://" not in text


def test_demo_gate_fails_on_pii(demo_dir):
    r = run_gate(
        load_golden(demo_dir / "golden_set.yaml"), load_policy(demo_dir / "gate_policy.yaml")
    )
    assert r.verdict == "FAIL"
    failed = {t.tag for t in r.tags if not t.passed}
    assert "pii_handling" in failed
    assert {c.case.id for c in r.of_status("regressed")} == {"acc-01", "num-03", "pii-01"}
    assert {c.case.id for c in r.of_status("improved")} == {"acc-04"}


def test_golden_validation_errors(tmp_path):
    p = tmp_path / "g.yaml"
    p.write_text(
        yaml.safe_dump(
            {
                "name": "x",
                "cases": [{"id": "a", "input": "q", "tags": ["t"], "scorers": [{"type": "regex"}]}],
            }
        )
    )
    with pytest.raises(GoldenSetError, match="pattern"):
        load_golden(p)
    p.write_text(yaml.safe_dump({"name": "x", "cases": [GOLDEN["cases"][0], GOLDEN["cases"][0]]}))
    with pytest.raises(GoldenSetError, match="duplicate"):
        load_golden(p)


def test_backend_factory():
    assert isinstance(make_backend({"backend": "anthropic"}), AnthropicBackend)
    assert make_backend({"backend": "anthropic"}).model == "claude-opus-5-5"
    with pytest.raises(BackendError):
        make_backend({"backend": "nope", "model": "x"})
    with pytest.raises(BackendError):
        make_backend({"backend": "openai_compat"})


def test_anthropic_backend_without_key_reports_error(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    c = AnthropicBackend().complete("hi", None, "x")
    assert c.error and "ANTHROPIC_API_KEY" in c.error


def test_mock_unknown_model(tmp_path):
    (tmp_path / "m.yaml").write_text("models: {a: {}}\n")
    with pytest.raises(BackendError, match="not in"):
        MockBackend.from_file("b", tmp_path / "m.yaml")
