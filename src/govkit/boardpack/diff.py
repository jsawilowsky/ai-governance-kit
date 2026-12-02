"""Quarter-over-quarter register changes."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..register.models import Register, Status
from ..tiering.engine import TierResult


@dataclass
class Change:
    use_case_id: str
    name: str
    kind: str  # added | retired | removed | status | tier
    detail: str
    short: str = ""

    def __post_init__(self) -> None:
        self.short = self.short or self.detail


@dataclass
class RegisterDiff:
    previous_as_of: str | None
    changes: list[Change] = field(default_factory=list)

    def of_kind(self, kind: str) -> list[Change]:
        return [c for c in self.changes if c.kind == kind]

    @property
    def available(self) -> bool:
        return self.previous_as_of is not None


def diff_registers(
    previous: Register | None,
    current: Register,
    current_tiers: dict[str, TierResult],
    previous_tiers: dict[str, TierResult] | None,
) -> RegisterDiff:
    if previous is None or previous_tiers is None:
        return RegisterDiff(previous_as_of=None)
    out = RegisterDiff(previous_as_of=previous.as_of.isoformat())
    prev = {u.id: u for u in previous.use_cases}
    cur = {u.id: u for u in current.use_cases}

    for uc_id, uc in cur.items():
        if uc_id not in prev:
            out.changes.append(
                Change(
                    uc_id,
                    uc.name,
                    "added",
                    f"New {uc.status.value} use case, {current_tiers[uc_id].label}",
                    f"{uc.status.value}, Tier {current_tiers[uc_id].effective_tier}",
                )
            )
            continue
        before = prev[uc_id]
        if before.status != uc.status:
            kind = "retired" if uc.status == Status.RETIRED else "status"
            out.changes.append(
                Change(uc_id, uc.name, kind, f"{before.status.value} → {uc.status.value}")
            )
        t0, t1 = previous_tiers[uc_id].effective_tier, current_tiers[uc_id].effective_tier
        if t0 != t1:
            direction = "up" if t1 > t0 else "down"
            out.changes.append(
                Change(
                    uc_id,
                    uc.name,
                    "tier",
                    f"Tier {t0} → Tier {t1} ({direction}); now driven by "
                    f"{', '.join(f.rule.id for f in current_tiers[uc_id].deciding_rules) or 'baseline'}",
                    f"Tier {t0} → {t1}",
                )
            )
    for uc_id, uc in prev.items():
        if uc_id not in cur:
            out.changes.append(Change(uc_id, uc.name, "removed", "Removed from register"))

    order = {"added": 0, "tier": 1, "status": 2, "retired": 3, "removed": 4}
    out.changes.sort(key=lambda c: (order[c.kind], c.use_case_id))
    return out
