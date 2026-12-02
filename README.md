# ai-governance-kit

**Most AI governance lives in a policy PDF nobody opens. Boards need a living inventory of
AI use cases, a one-page view of where the risk is, and evidence that controls actually run.**

This kit is the operational layer between AI policy and the boardroom. It covers:

- a validated **use-case register**
- **transparent risk tiering**, mapped indicatively to the EU AI Act and NIST AI RMF
- a quarterly **board pack** with an explicit *Decisions requested from the board* section
- a **model-upgrade regression gate** for CI
- an **AI incident tabletop kit** for boards, executives and family offices

It is written for general counsel, chief risk officers, boards and the teams who support them.

![Board pack, page one](docs/img/boardpack-page1.png)

*Page one of the generated board pack for the fictional Quillfeather Financial Group. It is
self-contained HTML that prints to a single A4 page. Every name and number is invented.*

## Quickstart

```bash
git clone https://github.com/jsawilowsky/ai-governance-kit && cd ai-governance-kit
pip install -e .          # Python 3.11+; a virtualenv is recommended
gov demo                  # ~1 second, offline, no API keys
```

`gov demo` writes `demo-output/boardpack/boardpack.html` (open it and print to PDF),
`boardpack.md`, and `demo-output/gate/gate_report.html`.

## What's in the kit

### 1. Use-case register and risk tiering

One YAML (or CSV) entry per AI use case, including AI features vendors switch on inside
existing software. Each entry is validated with pydantic and has these fields:

- owners, vendor and model, deployment type
- data classification, user population, decision impact, autonomy level
- status, review dates, and linked controls and eval suites

```bash
gov register validate register.yaml          # schema + hygiene checks; exit 1 on critical/high
gov register tier register.yaml --id UC-005  # tier, the answers that drove it, framework mapping
gov register intake register.yaml            # add a use case through the questionnaire
```

**Tiering** uses 18 declarative rules on a 4-tier ascending scale: Tier 1 Low to Tier 4
Critical. Each rule sets a minimum tier, and the highest one wins. Every result shows which
rules fired and which answers fired them:

```
UC-005  Tier 3 (High)      Credit memo drafting assistant
    R301 (≥T3) Assists decisions about individuals' access to credit, insurance, employment or essential services
        because access_areas = credit; decision_impact = assistive
    R305 (≥T3) Processes restricted data
        because data_classification = restricted
    EU AI Act (indicative): likely high-risk
      - Annex III point 5(b): creditworthiness assessment / credit scoring of natural persons ...
```

**Hygiene checks** flag the issues a regulator or auditor asks about first:

- missing owners
- overdue reviews
- Tier 3–4 use cases with no linked controls or eval suite
- production systems with no review on record

Details: [tiering methodology](docs/tiering-methodology.md) · [register schema](docs/register-schema.md)

### 2. Board pack generator

```bash
gov boardpack --register register.yaml \
  [--previous last_quarter.yaml] [--controls controls_summary.json] \
  [--roi roi_summary.json] [--incidents incidents.csv] [--decisions decisions.yaml]
```

**Page one** answers what a board needs to know in one sheet:

- AI inventory by tier and status, and changes since last quarter
- open critical and high findings
- incidents
- AI spend and identified waste
- **Decisions requested from the board**, each with options and a management recommendation

Decisions are derived from the data. Examples: a risk position on a Tier 4 system with open
critical findings, approval to pilot a proposed use case that is likely high-risk, endorsing
spend reductions, and a pending regulator-notification call.

Behind page one are **decision briefs**, a full findings table, and a **per-use-case appendix**
that shows why each use case sits in its tier.

The output is self-contained HTML with no CDNs or external fonts, and prints cleanly. A
Markdown copy suits board portals and email. **Every input except the register is optional.**
A missing input renders as "Not provided" rather than breaking the pack.

### 3. Model-upgrade regression gate

*A model upgrade is a deployment, so it needs a gate.* The gate runs a golden set against the
current and the proposed model, compares results per tag, and exits non-zero if any agreed
threshold is breached. Example thresholds: "no tag may drop more than 3 points" and
"PII handling may not drop at all".

```bash
gov gate run --golden golden_set.yaml --policy gate_policy.yaml
```

- **Scorers:** exact, contains, regex, JSON-schema validity, numeric tolerance, and an
  LLM-as-judge scorer that is **off by default**.
- **Backends:**
  - a deterministic mock, for CI and demos
  - any OpenAI-compatible endpoint
  - the Anthropic Messages API

  Keys are read only from environment variables.
- **Report:** a self-contained HTML diff that shows every regressed case side by side, plus a JSON result for audit.

![Gate report](docs/img/gate-report.png)

