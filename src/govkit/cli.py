"""`gov`: the ai-governance-kit command line."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import typer

from . import DISCLAIMER, __version__
from .boardpack.build import build_boardpack, write_boardpack
from .boardpack.inputs import (
    InputError,
    load_controls,
    load_decisions,
    load_incidents,
    load_roi,
)
from .gate.backends import BackendError
from .gate.golden import GoldenSetError, load_golden
from .gate.runner import run_gate, write_outputs
from .gate.thresholds import PolicyError, load_policy
from .register.checks import run_checks
from .register.io import RegisterError, load_register, save_register
from .tiering.engine import tier_use_case

app = typer.Typer(
    help="Operational AI governance: register, risk tiering, board packs and model-upgrade gates.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode=None,
)
register_app = typer.Typer(
    help="Validate, tier and add to the AI use-case register.", no_args_is_help=True
)
gate_app = typer.Typer(help="Model-upgrade regression gate.", no_args_is_help=True)
app.add_typer(register_app, name="register")
app.add_typer(gate_app, name="gate")

SEV_COLOR = {"critical": "red", "high": "red", "medium": "yellow", "low": "white"}


def _fail(msg: str, code: int = 2) -> None:
    typer.secho(msg, fg="red", err=True)
    raise typer.Exit(code)


def _version(value: bool) -> None:
    if value:
        typer.echo(f"ai-governance-kit {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", callback=_version, is_eager=True, help="Show version and exit."
    ),
) -> None:
    """ai-governance-kit."""


# ------------------------------------------------------------------------------ register
@register_app.command("validate")
def register_validate(
    path: Path = typer.Argument(..., help="Register file (.yaml or .csv)"),
    today: str | None = typer.Option(None, help="Date to check reviews against (default: as_of)"),
    strict: bool = typer.Option(False, help="Exit non-zero on any finding, not just critical/high"),
    fmt: str = typer.Option("text", "--format", help="text or json"),
) -> None:
    """Schema-validate the register and run hygiene checks."""
    try:
        reg = load_register(path)
    except RegisterError as e:
        _fail(str(e))
    findings = run_checks(reg, today=date.fromisoformat(today) if today else None)
    if fmt == "json":
        typer.echo(json.dumps([f.__dict__ for f in findings], indent=2))
    else:
        typer.secho(
            f"✓ {path}: schema valid, {len(reg.use_cases)} use cases ({reg.firm}, "
            f"as of {reg.as_of})",
            fg="green",
        )
        if not findings:
            typer.secho("✓ No hygiene findings.", fg="green")
        for f in findings:
            typer.secho(
                f"  {f.severity.upper():8} {f.check_id} {f.use_case_id}  {f.detail}",
                fg=SEV_COLOR[f.severity],
            )
    blocking = [f for f in findings if strict or f.severity in ("critical", "high")]
    if blocking:
        raise typer.Exit(1)


@register_app.command("tier")
def register_tier(
    path: Path = typer.Argument(..., help="Register file (.yaml or .csv)"),
    uc_id: str | None = typer.Option(None, "--id", help="Show one use case in full"),
    fmt: str = typer.Option("table", "--format", help="table or json"),
) -> None:
    """Show each use case's risk tier and the questionnaire answers that drove it."""
    try:
        reg = load_register(path)
    except RegisterError as e:
        _fail(str(e))
    ucs = [u for u in reg.use_cases if uc_id is None or u.id == uc_id]
    if uc_id and not ucs:
        _fail(f"no use case {uc_id} in {path}")
    results = [tier_use_case(u) for u in ucs]
    if fmt == "json":
        typer.echo(json.dumps([r.to_dict() for r in results], indent=2))
        return
    names = {u.id: u.name for u in ucs}
    for r in results:
        color = {4: "red", 3: "yellow", 2: "blue", 1: "white"}[r.effective_tier]
        typer.secho(f"{r.use_case_id}  {r.label:18} {names[r.use_case_id]}", fg=color, bold=True)
        if r.override_note:
            typer.echo(f"    override: {r.override_note}")
        for f in r.fired if uc_id else r.deciding_rules:
            typer.echo(f"    {f.rule.id} (≥T{f.rule.min_tier}) {f.rule.title}")
            typer.secho(f"        because {'; '.join(f.drivers)}", dim=True)
        if not r.fired:
            typer.echo("    no escalation rule fired: baseline Tier 1")
        typer.echo(f"    EU AI Act (indicative): {r.eu_ai_act.category}")
        if uc_id:
            for ref in r.eu_ai_act.references:
                typer.echo(f"      - {ref}")
            for note in r.eu_ai_act.notes:
                typer.secho(f"      note: {note}", dim=True)
            typer.echo(f"    NIST AI RMF focus: {', '.join(r.nist.functions)}")
            for s in r.nist.subcategories:
                typer.echo(f"      - {s}")
            typer.echo(f"    Expectations: {r.expectations}")
    typer.secho(f"\n{DISCLAIMER}", dim=True)


