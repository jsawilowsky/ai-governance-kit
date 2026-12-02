"""Run a golden set against a baseline and a candidate model and decide pass/fail."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, PackageLoader, select_autoescape

from .. import __version__
from .backends import Backend, Completion, make_backend
from .golden import GoldenCase, GoldenSet
from .scorers import ScoreResult, run_scorer
from .thresholds import GatePolicy, TagVerdict, evaluate_threshold


@dataclass
class SideResult:
    completion: Completion
    scores: list[ScoreResult]

    @property
    def passed(self) -> bool:
        return self.completion.error is None and all(s.passed for s in self.scores)


@dataclass
class CaseResult:
    case: GoldenCase
    baseline: SideResult
    candidate: SideResult

    @property
    def status(self) -> str:
        b, c = self.baseline.passed, self.candidate.passed
        if b and not c:
            return "regressed"
        if c and not b:
            return "improved"
        return "pass" if c else "fail"


@dataclass
class GateResult:
    name: str
    golden_name: str
    baseline_label: str
    candidate_label: str
    cases: list[CaseResult]
    tags: list[TagVerdict]
    overall: TagVerdict
    errors: list[str]
    judge_enabled: bool
    started: str
    duration_s: float
    fail_on_backend_errors: bool = True
    version: str = __version__
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        if self.fail_on_backend_errors and self.errors:
            return False
        return self.overall.passed and all(t.passed for t in self.tags)

    @property
    def verdict(self) -> str:
        return "PASS" if self.passed else "FAIL"

    def of_status(self, status: str) -> list[CaseResult]:
        return [c for c in self.cases if c.status == status]

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate": self.name,
            "golden_set": self.golden_name,
            "verdict": self.verdict,
            "baseline": self.baseline_label,
            "candidate": self.candidate_label,
            "started": self.started,
            "duration_s": round(self.duration_s, 2),
            "overall": _verdict_dict(self.overall),
            "tags": [_verdict_dict(t) for t in self.tags],
            "backend_errors": self.errors,
            "llm_judge_enabled": self.judge_enabled,
            "cases": [
                {
                    "id": c.case.id,
                    "tags": c.case.tags,
                    "status": c.status,
                    "baseline": _side_dict(c.baseline),
                    "candidate": _side_dict(c.candidate),
                }
                for c in self.cases
            ],
        }


def _verdict_dict(t: TagVerdict) -> dict[str, Any]:
    return {
        "tag": t.tag,
        "cases": t.n_cases,
        "baseline": round(t.baseline, 2),
        "candidate": round(t.candidate, 2),
        "delta": round(t.delta, 2),
        "rule": t.rule_text(),
        "passed": t.passed,
        "reasons": t.reasons,
    }


def _side_dict(s: SideResult) -> dict[str, Any]:
    return {
        "passed": s.passed,
        "output": s.completion.text,
        "error": s.completion.error,
        "stop_reason": s.completion.stop_reason,
        "scores": [
            {
                "scorer": x.scorer,
                "passed": x.passed,
                "score": x.score,
                "reason": x.reason,
                "skipped": x.skipped,
            }
            for x in s.scores
        ],
    }


def _label(backend: Backend) -> str:
    return f"{backend.name}:{backend.model}"


def _score_side(case: GoldenCase, completion: Completion, judge: Backend | None) -> SideResult:
    if completion.error:
        return SideResult(completion, [])
    return SideResult(
        completion, [run_scorer(s, completion.text, case, judge) for s in case.scorers]
    )


def run_gate(
    golden: GoldenSet,
    policy: GatePolicy,
    baseline: Backend | None = None,
    candidate: Backend | None = None,
    judge: Backend | None = None,
) -> GateResult:
    started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    t0 = time.perf_counter()
    refs = {c.id: c.reference for c in golden.cases if c.reference}
    mock_file = policy.resolve(policy.mock_responses)
    baseline = baseline or make_backend(policy.baseline, mock_responses=mock_file, references=refs)
    candidate = candidate or make_backend(
        policy.candidate, mock_responses=mock_file, references=refs
    )
    if judge is None and policy.llm_judge.enabled:
        judge = make_backend(policy.llm_judge.model_dump(exclude={"enabled"}))

    def one(case: GoldenCase) -> CaseResult:
        system = case.system or golden.system
        b = baseline.complete(case.input, system, case.id)
        c = candidate.complete(case.input, system, case.id)
        return CaseResult(case, _score_side(case, b, judge), _score_side(case, c, judge))

    with ThreadPoolExecutor(max_workers=policy.max_workers) as pool:
        results = list(pool.map(one, golden.cases))

    errors = []
    for r in results:
        for side, label in ((r.baseline, "baseline"), (r.candidate, "candidate")):
            if side.completion.error:
                errors.append(f"{r.case.id} ({label}): {side.completion.error}")

    tag_verdicts = []
    for tag in golden.tags:
        rs = [r for r in results if tag in r.case.tags]
        b = 100 * sum(r.baseline.passed for r in rs) / len(rs)
        c = 100 * sum(r.candidate.passed for r in rs) / len(rs)
        tag_verdicts.append(evaluate_threshold(tag, len(rs), b, c, policy.thresholds.for_tag(tag)))
    ob = 100 * sum(r.baseline.passed for r in results) / len(results)
    oc = 100 * sum(r.candidate.passed for r in results) / len(results)
    overall_th = policy.thresholds.overall or policy.thresholds.default
    overall = evaluate_threshold("overall", len(results), ob, oc, overall_th)

    return GateResult(
        name=policy.name,
        golden_name=golden.name,
        baseline_label=_label(baseline),
        candidate_label=_label(candidate),
        cases=results,
        tags=tag_verdicts,
        overall=overall,
        errors=errors,
        judge_enabled=judge is not None,
        started=started,
        duration_s=time.perf_counter() - t0,
        fail_on_backend_errors=policy.fail_on_backend_errors,
    )


def render_report(result: GateResult) -> str:
    env = Environment(
        loader=PackageLoader("govkit.gate", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env.get_template("gate_report.html.j2").render(r=result)


def write_outputs(result: GateResult, out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    html = out / "gate_report.html"
    js = out / "gate_result.json"
    html.write_text(render_report(result), encoding="utf-8")
    js.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")
    return html, js
