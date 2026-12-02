"""Register hygiene checks: the gaps a board or regulator would ask about first."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..tiering.engine import TierResult, tier_use_case
from .models import Register, Status

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class Finding:
    check_id: str
    severity: str  # critical | high | medium | low
    use_case_id: str
    title: str
    detail: str
    source: str = "register"
    short: str = ""

    @property
    def headline(self) -> str:
        return f"{self.title}: {self.short}" if self.short else self.title

    def sort_key(self) -> tuple[int, str, str]:
        return (SEVERITY_ORDER.get(self.severity, 9), self.use_case_id, self.check_id)


CHECK_DESCRIPTIONS = {
    "GOV-001": "Business owner missing",
    "GOV-002": "Technical owner missing",
    "GOV-003": "Review overdue",
    "GOV-004": "High-tier use case without linked controls",
    "GOV-005": "High-tier use case without linked eval suite",
    "GOV-006": "Production use case with no review on record",
    "GOV-007": "Review cadence too long for tier",
}

MAX_CADENCE_DAYS = {1: 365, 2: 180, 3: 90, 4: 90}


def run_checks(
    register: Register,
    today: date | None = None,
    tiers: dict[str, TierResult] | None = None,
) -> list[Finding]:
    today = today or register.as_of
    tiers = tiers or {uc.id: tier_use_case(uc) for uc in register.use_cases}
    findings: list[Finding] = []

    for uc in register.use_cases:
        if uc.status == Status.RETIRED:
            continue
        tier = tiers[uc.id].effective_tier
        live = uc.status in (Status.PILOT, Status.PRODUCTION)

        def add(check_id: str, severity: str, detail: str, short: str = "", _uc=uc) -> None:
            findings.append(
                Finding(
                    check_id, severity, _uc.id, CHECK_DESCRIPTIONS[check_id], detail, short=short
                )
            )

        if not uc.business_owner:
            add(
                "GOV-001",
                "high" if tier >= 3 else "medium",
                f"{uc.name} has no accountable business owner.",
                uc.name,
            )
        if not uc.technical_owner:
            add(
                "GOV-002",
                "high" if tier >= 3 and live else "medium",
                f"{uc.name} has no technical owner.",
                uc.name,
            )

        due = uc.next_review_due()
        if due is not None and live and due < today:
            days = (today - due).days
            add(
                "GOV-003",
                "high" if tier >= 3 else "medium",
                f"Review due {due.isoformat()}, {days} days overdue (Tier {tier}).",
                f"{uc.name}, {days} days",
            )

        if tier >= 3 and live and not uc.linked_controls:
            sev = "critical" if tier == 4 and uc.status == Status.PRODUCTION else "high"
            add(
                "GOV-004",
                sev,
                f"Tier {tier} use case in {uc.status.value} has no linked controls.",
                f"{uc.name} (Tier {tier}, {uc.status.value})",
            )
        if tier >= 3 and live and not uc.linked_eval_suites:
            sev = "critical" if tier == 4 and uc.status == Status.PRODUCTION else "high"
            add(
                "GOV-005",
                sev,
                f"Tier {tier} use case in {uc.status.value} has no linked evaluation suite, so a "
                "model upgrade cannot be gated.",
                f"{uc.name} (Tier {tier}, {uc.status.value})",
            )

        if uc.status == Status.PRODUCTION and uc.last_review_date is None:
            add(
                "GOV-006",
                "critical" if tier >= 3 else "high",
                f"{uc.name} is in production with no governance review on record.",
                uc.name,
            )

        if live and uc.review_cadence_days and uc.review_cadence_days > MAX_CADENCE_DAYS[tier]:
            add(
                "GOV-007",
                "low",
                f"Cadence of {uc.review_cadence_days} days exceeds the {MAX_CADENCE_DAYS[tier]}-day "
                f"maximum for Tier {tier}.",
                f"{uc.name}, {uc.review_cadence_days} days",
            )

    return sorted(findings, key=Finding.sort_key)
