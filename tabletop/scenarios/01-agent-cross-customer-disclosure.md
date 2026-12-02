# Scenario 1: The support agent emails one customer's data to another

**Duration:** 75 minutes · **Register use case:** UC-004 Customer-support email agent (Tier 4)
**Exercise objective:** Test detection, containment, notification decisions and customer
communication when an AI agent discloses personal data, and whether anyone can stop the agent quickly.

## Setup

Quillfeather's client-operations team runs an AI agent that triages inbound support email.
For routine requests (statement copies, address-change confirmations, fee explanations) it
pulls account data, drafts a reply, attaches documents and **sends without human review**.
Anything else goes to a human queue. It handles about 1,400 emails a day. A human reviews a
2% sample each morning. The agent went live four months ago after a six-week pilot.

## Injects

| Time | Inject |
|---|---|
| **T+0** (Tue 09:40) | A client, Ms A, calls the contact centre. She received a reply to her statement request with a PDF attached: another client's September statement, with name, address, account number and transactions. She is upset and says she is "considering speaking to a journalist friend". |
| **T+15m** | The contact-centre team leader escalates to the head of client operations. Nobody is sure whether the agent should be stopped, or who is allowed to stop it. The on-call engineer says turning it off means "about 1,400 emails go into the human queue, which is staffed for 300". |
| **T+45m** | Logs show the second client, Mr B, emailed from a shared family address that is also on Ms A's file as a secondary contact. The agent matched the wrong client record. A query finds **11 other replies** in the last 30 days where the recipient's email address belongs to more than one client. |
| **T+2h** | Of the 11, four had attachments with account data. Two recipients have already replied, one saying "this isn't mine". Legal asks whether this is a notifiable personal-data breach and which regulators are involved. The DPO is on leave. |
| **T+4h** | A post appears on a consumer forum: "Quillfeather's AI sent me someone else's bank statement." It has 40 replies. Communications asks for a holding statement. |
| **T+1d** | The vendor's account manager says the agent "worked as configured": the client-matching step was Quillfeather's configuration. The board chair emails the CEO: "Why are we only hearing about this from a forum post?" |

## Discussion questions

### Board

1. Did we know this agent could send customer data externally without a human in the loop? Where was that decision taken and recorded?
2. What should the board hear, from whom and how fast, for an incident like this? Was the escalation path followed?
3. Is the risk appetite for autonomous customer-facing AI written down? Does this incident fall inside or outside it?
4. Do we need an independent review before the agent goes back into service?

### C-suite

1. Who has the authority to stop the agent, and how long does it take? Who decides what happens to the 1,400-a-day workload?
2. Who owns the breach-notification decision in the DPO's absence, and on what timeline?
3. What do we say to Ms A, to Mr B and to the other affected clients, and who says it?
4. How do we answer "was it the AI or was it us?" in public, given the vendor's position?
5. What does the contract say about liability, logs and cooperation?

### IT / security

1. Can we produce a complete, trustworthy list of every message the agent sent, with attachments, for the period at risk?
2. Is there a kill switch that stops sending but keeps drafting, so work is preserved for human review?
3. Why didn't any control catch a recipient address linked to more than one client? What else does the matching logic assume?
4. Did the 2% morning sample have any chance of catching this? What would?

## What good looks like

- **Within 30 minutes:** an empowered person switches the agent to *draft-only* mode (a pre-agreed degraded mode, not an improvised one). Evidence is preserved and logs are frozen.
- A named incident lead is appointed, and the incident runbook is used rather than reinvented.
- A data-protection decision is made with a documented rationale inside the regulatory window. A deputy has delegated authority while the DPO is away.
- Affected clients are contacted proactively and personally, before they hear about it elsewhere. A holding statement for the forum post is ready within hours.
- The board chair hears about it from the CEO, within the agreed threshold, before it shows up on a forum.
- The root cause is treated as a **control gap** (no same-customer check, no recipient allow-list, sampling not risk-based), not as "the AI made a mistake".
- The agent returns to autonomous sending only after independent validation, with a new golden-set case covering shared email addresses.

## Related controls

CTL-HO-02 agent action guardrails · CTL-AC-02 least-privilege data access · CTL-LOG-01 logging ·
CTL-IR-01 AI incident response · CTL-MRM-01 independent validation · CTL-GATE-01 model-upgrade gate
