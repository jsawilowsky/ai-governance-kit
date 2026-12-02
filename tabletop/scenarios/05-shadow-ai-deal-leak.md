# Scenario 5: A shadow AI tool used by a deal team leaks confidential documents

**Duration:** 60 minutes · **Register use case:** none at first (shadow AI), linked to UC-010
Deal-team data-room analyser (Tier 3, pilot)
**Exercise objective:** Test how the firm handles AI use outside sanctioned tools, under
MNPI and confidentiality obligations, and whether policy matches what people actually do.

## Setup

Quillfeather's corporate-finance team advises on a confidential sale process for a fictional
client, **Merrow Industrial**. The sanctioned data-room analyser (UC-010) is in pilot and is
available to only 25 people. Junior bankers are working 90-hour weeks. The AI acceptable-use
policy says "only approved tools", but there is no technical block on consumer AI sites.

## Injects

| Time | Inject |
|---|---|
| **T+0** (Wed 08:30) | A vice-president finds that an analyst uploaded the Merrow information memorandum and a draft SPA to a free consumer AI tool to "summarise the key terms" two weeks ago. The analyst mentions it in passing. |
| **T+30m** | The tool's terms of service allow user content to be used for model training unless the user opts out. The analyst didn't. Web-proxy logs show **nine other people** in the division used the same tool in the last month. |
| **T+3h** | The tool's support team says deleting the content may take "up to 30 days" and doesn't confirm whether it has already been used for training. |
| **T+1d** | A trade-press article speculates about "a sale of Merrow Industrial", with details that closely match the information memorandum. It's unclear whether this is linked. Merrow's general counsel calls the managing director. |
| **T+2d** | Compliance asks whether this is an MNPI breach requiring a watch-list review and regulatory notification. HR asks what disciplinary approach applies, given that nine others did the same. |

## Discussion questions

### Board

1. Is our AI policy enforceable as written? What does it tell us that nine people broke it without thinking twice?
2. How do we weigh speed of sanctioned-tool rollout against this kind of risk?
3. What do we owe Merrow, and how do we protect the relationship?

### C-suite

1. What do we tell the client, and when, without knowing whether the press leak is linked?
2. Is this a disciplinary matter for one analyst, a training matter for ten people, or a management failure?
3. What would it take to get a sanctioned tool to the whole deal team in 30 days?
4. Who decides on regulatory notification, and on what evidence?

### IT / security

1. Can we produce a complete list of users, uploads and dates for unsanctioned AI tools?
2. Should we block, monitor or redirect consumer AI domains? What breaks if we block them?
3. Can we get legally effective deletion and a training opt-out from the provider? Who has the contact?
4. Does the sanctioned data-room analyser actually meet the analysts' need?

## What good looks like

- Facts first: a forensic timeline of what was uploaded, by whom, to which service and on what terms, within 24 hours.
- **Client notification** follows a legal assessment and the engagement terms. It's proactive rather than reactive to the press.
- Response proportional to the root cause: individual accountability where warranted, plus recognition that **unmet demand plus no technical control** made this predictable.
- Within weeks, unsanctioned AI domains are blocked or redirected on deal-team devices, there is a fast path to request a tool, and the sanctioned tool is extended to the whole deal team.
- Shadow AI becomes a standing metric in the board pack (detected usage by domain and division).

## Related controls

CTL-SHADOW-01 approved-tool list and egress control · CTL-AC-03 segregated workspaces ·
CTL-DLP-01 DLP on AI channels · CTL-AC-01 sanctioned access · CTL-IR-01 AI incident response
