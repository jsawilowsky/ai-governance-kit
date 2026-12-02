# AI incident tabletop kit

Six 60–90 minute exercises that test whether leadership, not just the security team, knows
what to do when an AI system fails in a way that matters. Every scenario is set at the
fictional **Quillfeather Financial Group**. Scenario 2 also has a family-office variant.

| # | Scenario | Primary audience | Key controls tested |
|---|---|---|---|
| 1 | [Support agent emails one customer's data to another](scenarios/01-agent-cross-customer-disclosure.md) | C-suite, DPO, IT | CTL-HO-02, CTL-AC-02, CTL-IR-01 |
| 2 | [Voice-cloned executive requests an urgent wire](scenarios/02-voice-clone-wire-fraud.md) (+ family-office variant) | Board, CFO, principals | CTL-FIN-02, CTL-CALLBACK-01 |
| 3 | [Poisoned vendor document steers RAG answers](scenarios/03-poisoned-rag-document.md) | C-suite, IT/security | CTL-PI-01, CTL-VEND-01 |
| 4 | [Model version change silently degrades a critical workflow](scenarios/04-silent-model-degradation.md) | COO, CRO, IT | CTL-GATE-01, CTL-VEND-01 |
| 5 | [Shadow AI tool leaks deal documents](scenarios/05-shadow-ai-deal-leak.md) | Board, GC, deal leads | CTL-SHADOW-01, CTL-AC-03 |
| 6 | [Runaway agent loop drives a large API bill](scenarios/06-runaway-agent-cost.md) | CFO, CTO | CTL-COST-01, CTL-HO-02 |

Supporting material:

- [Facilitator guide](facilitator-guide.md): how to run a session, timing, and what to capture.
- [After-action review template](templates/after-action-review.md)
- [AI incident response runbook template](templates/ai-incident-response-runbook.md)
- [Control catalogue](../docs/control-catalogue.md): the control IDs used throughout.

## How the scenarios are built

Each scenario has the same sections:

1. **Setup**: the system, why it exists, and what is normally true. Read it aloud.
2. **Injects**: new information released at fictional times (T+0, T+15m, T+2h…). Don't
   reveal the next inject until the room has answered the current one.
3. **Discussion questions**, split by audience: **Board**, **C-suite**, **IT / security**.
   With a mixed room, ask each group its own questions, then have them hear each other.
4. **What good looks like**: the benchmark for the debrief. Keep it out of sight until the end.
5. **Related controls**: which controls would have prevented, detected or limited the incident.
   Use these to turn findings into actions.

## Linking exercises to the register

Each scenario names the register use case it is based on (for example, UC-004). After the
exercise, record actions as findings against that use case, and link any new controls.
They will then appear in next quarter's board pack.
