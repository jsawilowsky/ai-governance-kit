# AI incident response runbook: [organisation]

> Template. Replace bracketed text, then exercise it at least annually with the tabletop
> scenarios. Use this runbook alongside the firm's main incident, data-breach and crisis
> plans, not instead of them. It covers the parts that are specific to AI.

| | |
|---|---|
| Owner | [role, e.g. Chief Risk Officer] |
| Version / approved | [v1.0 / date / approving committee] |
| Next review | [date] |

## 1. What counts as an AI incident

An event where an AI system, or AI used against us, causes or could plausibly cause:

- disclosure of confidential or personal data (including to another client)
- financial loss, an erroneous transaction or unauthorised spend
- harmful, misleading or non-compliant output reaching clients or the public
- degraded quality in a regulated or decision-relevant process
- use of unsanctioned AI tools with confidential data
- impersonation of our people or brand using synthetic media

Near-misses are recorded the same way.

## 2. Severity

| Severity | Examples | Notify | Within |
|---|---|---|---|
| **Critical** | Client data disclosed externally; payment loss; Tier 4 system acting outside guardrails; media or regulator aware | CEO, CRO, GC, DPO; board chair | 1 hour |
| **High** | Tier 3 quality failure affecting decisions; confidential data in an unsanctioned tool; spend > [X] | CRO, GC, business owner | 4 hours |
| **Medium** | Contained output errors; spend anomaly within cap; policy breach without exposure | Business owner, AI governance lead | 1 business day |
| **Low** | Isolated errors caught by review | Use-case owner; record in log | Next review |

## 3. Roles

| Role | Who (primary / deputy) | Authority |
|---|---|---|
| Incident lead | [ ] / [ ] | Coordinates the response; can call in any function |
| **System suspender** | [ ] / [ ] | **May switch any AI system to degraded or off without further approval, 24/7** |
| Business owner of the use case | from register | Decides on degraded-mode operations and customer remediation |
| DPO / privacy | [ ] / [ ] | Personal-data breach assessment and notification |
| Legal / GC | [ ] / [ ] | Regulatory, contractual and litigation position |
| Communications | [ ] / [ ] | Client, staff and media statements |
| Vendor manager | [ ] / [ ] | Vendor escalation, log and evidence requests |
| Scribe | [ ] | Timeline and decisions log |

## 4. First hour checklist

1. ☐ **Contain:** switch the system to its pre-defined degraded mode (see section 6) or off. Record who and when.
2. ☐ **Preserve evidence:** freeze prompt, response, retrieval and tool-call logs. Snapshot the model version, system prompt, configuration and corpus. Preserve any synthetic media received.
3. ☐ **Classify** severity (section 2) and notify per the table.
4. ☐ **Scope:** identify affected users, clients, transactions and time window from logs.
5. ☐ **Stop the spread:** check other use cases sharing the same model, corpus, pipeline, credentials or account.
6. ☐ **Start the decision log:** every decision, by whom, when, and the rationale.

## 5. AI-specific investigation questions

- Which **model version, prompt and configuration** were live? Did any change recently (ours or the vendor's)?
- What **content** did the system retrieve or rely on? Where did that content come from?
- What **actions** did it take (tools, emails, payments), and with whose permissions?
- Would the use case's **golden set** have caught this? Add a case now.
- Was the **human-oversight design** followed? Did it work?
- Is this a known failure mode documented in the register or the vendor documentation?

## 6. Degraded modes (fill in per Tier 3–4 use case)

| Use case | Degraded mode | How to switch | Who can switch | Capacity impact |
|---|---|---|---|---|
| e.g. UC-004 support agent | Draft-only; humans send | Feature flag `agent.autosend=false` | System suspender | +1,100 emails/day to human queue |
| | | | | |

## 7. Notification decision tree

1. Personal data involved? → DPO assessment against data-protection breach criteria and deadlines.
2. Regulated activity affected? → Compliance assessment of supervisory notification.
3. Client contractual obligations (confidentiality, MNPI, SLAs)? → Legal.
4. Insurance (cyber, crime, PI)? → Notify per policy conditions, often "as soon as practicable".
5. Vendor involved? → Formal notice under the contract; request logs and cooperation.

Record each decision, including decisions **not** to notify, with the rationale.

## 8. Recovery and return to service

- Root cause identified and fixed. Fixes are tested with new golden-set cases.
- For Tier 3–4: independent validation sign-off before full service resumes.
- Business owner approves the return to service. The register entry is updated (review date, linked controls).

## 9. After the incident

- After-action review within 10 business days (template in `tabletop/templates/`).
- Record the incident in the incident log CSV so it appears in the board pack.
- Update this runbook.
