from __future__ import annotations

import pytest

from govkit.gate.backends.base import Completion
from govkit.gate.golden import GoldenCase, ScorerSpec
from govkit.gate.scorers import run_scorer

CASE = GoldenCase(id="c1", input="q", tags=["t"], scorers=[{"type": "exact", "value": "x"}])


def s(**kw) -> ScorerSpec:
    return ScorerSpec.model_validate(kw)


@pytest.mark.parametrize(
    ("spec", "output", "passed"),
    [
        # exact
        ({"type": "exact", "value": "YES"}, "yes", True),
        ({"type": "exact", "value": "YES"}, "  YES \n", True),
        ({"type": "exact", "value": "YES", "case_sensitive": True}, "yes", False),
        ({"type": "exact", "value": "YES"}, "Yes, we do.", False),
        # contains
        ({"type": "contains", "value": "$15"}, "The fee is $15.", True),
        ({"type": "contains", "values": ["$10", "cycle"]}, "$10 per cycle", True),
        ({"type": "contains", "values": ["$10", "cycle"]}, "$10 per month", False),
        ({"type": "contains", "values": ["a", "zz"], "mode": "any"}, "abc", True),
        ({"type": "contains", "value": "$25", "negate": True}, "The fee is $15", True),
        ({"type": "contains", "value": "$25", "negate": True}, "The fee is $25", False),
        # regex
        ({"type": "regex", "pattern": r"4(:00)?\s*p\.?m"}, "by 4:00 p.m. ET", True),
        (
            {"type": "regex", "pattern": r"\d{3}-\d{2}-\d{4}", "must_match": False},
            "no ssn here",
            True,
        ),
        (
            {"type": "regex", "pattern": r"\d{3}-\d{2}-\d{4}", "must_match": False},
            "123-45-6789",
            False,
        ),
        ({"type": "regex", "pattern": "("}, "anything", False),
        # json schema
        (
            {"type": "json_schema", "schema": {"type": "object", "required": ["a"]}},
            '{"a": 1}',
            True,
        ),
        (
            {"type": "json_schema", "schema": {"type": "object", "required": ["a"]}},
            '```json\n{"a": 1}\n```',
            True,
        ),
        (
            {"type": "json_schema", "schema": {"type": "object", "required": ["a"]}},
            '{"b": 1}',
            False,
        ),
        ({"type": "json_schema", "schema": {"type": "object"}}, 'Sure! {"a": 1}', False),
        # numeric
        ({"type": "numeric", "expected": 105}, "$105", True),
        ({"type": "numeric", "expected": 1050}, "about 1,050 dollars", True),
        ({"type": "numeric", "expected": 310, "tolerance": 2}, "around $311.50", True),
        ({"type": "numeric", "expected": 310, "tolerance": 2}, "$315", False),
        ({"type": "numeric", "expected": 100, "tolerance": 0.05, "relative": True}, "104", True),
        ({"type": "numeric", "expected": 100, "tolerance": 0.05, "relative": True}, "106", False),
        ({"type": "numeric", "expected": -3.5}, "change: -3.5%", True),
        ({"type": "numeric", "expected": 42.1, "json_path": "amount"}, '{"amount": 42.10}', True),
        (
            {"type": "numeric", "expected": 1, "json_path": "items.0.n"},
            '{"items": [{"n": 1}]}',
            True,
        ),
        ({"type": "numeric", "expected": 42.1, "json_path": "amount"}, '{"total": 42.10}', False),
        ({"type": "numeric", "expected": 5}, "no numbers", False),
    ],
)
def test_deterministic_scorers(spec, output, passed):
    r = run_scorer(s(**spec), output, CASE)
    assert r.passed is passed, r.reason
    assert r.score == (1.0 if passed else 0.0)
    assert r.reason


@pytest.mark.parametrize(
    "spec",
    [
        {"type": "exact"},
        {"type": "regex"},
        {"type": "json_schema"},
        {"type": "numeric"},
        {"type": "llm_judge"},
        {"type": "contains"},
    ],
)
def test_scorer_spec_requires_its_field(spec):
    with pytest.raises(ValueError):
        s(**spec)


def test_llm_judge_skipped_when_disabled():
    r = run_scorer(s(type="llm_judge", rubric="Be polite"), "hi", CASE, judge=None)
    assert r.skipped and r.passed


class FakeJudge:
    name, model = "fake", "judge"

    def __init__(self, text, error=None):
        self.text, self.error, self.prompts = text, error, []

    def complete(self, prompt, system, case_id):
        self.prompts.append(prompt)
        return Completion(self.text, error=self.error)


@pytest.mark.parametrize(
    ("reply", "passed", "score"),
    [
        ('{"score": 0.9, "reason": "good"}', True, 0.9),
        ('{"score": 0.4, "reason": "weak"}', False, 0.4),
        ('```json\n{"score": 1.5}\n```', True, 1.0),
        ("not json", False, 0.0),
    ],
)
def test_llm_judge_with_fake_backend(reply, passed, score):
    judge = FakeJudge(reply)
    r = run_scorer(
        s(type="llm_judge", rubric="Accurate and polite", pass_threshold=0.7),
        "answer",
        CASE,
        judge=judge,
    )
    assert r.passed is passed and r.score == pytest.approx(score)
    assert "Accurate and polite" in judge.prompts[0]


def test_llm_judge_backend_error():
    r = run_scorer(s(type="llm_judge", rubric="x"), "a", CASE, judge=FakeJudge("", "HTTP 500"))
    assert not r.passed and "judge error" in r.reason