@register_app.command("intake")
def register_intake(
    path: Path = typer.Argument(..., help="Register YAML to append to (created if missing)"),
    firm: str = typer.Option("Example Firm (fictional)", help="Firm name for a new register"),
) -> None:
    """Add a use case interactively via the risk questionnaire."""
    from .register.intake import run_intake
    from .register.models import Register

    if path.exists():
        try:
            reg = load_register(path)
        except RegisterError as e:
            _fail(str(e))
    else:
        reg = Register(firm=firm, as_of=date.today(), use_cases=[])
    try:
        uc, result = run_intake(reg)
    except ValueError as e:
        _fail(f"could not create use case: {e}")
    typer.secho(f"\n{uc.id} → {result.label}", bold=True)
    for f in result.fired:
        typer.echo(f"  {f.rule.id} (≥T{f.rule.min_tier}) {f.rule.title}  [{'; '.join(f.drivers)}]")
    if not result.fired:
        typer.echo("  No escalation rule fired: baseline Tier 1.")
    typer.echo(f"  EU AI Act (indicative): {result.eu_ai_act.category}")
    typer.echo(f"  Expectations: {result.expectations}")
    if typer.confirm(f"Add {uc.id} to {path}?", default=True):
        reg.use_cases.append(uc)
        save_register(reg, path)
        typer.secho(f"Saved {uc.id} to {path}", fg="green")


# ------------------------------------------------------------------------------ board pack
@app.command("boardpack")
def boardpack(
    register: Path = typer.Option(..., "--register", help="Current register (.yaml/.csv)"),
    previous: Path | None = typer.Option(None, help="Last quarter's register, for changes"),
    controls: Path | None = typer.Option(None, help="Controls assessment summary.json"),
    roi: Path | None = typer.Option(None, help="ROI / spend audit summary.json"),
    incidents: Path | None = typer.Option(None, help="Incident log CSV"),
    decisions: Path | None = typer.Option(None, help="Extra board decisions (YAML)"),
    out: Path = typer.Option(Path("out/boardpack"), help="Output directory"),
) -> None:
    """Generate the quarterly board pack (self-contained HTML + Markdown)."""
    try:
        reg = load_register(register)
        prev = load_register(previous) if previous else None
        pack = build_boardpack(
            reg,
            prev,
            load_controls(controls),
            load_roi(roi),
            load_incidents(incidents),
            load_decisions(decisions),
        )
    except (RegisterError, InputError) as e:
        _fail(str(e))
    html, md = write_boardpack(pack, out)
    typer.secho(f"Board pack for {pack.firm}, {pack.period}", bold=True)
    for k in pack.kpis:
        typer.echo(f"  {k['label']}: {k['value']} ({k['note']})")
    typer.echo(f"  Decisions requested: {len(pack.decisions)}")
    typer.secho(f"→ {html}\n→ {md}", fg="green")


# ------------------------------------------------------------------------------ gate
@gate_app.command("run")
def gate_run(
    golden: Path = typer.Option(..., help="Golden set YAML"),
    policy: Path = typer.Option(..., help="Gate policy YAML (backends + thresholds)"),
    out: Path = typer.Option(Path("out/gate"), help="Output directory"),
) -> None:
    """Compare baseline vs candidate model on the golden set. Exit 1 if the gate fails."""
    try:
        result = run_gate(load_golden(golden), load_policy(policy))
    except (GoldenSetError, PolicyError, BackendError) as e:
        _fail(str(e))
    html, js = write_outputs(result, out)
    _print_gate(result)
    typer.secho(f"→ {html}\n→ {js}", fg="green")
    if not result.passed:
        raise typer.Exit(1)


def _print_gate(result) -> None:
    color = "green" if result.passed else "red"
    typer.secho(
        f"Gate {result.verdict}: {result.baseline_label} → {result.candidate_label}",
        fg=color,
        bold=True,
    )
    for t in [*result.tags, result.overall]:
        mark = "✓" if t.passed else "✗"
        line = (
            f"  {mark} {t.tag:14} {t.baseline:5.1f} → {t.candidate:5.1f} "
            f"({t.delta:+.1f})  [{t.rule_text()}]"
        )
        typer.secho(
            line + ("" if t.passed else "  " + "; ".join(t.reasons)), fg=None if t.passed else "red"
        )
    reg = result.of_status("regressed")
    if reg:
        typer.echo(f"  Regressed cases: {', '.join(c.case.id for c in reg)}")
    for e in result.errors:
        typer.secho(f"  backend error: {e}", fg="yellow")


# ------------------------------------------------------------------------------ demo
@app.command("demo")
def demo(out: Path = typer.Option(Path("demo-output"), help="Output directory")) -> None:
    """Run everything on bundled fictional data with the mock model. No API keys needed."""
    from .demo import run_demo

    run_demo(out, echo=typer.echo, print_gate=_print_gate)


@app.command("schemas")
def schemas(out: Path = typer.Option(Path("docs/schemas"), help="Directory to write into")) -> None:
    """Export JSON Schemas for the register, golden set, gate policy and board-pack inputs."""
    from .schemas import export_schemas

    for p in export_schemas(out):
        typer.echo(f"→ {p}")


if __name__ == "__main__":  # pragma: no cover
    app()
