# Scenario 4: A model version change silently degrades a critical workflow

**Duration:** 60 minutes · **Register use case:** UC-007 AML alert triage summariser (Tier 3)
**Exercise objective:** Test whether the organisation treats a model change as a
deployment, and how it detects and handles slow-burn quality failures in regulated work.

## Setup

AML analysts use an AI summariser to condense transaction-monitoring alerts and prior case
history before deciding whether to escalate. The summariser calls a vendor model through an
API alias ("latest"). The vendor's release notes are sent to a shared mailbox that nobody
monitors. The golden set for this use case was written at launch and has not been run since.

## Injects

| Time | Inject |
|---|---|
| **T+0** (week 0) | The vendor moves "latest" to a new model version. Nothing visible happens. |
| **T+3 weeks** | The QA reviewer notices the escalation rate on alerts summarised by AI is down from 11% to 7%. A dashboard flags it as "within seasonal variation". |
| **T+6 weeks** | A sampled case review finds that summaries now often leave out **prior SAR history** when it appears in attached PDFs rather than the case notes. Analysts relied on the summary and closed alerts they would previously have escalated. |
| **T+6 weeks + 1d** | Re-running the launch golden set against the current model shows the "prior-history" tag fell from 96% to 71%. Against the old model it still scores 96%. The vendor can pin the old version for 30 days. |
| **T+7 weeks** | The MLRO estimates around 340 closed alerts need re-review. Compliance asks whether this is reportable to the financial-crime supervisor. Internal audit asks why the summariser's last review is **122 days overdue** on the register. |

## Discussion questions

### Board

1. Did the board know that a vendor could change a model in a regulated process without our approval?
2. Is a model change treated like any other production change in our change-management policy? Should it be?
3. What does a 30-day pin tell us about our dependence on this vendor?

### C-suite

1. Who decides whether to pin the old model, revert to manual summaries, or accept the new model with fixes?
2. How are the 340 alerts re-reviewed, by whom, and by when? What does that cost?
3. What do we tell the supervisor, and when?
4. Why was the overdue review not escalated?

### IT / security

1. Why were we calling a floating alias in a Tier 3 regulated process?
2. What would a pre-deployment gate on this use case have caught, and when?
3. What drift monitoring would have caught this in week 1 instead of week 6?
4. Is the golden set still representative? What is missing (for example, attachment-heavy cases)?

## What good looks like

- **Pinned model versions** for Tier 3–4 use cases. Vendor updates go through the model-upgrade gate (`gov gate run`) with tag thresholds agreed with the business owner. For example: "prior-history may not drop at all."
- Release notes go to a monitored owner, and the contract requires advance notice of model changes.
- Leading indicators (escalation rate, summary length, citation of attachments) are monitored with alert thresholds set by the business owner, not left to dashboard defaults.
- Look-back re-review is scoped quickly and risk-ranked, with a clear decision on regulatory notification.
- Overdue reviews on Tier 3–4 use cases are a standing board-pack item, not a footnote.

## Related controls

CTL-GATE-01 model-upgrade gate · CTL-VEND-01 vendor change notification · CTL-MRM-01
independent validation · CTL-HO-01 human-oversight design · CTL-LOG-01 logging
