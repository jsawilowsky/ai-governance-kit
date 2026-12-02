# Register schema

The register is the single source of truth: one entry per AI use case, including vendor AI
features switched on inside existing software. YAML is the primary format. CSV is supported
for people who keep the register in a spreadsheet. JSON Schema: [`schemas/register.schema.json`](schemas/register.schema.json).

```yaml
firm: Example Firm (fictional)
as_of: 2026-09-30             # the date the register describes; checks and the board pack use it
use_cases:
  - id: UC-007                # ^UC-\d{3,}$, unique
    name: AML alert triage summariser
    description: Summarises alerts and prior case history for analysts.
    business_owner: Money Laundering Reporting Officer   # role titles, not names
    technical_owner: Financial Crime Technology Lead
    business_unit: Financial Crime Compliance
    vendor: Acme LLM Co
    model: acme-large-2
    deployment_type: rag      # assistant | rag | agent | embedded_vendor_feature
    data_classification: restricted   # public | internal | confidential | restricted
    user_population: {audience: internal, count: 60}  # internal | external | mixed
    decision_impact: assistive        # informational | assistive | consequential
    autonomy_level: human_decides     # human_decides | human_approves | human_monitors | autonomous
    status: production                # proposed | pilot | production | retired
    last_review_date: 2026-03-02      # optional
    review_cadence_days: 90           # required for pilot and production (7–730)
    linked_controls: [CTL-AC-02, CTL-LOG-01]
    linked_eval_suites: [aml-summary-golden-v1]
    risk_profile:                     # questionnaire answers not covered above; all optional
      affects_individuals_access_to: [none]   # credit | insurance | employment | essential_services | none
      can_take_external_actions: false
      outputs_reversible: true
      regulated_activity: true
      interacts_with_public_unlabelled: false
      generates_synthetic_media: false
      uses_biometrics: false
    tier_override:                    # optional
      tier: 2
      justification: Sandbox with synthetic data only until 2026-12-31
      approved_by: AI Risk Committee
    notes: ""
```

## Validation rules

- Unknown fields are rejected (catches typos like `owner:` for `business_owner:`).
- Error messages name the use case: `UC-007.deployment_type: Input should be 'assistant', …`.
- `review_cadence_days` is required for `pilot` and `production`.
- `none` cannot be combined with other access areas.
- Blank owners are treated as missing (and flagged by `GOV-001`/`GOV-002`).

## CSV format

Columns use dotted names for nested fields (`user_population.audience`,
`risk_profile.regulated_activity`). List fields are `;`-separated. Booleans accept
`true/false/yes/no/1/0`. `firm` and `as_of` go in a sidecar file `register.meta.yaml` next
to `register.csv`. `save_register()` writes both. Round-tripping YAML → CSV → YAML is lossless and covered by tests.

## Field guidance

- **Owners are roles.** People change jobs; accountability should not silently lapse.
- **Embedded vendor features count.** If the CRM vendor turned on an AI assistant, it is a use case.
- **`decision_impact` is about the effect, not the intent.** If staff routinely accept the
  output without checking, an "assistive" tool is closer to consequential. Say so in `notes`
  and consider an override upward.
- **`linked_eval_suites` names the golden set** used by the model-upgrade gate. A Tier 3–4
  use case without one cannot be gated, and `GOV-005` flags it.
