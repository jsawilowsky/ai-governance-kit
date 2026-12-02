"""Derive the "Decisions requested from the board" section.

Boards decide; they do not triage. Each auto-derived item below is a decision only the
board (or its risk committee) should take, with options and a management recommendation.
Management can add or replace items with a decisions.yaml file.
"""

from __future__ import annotations

from ..register.checks import Finding
from ..register.models import Register, Status
from ..tiering.engine import TierResult
from .inputs import BoardDecision, ControlsSummary, Incident, ROISummary


def _money(amount: float, currency: str) -> str:
    if amount >= 1_000_000:
        return f"{currency} {amount / 1_000_000:.1f}m"
    if amount >= 1_000:
        return f"{currency} {amount / 1_000:.0f}k"
    return f"{currency} {amount:,.0f}"


def derive_decisions(
    register: Register,
    tiers: dict[str, TierResult],
    findings: list[Finding],
    controls: ControlsSummary | None,
    roi: ROISummary | None,
    incidents: list[Incident] | None,
) -> list[BoardDecision]:
    out: list[BoardDecision] = []

    # 1. Tier 4 live use cases carrying critical/high open issues: continue, constrain or pause.
    for uc in register.use_cases:
        if uc.status not in (Status.PILOT, Status.PRODUCTION):
            continue
        if tiers[uc.id].effective_tier < 4:
            continue
        issues = [
            f"{f.check_id} {f.title}"
            for f in findings
            if f.use_case_id == uc.id and f.severity in ("critical", "high")
        ]
        if controls:
            issues += [
                f"{c.id} {c.title}"
                for c in controls.findings
                if uc.id in c.use_case_ids and c.is_open and c.severity in ("critical", "high")
            ]
        if not issues:
            continue
        out.append(
            BoardDecision(
                title=f"Risk position on {uc.name} ({uc.id}, Tier 4, {uc.status.value})",
                rationale=f"{len(issues)} critical/high issue(s) open: "
                + "; ".join(issues[:4])
                + ("…" if len(issues) > 4 else ""),
                options=[
                    "Continue with conditions: named remediation dates, interim manual controls",
                    "Restrict scope (e.g. drafts only, lower limits) until remediated",
                    "Pause the use case",
                ],
                recommendation="Restrict scope until critical items are closed; re-report next quarter"
                if uc.status == Status.PRODUCTION
                else "Hold at pilot; no expansion until controls and evals are linked",
                use_case_ids=[uc.id],
                source="auto: Tier 4 with critical/high open issues",
            )
        )

    # 2. Proposed use cases that would land in Tier 3-4: approve to pilot or not.
    proposed_high = [
        uc
        for uc in register.use_cases
        if uc.status == Status.PROPOSED and tiers[uc.id].effective_tier >= 3
    ]
    if proposed_high:
        names = ", ".join(f"{u.name} ({u.id}, {tiers[u.id].label})" for u in proposed_high)
        likely_hr = [
            u.id for u in proposed_high if tiers[u.id].eu_ai_act.category == "likely high-risk"
        ]
        rationale = f"Proposed high-tier use cases awaiting approval to pilot: {names}."
        if likely_hr:
            rationale += (
                f" Indicatively EU AI Act high-risk: {', '.join(likely_hr)} "
                "(legal review required)."
            )
        out.append(
            BoardDecision(
                title="Approval to pilot proposed high-tier use cases",
                rationale=rationale,
                options=[
                    "Approve to pilot subject to Tier 3/4 entry criteria",
                    "Defer pending legal review",
                    "Decline",
                ],
                recommendation="Defer until legal review of the indicative EU AI Act classification "
                "and linked controls/evals are in place"
                if likely_hr
                else "Approve subject to Tier 3/4 entry criteria",
                use_case_ids=[u.id for u in proposed_high],
                source="auto: proposed Tier 3-4",
            )
        )

    # 3. Identified waste.
    if roi and roi.identified_waste:
        out.append(
            BoardDecision(
                title=f"Endorse {_money(roi.total_waste, roi.currency)} annualised AI spend reduction",
                rationale=f"{len(roi.identified_waste)} waste items identified in the {roi.period} spend "
                "audit: "
                + "; ".join(w.description for w in roi.identified_waste[:3])
                + ("…" if len(roi.identified_waste) > 3 else ""),
                options=[
                    "Endorse all recommendations",
                    "Endorse selectively",
                    "Request more detail",
                ],
                recommendation="Endorse all; management to report realised savings next quarter",
                use_case_ids=sorted({i for w in roi.identified_waste for i in w.use_case_ids}),
                source="auto: ROI audit",
            )
        )

    # 4. Regulatory notification still pending.
    if incidents:
        pending = [i for i in incidents if i.regulator_notified == "pending"]
        for inc in pending:
            out.append(
                BoardDecision(
                    title=f"Regulatory notification position for {inc.id}",
                    rationale=f"{inc.severity.title()} {inc.category} incident on {inc.date.isoformat()}"
                    f": {inc.summary}. Notification assessment is still pending.",
                    options=[
                        "Notify proactively",
                        "Do not notify; record rationale",
                        "Delegate decision to risk committee with a deadline",
                    ],
                    recommendation="Delegate to risk committee with a 10-business-day deadline and "
                    "external counsel input",
                    use_case_ids=[inc.use_case_id] if inc.use_case_id else [],
                    source="auto: incident log",
                )
            )
    return out
