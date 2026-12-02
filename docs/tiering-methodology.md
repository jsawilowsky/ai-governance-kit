# Tiering methodology

> **Not legal advice.** The EU AI Act and NIST AI RMF mappings in this kit are indicative,
> a starting point for a conversation with qualified counsel. Where we are not certain of
> a precise reference, the output says `TODO: verify` rather than guessing.

## Design principles

1. **Transparent over clever.** Tiers come from a short list of declarative rules, not a
   weighted score. Anyone can check a result by hand from this page.
2. **Every tier is explained.** Each result lists the rules that fired and the exact
   questionnaire answers that made them fire (`gov register tier register.yaml --id UC-004`).
3. **Floors, not sums.** Each rule sets a *minimum* tier. A use case's tier is the highest
   minimum set by any rule that fired. Adding a low-risk attribute can never lower a tier.
4. **Overrides are allowed, visible and attributed.** A `tier_override` needs a
   justification and an approver. Both the computed and the effective tier are reported.
5. **One questionnaire.** The intake CLI, the register fields and the rules share the same
   question keys (`src/govkit/tiering/questionnaire.py`), so what the business owner answers
   is exactly what the rules read.

## Tier scale

Tiers ascend in risk, as in cybersecurity tiering: **Tier 1 is the lowest, Tier 4 the highest.**

| Tier | Label | Minimum governance expectations |
|---|---|---|
| Tier 1 | Low | Register entry and named owner. Annual review. |
| Tier 2 | Moderate | Owner sign-off, basic evals before launch, usage logging. Review every 6 months. |
| Tier 3 | High | Risk committee approval, linked controls and eval suite, human-oversight design, model-upgrade gate. Quarterly review. |
| Tier 4 | Critical | Board-visible. Everything in Tier 3, plus independent validation, incident playbook, kill switch and named accountable executive. Quarterly review minimum. |

## The questionnaire

| Answer key | Question | Options | Stored in register at |
|---|---|---|---|
| `deployment_type` | How is the AI deployed? | assistant, rag, agent, embedded_vendor_feature | `deployment_type` |
| `data_classification` | What is the most sensitive data the system can see or produce? | public, internal, confidential, restricted | `data_classification` |
| `audience` | Who uses it, or receives its outputs directly? | internal, external, mixed | `user_population.audience` |
| `user_count` | Roughly how many people use it or receive its outputs? | int | `user_population.count` |
| `decision_impact` | What role do its outputs play in decisions? | informational, assistive, consequential | `decision_impact` |
| `autonomy_level` | Who is in control of acting on the output? | human_decides, human_approves, human_monitors, autonomous | `autonomy_level` |
| `access_areas` | Can the output affect an individual's access to any of these? | credit, insurance, employment, essential_services, none | `risk_profile.affects_individuals_access_to` |
| `can_take_external_actions` | Can it take actions in other systems (send email, move money, change records)? | bool | `risk_profile.can_take_external_actions` |
| `outputs_reversible` | If it gets something wrong, can the effect be cheaply and fully reversed? | bool | `risk_profile.outputs_reversible` |
| `regulated_activity` | Is it used in a regulated activity (advice, lending, KYC/AML, trading, reporting)? | bool | `risk_profile.regulated_activity` |
| `interacts_with_public_unlabelled` | Could members of the public interact with it without being told it is AI? | bool | `risk_profile.interacts_with_public_unlabelled` |
| `generates_synthetic_media` | Does it generate synthetic audio, images or video of people? | bool | `risk_profile.generates_synthetic_media` |
| `uses_biometrics` | Does it process biometric data (face, voice print, fingerprint) to identify or categorise people? | bool | `risk_profile.uses_biometrics` |

## The rules

Every use case starts at Tier 1. Each rule below that fires raises the floor.

