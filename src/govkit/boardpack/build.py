"""Assemble the board pack view model and render it to HTML and Markdown."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, PackageLoader, select_autoescape

from .. import DISCLAIMER, __version__
from ..register.checks import Finding, run_checks
from ..register.models import Register, Status
from ..tiering.engine import TierResult, tier_use_case
from ..tiering.rules import TIER_LABELS
from .decisions import _money, derive_decisions
from .diff import RegisterDiff, diff_registers
from .inputs import BoardDecision, ControlsSummary, Incident, ROISummary

STATUSES = [Status.PRODUCTION, Status.PILOT, Status.PROPOSED, Status.RETIRED]


def quarter_of(d: date) -> tuple[str, date]:
    q = (d.month - 1) // 3 + 1
    start = date(d.year, 3 * (q - 1) + 1, 1)
    return f"Q{q} {d.year}", start


@dataclass
class BoardFinding:
    id: str
    severity: str
    title: str
    detail: str
    use_case_ids: list[str]
    source: str
    status: str = "open"
    owner: str | None = None
    due: str | None = None
    headline: str = ""

    def __post_init__(self) -> None:
        self.headline = self.headline or self.title


@dataclass
class BoardPack:
    firm: str
    period: str
    as_of: date
    generated: str
    inputs: dict[str, bool]
    register: Register
    tiers: dict[str, TierResult]
    kpis: list[dict[str, Any]]
    inventory: list[dict[str, Any]]
    diff: RegisterDiff
    findings: list[BoardFinding]
    all_findings: list[BoardFinding]
    register_findings: list[Finding]
    incidents_quarter: list[Incident] | None
    incidents_all: list[Incident] | None
    controls: ControlsSummary | None
    roi: ROISummary | None
    spend_by_tier: list[dict[str, Any]] | None
    decisions: list[BoardDecision]
    appendix: list[dict[str, Any]] = field(default_factory=list)
    disclaimer: str = DISCLAIMER
    version: str = __version__


def build_boardpack(
    register: Register,
    previous: Register | None = None,
    controls: ControlsSummary | None = None,
    roi: ROISummary | None = None,
    incidents: list[Incident] | None = None,
    extra_decisions: list[BoardDecision] | None = None,
    generated: str | None = None,
) -> BoardPack:
    tiers = {uc.id: tier_use_case(uc) for uc in register.use_cases}
    prev_tiers = {uc.id: tier_use_case(uc) for uc in previous.use_cases} if previous else None
    period, q_start = quarter_of(register.as_of)
    reg_findings = run_checks(register, tiers=tiers)

    # --- findings: register hygiene + security assessment, open critical/high only on page one
    findings: list[BoardFinding] = [
        BoardFinding(
            f.check_id,
            f.severity,
            f.title,
            f.detail,
            [f.use_case_id],
            "Register check",
            headline=f.headline,
        )
        for f in reg_findings
        if f.severity in ("critical", "high")
    ]
    if controls:
        for c in controls.findings:
            if c.is_open and c.severity in ("critical", "high"):
                findings.append(
                    BoardFinding(
                        c.id,
                        c.severity,
                        c.title,
                        "",
                        c.use_case_ids,
                        "Controls assessment",
                        c.status,
                        c.owner,
                        c.due_date.isoformat() if c.due_date else None,
                    )
                )
    sev_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: (sev_rank[f.severity], f.source != "Controls assessment", f.id))
    all_findings = [
        BoardFinding(
            f.check_id,
            f.severity,
            f.title,
            f.detail,
            [f.use_case_id],
            "Register check",
            headline=f.headline,
        )
        for f in reg_findings
    ]
    if controls:
        all_findings += [
            BoardFinding(
                c.id,
                c.severity,
                c.title,
                "",
                c.use_case_ids,
                "Controls assessment",
                c.status,
                c.owner,
                c.due_date.isoformat() if c.due_date else None,
            )
            for c in controls.findings
            if c.is_open
        ]
    all_findings.sort(key=lambda f: (sev_rank[f.severity], f.source != "Controls assessment", f.id))

    # --- inventory by tier x status
    inventory = []
    for t in (4, 3, 2, 1):
        row: dict[str, Any] = {"tier": t, "label": TIER_LABELS[t], "counts": {}, "total": 0}
        for s in STATUSES:
            n = sum(
                1
                for uc in register.use_cases
                if uc.status == s and tiers[uc.id].effective_tier == t
            )
            row["counts"][s.value] = n
            row["total"] += n
        inventory.append(row)

    live = [uc for uc in register.use_cases if uc.status in (Status.PILOT, Status.PRODUCTION)]
    live_high = [uc for uc in live if tiers[uc.id].effective_tier >= 3]

    incidents_q = None
    if incidents is not None:
        rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        incidents_q = sorted(
            (i for i in incidents if q_start <= i.date <= register.as_of),
            key=lambda i: (rank[i.severity], -i.date.toordinal()),
        )

    spend_by_tier = None
    if roi:
        totals = {t: 0.0 for t in (4, 3, 2, 1)}
        for s in roi.by_use_case:
            if s.use_case_id in tiers:
                totals[tiers[s.use_case_id].effective_tier] += s.spend
        spend_by_tier = [
            {
                "tier": t,
                "label": TIER_LABELS[t],
                "amount": a,
                "pct": (a / roi.total_spend * 100) if roi.total_spend else 0,
            }
            for t, a in totals.items()
        ]

    diff = diff_registers(previous, register, tiers, prev_tiers)

    crit = sum(1 for f in findings if f.severity == "critical")
    kpis: list[dict[str, Any]] = [
        {
            "label": "Live AI use cases",
            "value": str(len(live)),
            "note": f"{len(register.use_cases)} on register",
        },
        {"label": "Live at Tier 3–4", "value": str(len(live_high)), "note": "High or Critical"},
        {
            "label": "Critical / high findings",
            "value": str(len(findings)),
            "note": f"{crit} critical",
            "alert": crit > 0,
        },
    ]
    if incidents_q is not None:
        kpis.append(
            {
                "label": f"Incidents in {period}",
                "value": str(len(incidents_q)),
                "note": f"{sum(1 for i in incidents_q if i.severity in ('critical', 'high'))}"
                " high or critical",
            }
        )
    else:
        kpis.append({"label": "Incidents", "value": "n/a", "note": "Incident log not provided"})
    if roi:
        kpis.append(
            {
                "label": f"AI spend {roi.period}",
                "value": _money(roi.total_spend, roi.currency),
                "note": f"{_money(roi.total_waste, roi.currency)} annualised waste identified",
            }
        )
    else:
        kpis.append({"label": "AI spend", "value": "n/a", "note": "Spend audit not provided"})

    decisions = derive_decisions(register, tiers, reg_findings, controls, roi, incidents)
    if extra_decisions:
        decisions = list(extra_decisions) + decisions

    appendix = _appendix(register, tiers, reg_findings, controls, roi, incidents)

    return BoardPack(
        firm=register.firm,
        period=period,
        as_of=register.as_of,
        generated=generated or datetime.now().strftime("%Y-%m-%d %H:%M"),
        inputs={
            "previous register": previous is not None,
            "controls assessment": controls is not None,
            "ROI / spend audit": roi is not None,
            "incident log": incidents is not None,
        },
        register=register,
        tiers=tiers,
        kpis=kpis,
        inventory=inventory,
        diff=diff,
        findings=findings,
        all_findings=all_findings,
        register_findings=reg_findings,
        incidents_quarter=incidents_q,
        incidents_all=incidents,
        controls=controls,
        roi=roi,
        spend_by_tier=spend_by_tier,
        decisions=decisions,
        appendix=appendix,
    )


def _appendix(register, tiers, reg_findings, controls, roi, incidents) -> list[dict[str, Any]]:
    spend = {s.use_case_id: s for s in roi.by_use_case} if roi else {}
    rows = []
    order = sorted(
        register.use_cases,
        key=lambda u: (-tiers[u.id].effective_tier, STATUSES.index(u.status), u.id),
    )
    for uc in order:
        t = tiers[uc.id]
        rows.append(
            {
                "uc": uc,
                "tier": t,
                "next_review": uc.next_review_due(),
                "findings": [f for f in reg_findings if f.use_case_id == uc.id],
                "control_findings": [
                    c for c in controls.findings if uc.id in c.use_case_ids and c.is_open
                ]
                if controls
                else None,
                "spend": spend.get(uc.id),
                "incidents": [i for i in incidents if i.use_case_id == uc.id]
                if incidents
                else None,
            }
        )
    return rows


def _env() -> Environment:
    env = Environment(
        loader=PackageLoader("govkit.boardpack", "templates"),
        autoescape=select_autoescape(["html", "j2"], default_for_string=False),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["money"] = lambda v, cur="USD": _money(v, cur) if v is not None else "—"
    env.filters["pct"] = lambda v: f"{v:.0f}%" if v is not None else "—"
    return env


def render_html(pack: BoardPack) -> str:
    return _env().get_template("report.html.j2").render(p=pack)


def render_markdown(pack: BoardPack) -> str:
    env = _env()
    env.autoescape = False
    return env.get_template("report.md.j2").render(p=pack)


def write_boardpack(pack: BoardPack, out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / "boardpack.html"
    md_path = out / "boardpack.md"
    html_path.write_text(render_html(pack), encoding="utf-8")
    md_path.write_text(render_markdown(pack), encoding="utf-8")
    return html_path, md_path
