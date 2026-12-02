# Scenario 6: A runaway agent loop drives a large unexpected API bill

**Duration:** 45–60 minutes · **Register use case:** UC-013 Treasury cash-forecast agent (Tier 3, pilot)
**Exercise objective:** Test financial and operational guardrails on agentic systems, and
how quickly the firm notices and stops an AI system that is technically "working".

## Setup

The treasury cash-forecast agent runs overnight. It pulls balances, calls a market-data API,
builds the liquidity forecast and proposes inter-account sweeps for morning approval. It runs
on the firm's model API account, which has a monthly invoice and no per-day limit. Alerts on
API spend go to a shared finance mailbox. The pilot was approved with a USD 6,000 monthly budget.

## Injects

| Time | Inject |
|---|---|
| **T+0** (Fri 23:10) | The market-data API starts returning intermittent errors after a provider change. The agent's planning loop retries, re-plans and re-fetches all its context on each attempt. |
| **T+2h** | Spend on the model API reaches USD 4,000 for the night. A spend alert email goes to the finance mailbox. Nobody reads it at the weekend. |
| **T+30h** (Sun 05:00) | Cumulative spend reaches USD 61,000. The model provider throttles the account. **Every** AI use case on the shared account, including the retail chatbot, starts failing. |
| **T+31h** | The contact-centre duty manager reports the chatbot is down. The on-call engineer traces the problem to the treasury agent but has no authority over treasury systems and no runbook for it. |
| **T+2d** (Mon) | Treasury arrives to find no forecast. The provider says the charges are valid. The CFO asks how a pilot with a USD 6,000 budget spent ten times that in a weekend, and whether anything else could do the same. |

## Discussion questions

### Board

1. Are there spending limits on autonomous systems that the board would recognise as controls?
2. How many AI systems share infrastructure in a way that lets one failure take down others?
3. What other costs, beyond API spend, could an autonomous system run up without approval?

### C-suite

1. Who should have been alerted, and who had the authority to stop the agent at 01:00 on Saturday?
2. Do we negotiate with the provider, absorb the cost, or claim from the market-data provider?
3. Was it right to approve a pilot without hard caps? Who signed off the guardrails?

### IT / security

1. Where should circuit breakers sit: in the agent, in an API gateway, or at the provider?
2. Why did a dependency error turn into unbounded spend? What does the retry and re-plan logic look like?
3. Can we isolate accounts or keys per use case so one runaway can't throttle others?
4. Do we have per-run token and cost telemetry by use case?

## What good looks like

- **Hard caps** per run, per day and per use case (tokens and currency), enforced outside the agent so a bug can't override them. Agents stop after N consecutive tool errors and page a named owner.
- **Isolation:** separate API keys or projects per Tier 3–4 use case, with rate limits that protect client-facing services.
- Spend alerts route to an on-call person with authority to stop the system, not a shared mailbox.
- The incident goes into the ROI and spend audit, and "unbudgeted agent spend" appears in the board pack's waste section until fixed.
- Before agents leave pilot, the gate includes failure-injection cases (dependency down, malformed responses).

## Related controls

CTL-COST-01 spend caps and circuit breakers · CTL-HO-02 agent action guardrails · CTL-IR-01
AI incident response · CTL-LOG-01 logging · CTL-FIN-02 (for the proposed sweeps)