| Rule | Sets at least | Fires when | Why |
|---|---|---|---|
| R401 | Tier 4 (Critical) | Consequential decisions without a human approving each one: decision_impact is consequential **and** autonomy_level is one of human_monitors, autonomous | Errors reach customers, counterparties or the balance sheet before anyone can stop them. |
| R402 | Tier 4 (Critical) | Consequential decisions about individuals' access to credit, insurance, employment or essential services: access_areas is not none **and** decision_impact is consequential | Closest to the EU AI Act Annex III high-risk areas; discrimination and consumer-duty exposure. |
| R403 | Tier 4 (Critical) | Agent that can act in other systems while holding restricted data: can_take_external_actions is yes **and** data_classification is restricted **and** autonomy_level is one of human_monitors, autonomous | Prompt injection or a planning error can move restricted data or money with no natural checkpoint. |
| R404 | Tier 4 (Critical) | Biometric identification or categorisation of people: uses_biometrics is yes | Some biometric uses are prohibited or high-risk under the EU AI Act and heavily regulated elsewhere. |
| R301 | Tier 3 (High) | Assists decisions about individuals' access to credit, insurance, employment or essential services: access_areas is not none **and** decision_impact is assistive | Even advisory outputs shape outcomes for individuals; bias and explainability matter. |
| R302 | Tier 3 (High) | Consequential decisions with a human approving: decision_impact is consequential **and** autonomy_level is one of human_decides, human_approves | Human approval mitigates but does not remove automation bias at volume. |
| R303 | Tier 3 (High) | Takes actions in other systems with no per-action approval: can_take_external_actions is yes **and** autonomy_level is one of human_monitors, autonomous | Tool-using agents fail in new ways: loops, wrong recipients, runaway cost. |
| R304 | Tier 3 (High) | External users exposed to confidential or restricted data: audience is one of external, mixed **and** data_classification is one of confidential, restricted | Cross-customer disclosure and data-leak risk sit directly with clients. |
| R305 | Tier 3 (High) | Processes restricted data: data_classification is restricted | Client PII, account data, MNPI or privileged material. |
| R306 | Tier 3 (High) | Irreversible effects from decision-relevant outputs: outputs_reversible is no **and** decision_impact is one of assistive, consequential | When mistakes cannot be unwound, prevention has to carry the full load. |
| R307 | Tier 3 (High) | Used in a regulated activity to support decisions: regulated_activity is yes **and** decision_impact is one of assistive, consequential | Existing regulatory obligations (suitability, model risk, record-keeping) attach. |
| R201 | Tier 2 (Moderate) | Processes confidential data: data_classification is confidential | Leakage via prompts, logs or vendor retention. |
| R202 | Tier 2 (Moderate) | External or mixed audience: audience is one of external, mixed | Outputs reach people outside the firm; reputational exposure. |
| R203 | Tier 2 (Moderate) | Public may not know they are dealing with AI: interacts_with_public_unlabelled is yes | Transparency obligations (EU AI Act Art. 50) and conduct risk. |
| R204 | Tier 2 (Moderate) | Generates synthetic media of people: generates_synthetic_media is yes | Deepfake labelling obligations and impersonation misuse. |
| R205 | Tier 2 (Moderate) | Agentic deployment: deployment_type is agent | Multi-step planning and tool use widen the failure surface, even when supervised. |
| R206 | Tier 2 (Moderate) | Large user population (1,000+): user_count ≥ 1000 | Small error rates become many incidents at scale. |
| R207 | Tier 2 (Moderate) | Assistive outputs acted on without per-item human review: decision_impact is assistive **and** autonomy_level is one of human_monitors, autonomous | Monitoring after the fact catches patterns, not individual errors. |

The rule IDs encode the tier they set (R4xx sets Tier 4). The test suite checks that every
rule is exercised by at least one row of the table-driven tests, and that this page lists
every rule.

## Indicative EU AI Act mapping

| Trigger | Indicative category | References surfaced |
|---|---|---|
| Biometric processing | Prohibited-practice screen required | Art. 5 (prohibited practices); Annex III point 1 (biometrics) |
| Access to credit and assistive/consequential decisions | Likely high-risk | Annex III point 5(b), creditworthiness of natural persons (with fraud-detection carve-out); Art. 26 deployer obligations |
| Access to insurance | Likely high-risk | Annex III point 5(c): **life and health insurance only**; other lines are not listed |
| Access to employment | Likely high-risk | Annex III point 4 |
| Access to essential services | Likely high-risk | Annex III point 5(a): public assistance benefits. **TODO: verify** whether a private-sector service is in scope |
| Public may not know it is AI, or external conversational use | Transparency obligations | Art. 50(1) |
| Synthetic media | Transparency obligations | Art. 50(2)/(4) |
| None of the above | Minimal risk | n/a |

Every high-risk indication also carries a note on the **Art. 6(3)** derogation, marked
`TODO: verify` because whether it applies is fact-specific. Every result carries a note that
general-purpose AI model obligations (Chapter V) fall mainly on providers, so a firm that
only deploys a vendor model is usually a deployer. The firm's actual role per use case is
also marked `TODO: verify`.

This mapping does **not** cover: dates of application and transitional periods, sector
regulators' own expectations (e.g. model-risk guidance), national implementation, or
jurisdictions outside the EU.

## Indicative NIST AI RMF focus

All four functions (GOVERN, MAP, MEASURE, MANAGE) apply to every AI system. The kit
highlights where to focus:

- Every use case: GOVERN 1.6 (AI system inventory, which is the register itself) and MAP 1.1 (context and purpose).
- Tier 2+: MEASURE (pre-deployment evaluation of trustworthiness characteristics).
- Tier 3+: MANAGE (post-deployment monitoring).
- Conditional suggestions for privacy (confidential/restricted data), fairness (access areas),
  third-party risk (embedded vendor features) and security (agents/external actions).

Subcategory IDs we have not verified against the published framework text are marked
`TODO: verify ID`. NIST AI 600-1 (the Generative AI Profile) is suggested for generative use cases.

## Register hygiene checks

| Check | Fires when | Severity |
|---|---|---|
| GOV-001 | No business owner | high at Tier 3+, else medium |
| GOV-002 | No technical owner | high at Tier 3+ when live, else medium |
| GOV-003 | Pilot/production use case past its next review date | high at Tier 3+, else medium |
| GOV-004 | Tier 3+ pilot/production use case with no linked controls | critical at Tier 4 production, else high |
| GOV-005 | Tier 3+ pilot/production use case with no linked eval suite | critical at Tier 4 production, else high |
| GOV-006 | Production use case with no review on record | critical at Tier 3+, else high |
| GOV-007 | Review cadence longer than the tier maximum (365/180/90/90 days) | low |

`gov register validate` exits non-zero on any critical or high finding (`--strict` for any finding).

## Limitations

- The rules encode a reasonable default for a regulated financial-services firm. Other
  sectors should review the thresholds (for example, the 1,000-user trigger) and the access areas.
- A questionnaire is only as good as its answers. Business owners tend to under-report
  autonomy and data sensitivity. Pair intake with a short review by the AI governance lead.
- Tiering describes inherent risk. It does not net off controls. Use the controls
  assessment and the board pack to show residual position.
