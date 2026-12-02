# Facilitator guide

## Purpose

A tabletop exercise is a rehearsal, not a test of individuals. Its purpose is to find gaps
in authority, information and process while they are still cheap to fix. The most useful
outcome is usually not "we'd have done X". It is "we discovered nobody knew who could decide X".

## Before the session (2–3 weeks out)

1. **Pick the scenario** that matches the firm's highest-tier live use cases or its most
   recent near-miss. Use the register: `gov register tier register.yaml`.
2. **Agree objectives** with the sponsor (usually the CRO, GC or COO). Use at most three,
   for example: "Confirm who can suspend an AI system out of hours."
3. **Tailor the injects.** Replace Quillfeather names with your own systems, thresholds and
   roles. Keep the timings. Keep the escalation pressure realistic, not theatrical.
4. **Choose participants.** For a board session, 6–12 people works best. Make sure the
   people who would actually decide are in the room, or that the session deliberately tests their absence.
5. **Read-ahead:** send the setup only (never the injects) plus a one-page reminder of
   relevant policies. Ask participants not to prepare answers.
6. **Logistics:** a facilitator, a scribe (not a participant), a timekeeper, printed
   inject cards, and a visible clock showing the fictional time.

## Running the session (60–90 minutes)

| Segment | Time | Notes |
|---|---|---|
| Opening | 5 min | Ground rules: no-fault, in-character, "we don't know" is a valid answer, nothing leaves the room without agreement. |
| Setup | 5 min | Read the setup aloud. Confirm everyone understands the system. |
| Injects | 40–60 min | Release one inject at a time. Ask the audience-specific questions. Push for **names, times and authority**: "who exactly?", "by when?", "what lets them do that?" |
| Hot wash | 10–15 min | Each participant gives one thing that worked and one gap. The facilitator reads "what good looks like". |
| Close | 5 min | Confirm owners for the top 3–5 actions and the date of the after-action review. |

### Facilitation techniques

- **Hold the silence.** If the room doesn't know who decides, let it sit. That gap is the finding.
- **Ask for artefacts.** "Show me the runbook." "Where is the kill switch documented?"
- **Redirect jargon.** If IT explains technical detail to the board, ask: "So what decision do you need from the board?"
- **Watch for handoffs.** Most failures happen between teams. Track every "I'd tell X". Did X know?
- **Inject variation.** If the room solves an inject too quickly, use the optional harder
  variant (for example, the key person is unreachable or on leave).

### What the scribe captures

- Decisions taken, who took them and the fictional time
- Questions nobody could answer
- Documents or tools referred to, and whether they exist
- Disagreements about authority or ownership
- Quotes that show assumptions ("I assumed the vendor would tell us")

## After the session

1. Complete the [after-action review](templates/after-action-review.md) within five working days.
2. Turn actions into **register findings and linked controls** against the relevant use case,
   so they appear in the next board pack.
3. Update the [incident response runbook](templates/ai-incident-response-runbook.md) with
   anything the exercise showed was missing.
4. Schedule a short re-test of the top gap within 90 days.

## Adapting for audiences

- **Board only:** use the Board questions, skip technical detail, and focus on oversight,
  risk appetite, disclosure and the information the board needs. 45 minutes is enough.
- **Family offices:** use scenario 2's variant. Include the principal if possible. The
  most valuable finding is often whether staff feel able to say no to the principal.
- **Technical teams:** run the IT/security questions in depth, with live access to logs
  and consoles if it is safe to do so.
