"""Interactive intake: add a use case to the register through the tiering questionnaire."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

import typer

from ..tiering.engine import TierResult, evaluate_answers
from ..tiering.questionnaire import QUESTIONS, Question
from .models import Register, UseCase

Prompt = Callable[..., Any]


def _ask_question(q: Question, prompt: Prompt) -> Any:
    if q.help:
        typer.secho(f"  {q.help}", dim=True)
    if q.kind == "choice":
        for i, opt in enumerate(q.options, 1):
            hint = f" ({q.option_help[opt]})" if opt in q.option_help else ""
            typer.echo(f"    {i}. {opt}{hint}")
        while True:
            raw = str(prompt(q.prompt, default="1")).strip()
            if raw.isdigit() and 1 <= int(raw) <= len(q.options):
                return q.options[int(raw) - 1]
            if raw in q.options:
                return raw
            typer.secho("  Please choose a listed option.", fg="red")
    if q.kind == "multi":
        for i, opt in enumerate(q.options, 1):
            typer.echo(f"    {i}. {opt}")
        while True:
            raw = str(prompt(f"{q.prompt} (comma-separated)", default=str(len(q.options))))
            picks = []
            ok = True
            for part in [p.strip() for p in raw.split(",") if p.strip()]:
                if part.isdigit() and 1 <= int(part) <= len(q.options):
                    picks.append(q.options[int(part) - 1])
                elif part in q.options:
                    picks.append(part)
                else:
                    ok = False
            if ok and picks:
                picks = [p for p in picks if p != "none"] or ["none"]
                return picks
            typer.secho("  Please choose from the listed options.", fg="red")
    if q.kind == "bool":
        default = "y" if q.key == "outputs_reversible" else "n"
        while True:
            raw = str(prompt(f"{q.prompt} [y/n]", default=default)).strip().lower()
            if raw in {"y", "yes"}:
                return True
            if raw in {"n", "no"}:
                return False
    if q.kind == "int":
        while True:
            raw = str(prompt(q.prompt, default="10")).strip().replace(",", "")
            if raw.isdigit():
                return int(raw)
            typer.secho("  Please enter a whole number.", fg="red")
    raise ValueError(q.kind)


def next_id(register: Register) -> str:
    nums = [int(u.id.split("-")[1]) for u in register.use_cases]
    return f"UC-{(max(nums, default=0) + 1):03d}"


def build_use_case(core: dict[str, Any], answers: dict[str, Any]) -> UseCase:
    data: dict[str, Any] = dict(core)
    data.update(
        deployment_type=answers["deployment_type"],
        data_classification=answers["data_classification"],
        user_population={"audience": answers["audience"], "count": answers["user_count"]},
        decision_impact=answers["decision_impact"],
        autonomy_level=answers["autonomy_level"],
        risk_profile={
            "affects_individuals_access_to": answers["access_areas"] or ["none"],
            "can_take_external_actions": answers["can_take_external_actions"],
            "outputs_reversible": answers["outputs_reversible"],
            "regulated_activity": answers["regulated_activity"],
            "interacts_with_public_unlabelled": answers["interacts_with_public_unlabelled"],
            "generates_synthetic_media": answers["generates_synthetic_media"],
            "uses_biometrics": answers["uses_biometrics"],
        },
    )
    return UseCase.model_validate(data)


def run_intake(register: Register, prompt: Prompt = typer.prompt) -> tuple[UseCase, TierResult]:
    typer.secho("\nNew AI use case: about the system", bold=True)
    uc_id = next_id(register)
    core: dict[str, Any] = {
        "id": uc_id,
        "name": prompt("Name"),
        "description": prompt("One-line description", default=""),
        "business_owner": prompt("Business owner (role title)", default=""),
        "technical_owner": prompt("Technical owner (role title)", default=""),
        "business_unit": prompt("Business unit"),
        "vendor": prompt("Vendor", default="internal"),
        "model": prompt("Model / product"),
        "status": prompt("Status [proposed/pilot/production]", default="proposed"),
        "review_cadence_days": int(prompt("Review cadence (days)", default="90")),
        "last_review_date": None,
    }
    if core["status"] in ("pilot", "production") and str(
        prompt("Has it been reviewed? [y/n]", default="n")
    ).lower().startswith("y"):
        core["last_review_date"] = date.today()

    typer.secho("\nRisk questionnaire", bold=True)
    answers: dict[str, Any] = {}
    for q in QUESTIONS:
        typer.echo("")
        answers[q.key] = _ask_question(q, prompt)
    answers["access_areas"] = [a for a in answers["access_areas"] if a != "none"]

    uc = build_use_case(core, answers)
    result = evaluate_answers(answers, uc.id)
    return uc, result
