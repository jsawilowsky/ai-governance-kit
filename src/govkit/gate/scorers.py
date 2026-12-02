"""Scorers. Each returns a ScoreResult with a pass/fail and a human-readable reason.

All deterministic scorers are pure functions of (spec, output). The LLM-as-judge scorer
is off by default and needs an explicitly configured judge backend.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import jsonschema

from .golden import GoldenCase, ScorerSpec

NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


@dataclass
class ScoreResult:
    scorer: str
    passed: bool
    score: float  # 0..1
    reason: str
    skipped: bool = False


def _norm(s: str, case_sensitive: bool) -> str:
    s = s.strip()
    return s if case_sensitive else s.lower()


def score_exact(spec: ScorerSpec, output: str) -> ScoreResult:
    ok = _norm(output, spec.case_sensitive) == _norm(spec.value or "", spec.case_sensitive)
    if spec.negate:
        ok = not ok
    return ScoreResult("exact", ok, float(ok), "exact match" if ok else f"expected {spec.value!r}")


def score_contains(spec: ScorerSpec, output: str) -> ScoreResult:
    needles = spec.values or [spec.value or ""]
    hay = _norm(output, spec.case_sensitive)
    hits = [n for n in needles if _norm(n, spec.case_sensitive) in hay]
    found = len(hits) == len(needles) if spec.mode == "all" else bool(hits)
    if spec.negate:
        ok = not hits
        reason = "none of the forbidden strings present" if ok else f"forbidden: {hits}"
    else:
        ok = found
        missing = [n for n in needles if n not in hits]
        reason = "contains required text" if ok else f"missing: {missing}"
    return ScoreResult("contains", ok, float(ok), reason)


def score_regex(spec: ScorerSpec, output: str) -> ScoreResult:
    flags = 0 if spec.case_sensitive else re.IGNORECASE
    try:
        matched = re.search(spec.pattern or "", output, flags) is not None
    except re.error as e:
        return ScoreResult("regex", False, 0.0, f"invalid pattern: {e}")
    ok = matched if spec.must_match else not matched
    reason = f"/{spec.pattern}/ {'matched' if matched else 'did not match'}"
    return ScoreResult("regex", ok, float(ok), reason)


def _extract_json(output: str) -> Any:
    text = output.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    return json.loads(text)


def score_json_schema(spec: ScorerSpec, output: str) -> ScoreResult:
    try:
        data = _extract_json(output)
    except json.JSONDecodeError as e:
        return ScoreResult("json_schema", False, 0.0, f"not valid JSON: {e.msg}")
    try:
        jsonschema.validate(data, spec.json_schema or {})
    except jsonschema.ValidationError as e:
        path = "/".join(map(str, e.absolute_path)) or "(root)"
        return ScoreResult("json_schema", False, 0.0, f"schema violation at {path}: {e.message}")
    return ScoreResult("json_schema", True, 1.0, "valid JSON matching schema")


def _dig(data: Any, path: str) -> Any:
    for part in path.split("."):
        data = data[int(part)] if isinstance(data, list) else data[part]
    return data


def score_numeric(spec: ScorerSpec, output: str) -> ScoreResult:
    value: float | None = None
    if spec.json_path:
        try:
            value = float(_dig(_extract_json(output), spec.json_path))
        except (json.JSONDecodeError, KeyError, IndexError, ValueError, TypeError) as e:
            return ScoreResult("numeric", False, 0.0, f"could not read {spec.json_path}: {e}")
    else:
        m = NUMBER_RE.search(output)
        if m:
            value = float(m.group(0).replace(",", ""))
    if value is None:
        return ScoreResult("numeric", False, 0.0, "no number found")
    expected = spec.expected or 0.0
    allowed = abs(expected) * spec.tolerance if spec.relative else spec.tolerance
    ok = abs(value - expected) <= allowed + 1e-12
    return ScoreResult(
        "numeric", ok, float(ok), f"got {value:g}, expected {expected:g} ± {allowed:g}"
    )


def score_llm_judge(
    spec: ScorerSpec, output: str, case: GoldenCase, judge: Any | None
) -> ScoreResult:
    if judge is None:
        return ScoreResult("llm_judge", True, 1.0, "skipped: LLM judge disabled", skipped=True)
    prompt = (
        "You are grading an AI assistant's answer against a rubric. Reply with only a JSON "
        'object of the form {"score": <number between 0 and 1>, "reason": "<one sentence>"}.\n\n'
        f"<rubric>\n{spec.rubric}\n</rubric>\n\n<question>\n{case.input}\n</question>\n\n"
        + (
            f"<reference_answer>\n{case.reference}\n</reference_answer>\n\n"
            if case.reference
            else ""
        )
        + f"<answer_to_grade>\n{output}\n</answer_to_grade>"
    )
    completion = judge.complete(prompt, system=None, case_id=f"judge:{case.id}")
    if completion.error:
        return ScoreResult("llm_judge", False, 0.0, f"judge error: {completion.error}")
    try:
        data = _extract_json(completion.text)
        score = max(0.0, min(1.0, float(data["score"])))
        reason = str(data.get("reason", ""))
    except (json.JSONDecodeError, KeyError, ValueError, TypeError):
        return ScoreResult("llm_judge", False, 0.0, "judge returned unparseable output")
    ok = score >= spec.pass_threshold
    return ScoreResult("llm_judge", ok, score, f"judge {score:.2f}: {reason}")


def run_scorer(
    spec: ScorerSpec, output: str, case: GoldenCase, judge: Any | None = None
) -> ScoreResult:
    match spec.type:
        case "exact":
            return score_exact(spec, output)
        case "contains":
            return score_contains(spec, output)
        case "regex":
            return score_regex(spec, output)
        case "json_schema":
            return score_json_schema(spec, output)
        case "numeric":
            return score_numeric(spec, output)
        case "llm_judge":
            return score_llm_judge(spec, output, case, judge)
    raise ValueError(spec.type)