The demo candidate is built to fail. It fixes one known miss but quotes a superseded fee,
miscalculates a capped refund and **repeats a client's Social Security number**. Accuracy is
flat (87.5 → 87.5) because one case improved and another regressed. The gate catches the
regression because it looks at cases, not just averages.

Details: [regression gate](docs/regression-gate.md) · [example GitHub Actions workflow](.github/workflows/model-upgrade-gate.example.yml)

### 4. AI incident tabletop kit

Six ready-to-run exercises in Markdown. Each one has:

- a setup
- timed injects (T+0, T+15m, T+2h…)
- discussion questions split for **board**, **C-suite** and **IT/security**
- *what good looks like*
- related controls

| # | Scenario |
|---|---|
| 1 | A customer-support agent emails one customer's data to another |
| 2 | A voice-cloned executive requests an urgent wire, with a **family-office variant** (principal, chief of staff, bookkeeper) |
| 3 | A poisoned vendor document in the RAG corpus steers answers |
| 4 | A model version change silently degrades an AML workflow |
| 5 | A shadow AI tool used by a deal team leaks confidential documents |
| 6 | A runaway agent loop drives a large unexpected API bill |

The kit also includes a [facilitator guide](tabletop/facilitator-guide.md), an
[after-action review template](tabletop/templates/after-action-review.md), and an
[AI incident response runbook template](tabletop/templates/ai-incident-response-runbook.md).
Start at [tabletop/README.md](tabletop/README.md).

## How it uses outputs from companion tools

The board pack is the convergence point. It reads three documented, versioned contracts:

| Input | Typical producer | What it adds to the pack |
|---|---|---|
| `controls_summary.json` | An AI security controls assessment | Open critical and high findings, mapped to use cases; Tier 4 risk-position decisions |
| `roi_summary.json` | An AI ROI / spend audit | Spend by tier, utilisation, identified waste, the spend-reduction decision |
| `incidents.csv` | Incident management / GRC export | Quarter's incidents, regulator-notification decisions, per-use-case history |

Unknown fields are ignored, so producers can add data without breaking the pack. Any tool,
or a spreadsheet export, that writes these shapes works.
Schemas: [docs/input-schemas.md](docs/input-schemas.md) and JSON Schema files in
[docs/schemas/](docs/schemas/). Regenerate them with `gov schemas`.

## Methodology

- **Transparent over clever.** Tiering is a short rule table with no weights or scores.
  Anyone can check a result by hand, and every rule is documented and covered by
  table-driven tests.
- **The register is the system of record.** The board pack, the hygiene checks and the gate
  all read from it. Tabletop actions become findings against register entries, so they
  surface again next quarter.
- **Boards decide; management triages.** Page one ends in decisions with options and a
  recommendation, not a list of issues.
- **Controls must be evidenced.** A Tier 3–4 use case without a linked eval suite is
  flagged, because a model change to it can't be gated.

## Limitations

- **Not legal advice.** The EU AI Act and NIST AI RMF mappings are indicative.
  References we have not verified are marked `TODO: verify` rather than guessed. They do
  not cover dates of application, national implementation, sector-regulator expectations or
  non-EU regimes.
- **Inherent, not residual, risk.** Tiers describe the use case, not how well it is
  controlled. Residual position comes from the controls assessment and findings.
- **The rules are a default for regulated financial services.** Review thresholds such as
  the 1,000-user trigger and the access areas for other sectors.
- **A questionnaire is only as good as its answers.** Pair intake with a short review.
- **A gate is only as good as its golden set.** Small sets give coarse scores: one case in
  a four-case tag is 25 points. Build sets from incidents and near-misses, and grow them over time.
- **The LLM-as-judge scorer adds cost and variance.** Keep safety-critical checks deterministic.

## Project layout

```
src/govkit/
  register/     models, YAML/CSV I/O, hygiene checks, interactive intake
  tiering/      questionnaire, rule table, engine, EU AI Act / NIST AI RMF mapping
  boardpack/    optional-input loaders, quarter diff, decisions, HTML/Markdown templates
  gate/         golden-set schema, scorers, thresholds, runner, backends, HTML report
  data/demo/    fictional register, prior quarter, controls, ROI, incidents, golden set
docs/           methodology, schemas, gate guide, control catalogue
tabletop/       six scenarios, facilitator guide, AAR and runbook templates
tests/          pytest suite (mock backend only)
```

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest
```

CI runs lint, tests and `gov demo` on Python 3.11–3.13 using only the mock backend.

## Licence

MIT © 2026 Jack Sawilowsky. All organisations, people, vendors, models and figures in the
demo data and scenarios are fictional. Any resemblance to real entities is coincidental.
