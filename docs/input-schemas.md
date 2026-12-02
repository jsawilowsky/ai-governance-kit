# Board-pack input schemas

`gov boardpack` needs only the register. Every other input is optional, and leaving one out
renders a clear "Not provided" note in that section instead of failing. Any optional file you
*do* pass must exist and validate. A typo in a path is an error, not a silent omission.

All JSON inputs carry a `schema_version` (currently `"1.0"`). **Unknown fields are ignored**,
so companion tools can add data without breaking the pack. Machine-readable JSON Schemas
are generated from the pydantic models in [`schemas/`](schemas/) (`gov schemas`).

## Controls assessment: `--controls summary.json`

Produced by an AI security controls assessment (a companion tool or a manual assessment).

```json
{
  "schema_version": "1.0",
  "source": "free text: tool name or assessor",
  "assessed_at": "2026-09-20",
  "framework": "optional: control framework used",
  "scope": "optional: what was assessed",
  "control_coverage": {"implemented": 41, "partial": 12, "missing": 7},
  "findings": [
    {
      "id": "SEC-2026-031",
      "title": "Support agent can email any external address",
      "severity": "critical",
      "status": "open",
      "use_case_ids": ["UC-004"],
      "owner": "Automation Engineering Lead",
      "due_date": "2026-10-15"
    }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `assessed_at` | yes | ISO date |
| `findings[].id`, `.title` | yes | |
| `findings[].severity` | yes | `critical` \| `high` \| `medium` \| `low` |
| `findings[].status` | yes | `open` \| `remediating` \| `accepted` \| `closed`. Only `open`/`remediating` count as open |
| `findings[].use_case_ids` | no | Register IDs; used to attach findings to use cases and decisions |
| `control_coverage` | no | Counts; shown in the appendix |

**Used for:** open critical/high findings on page one; Tier 4 risk-position decisions;
per-use-case findings in the appendix.

## ROI / spend audit: `--roi summary.json`

Produced by an AI ROI and spend audit (a companion tool or finance).

```json
{
  "schema_version": "1.0",
  "period": "2026-Q3",
  "currency": "USD",
  "total_spend": 1184000,
  "unattributed_spend": 69000,
  "by_use_case": [
    {"use_case_id": "UC-001", "spend": 214000, "value_estimate": 520000, "utilisation_pct": 71}
  ],
  "identified_waste": [
    {
      "description": "Code-assistant seats unused for 60+ days",
      "annualised_amount": 238000,
      "use_case_ids": ["UC-002"],
      "recommendation": "Reclaim idle seats"
    }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `period`, `total_spend` | yes | `period` is free text, shown as-is |
| `currency` | no | Default `USD`; used as a display prefix only |
| `by_use_case[]` | no | `spend` required per row; `value_estimate`, `utilisation_pct` nullable |
| `unattributed_spend` | no | Spend not mapped to a registered use case, often a shadow-AI signal |
| `identified_waste[]` | no | `description`, `annualised_amount` required |

**Used for:** the spend KPI, spend-by-tier bars, the waste list, and the "endorse spend
reduction" decision.

## Incident log: `--incidents incidents.csv`

```csv
id,date,use_case_id,severity,category,summary,status,regulator_notified,lessons_learned
INC-2026-007,2026-07-18,UC-004,high,data-disclosure,"Agent attached wrong client's statement",closed,pending,"Same-customer check"
```

| Column | Required | Values |
|---|---|---|
| `id`, `date`, `severity`, `summary` | yes | `severity`: `critical`/`high`/`medium`/`low` (case-insensitive) |
| `use_case_id` | no | Blank means an unregistered (shadow) tool |
| `status` | no | `open`/`investigating`/`contained`/`closed` (default `open`) |
| `regulator_notified` | no | `yes`/`no`/`pending` (default `no`). `pending` creates a board decision |
| `category`, `lessons_learned` | no | Free text |

Page one shows incidents dated within the quarter of the register's `as_of` date. The
appendix shows every incident per use case.

## Previous register: `--previous register_prev.yaml`

A copy of last quarter's register, in the same format as the current one. Used to show
use cases added, retired or removed, status changes and tier changes.

## Extra decisions: `--decisions decisions.yaml`

Management's own items for the "Decisions requested from the board" section. They are listed
before the auto-derived ones.

```yaml
decisions:
  - title: Approve the refreshed AI acceptable-use policy
    rationale: Annual refresh; adds agent guardrails and shadow-AI rules.
    options: [Approve, Approve with changes, Defer]
    recommendation: Approve
    use_case_ids: []
```
