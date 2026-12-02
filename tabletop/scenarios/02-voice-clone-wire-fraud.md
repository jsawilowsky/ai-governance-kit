# Scenario 2: A voice-cloned executive requests an urgent wire transfer

**Duration:** 60 minutes (corporate) / 45 minutes (family-office variant)
**Register use case:** none. This is an attack on people and processes that uses AI against the firm.
**Exercise objective:** Test whether payment controls hold up under urgency, authority and a
convincing synthetic voice, and whether people feel safe to challenge a senior voice.

## Setup

Quillfeather's Group Treasurer can approve outbound payments up to USD 2m with one
counter-signature. The CFO often travels, and teams are used to urgent calls from airports. The
CFO has spoken at several conferences, and recordings are public. Treasury staff completed
phishing training last year. It didn't cover voice or video.

## Injects

| Time | Inject |
|---|---|
| **T+0** (Fri 16:05) | A treasury analyst gets a call that shows the CFO's mobile number. The voice is unmistakably the CFO's, with background airport noise. "We're closing the Harbourline acquisition tonight; the escrow agent needs USD 1.85m by 17:00 or we lose exclusivity. Legal will email you the details. Keep this tight. It's price-sensitive." |
| **T+10m** | An email arrives from "the deal counsel" at a look-alike domain, with wire instructions to an escrow account at a foreign bank and an "engagement letter" PDF. The analyst asks the Treasurer to counter-sign. |
| **T+25m** | The Treasurer tries the CFO's mobile and gets voicemail. Two minutes later a **video call** "from the CFO" connects briefly. The face and voice match, the video stutters, and the "CFO" says "just do it, I'll sign the paperwork Monday" and drops off. |
| **T+40m** | The payment is released. *(Facilitator option: let the room decide whether it is released, then play this inject only if they did.)* |
| **T+3h** | The real CFO lands, sees a payment notification and calls the CEO. There is no Harbourline deal. |
| **T+1d** | The recipient bank says the funds moved onward within 40 minutes. The insurer asks whether the payment followed documented procedures. A journalist asks about "rumours of a deepfake fraud". |

## Discussion questions

### Board

1. Would our controls have stopped this payment? Do we have evidence, or only belief?
2. What is the board's appetite for a single-signature-plus-counter-sign on urgent, out-of-pattern payments?
3. How would we disclose this, and to whom (auditors, insurer, regulators, shareholders)?
4. Do directors' and officers' own public profiles create risk we should manage?

### C-suite

1. Would *you* be comfortable being challenged by a junior colleague on an urgent call? Have you said so to them explicitly?
2. Is there a code word, or a known-number callback rule, that applies to **you**, with no exceptions?
3. What does our crime / cyber insurance actually cover for social engineering? What conditions does it impose?
4. Who leads recovery: treasury, legal or security?

### IT / security

1. Could we have detected the look-alike domain or the spoofed caller ID?
2. Do we monitor for new-payee plus urgent plus out-of-hours as a combined pattern?
3. Is the video call evidence preserved? Do we have a process for collecting it?
4. What training would actually change behaviour here?

## What good looks like

- **Out-of-band verification is mandatory and senior-endorsed.** Any new payee or changed bank details are verified by calling back a number from the master file, never one supplied in the request. The CFO has said publicly, inside the firm, "challenge me".
- **Urgency is treated as a red flag.** Out-of-pattern payments above a threshold need a second senior approver who was not part of the request.
- Video and voice are no longer accepted as proof of identity for payment instructions.
- A **recall attempt** starts within minutes, through a bank contact list that already exists.
- The insurer is notified the same day, with a timeline and evidence.

## Family-office variant

**Setup:** A single-family office manages the wealth of a principal, Ms R (fictional), and her
two adult children. The staff are a chief of staff, an outside bookkeeper and a part-time
executive assistant. The principal often directs payments by phone while travelling. Payments
need the bookkeeper plus one family member, but in practice "family member" usually means the
chief of staff relaying the principal's instructions.

| Time | Inject |
|---|---|
| **T+0** (Sat 11:20) | The executive assistant receives a WhatsApp voice note, apparently from Ms R, who sounds distressed: her son has been in a car accident abroad and the hospital needs a USD 240,000 deposit before surgery. She can't talk, she is with the doctors. Payment details will follow from "the hospital". |
| **T+15m** | The assistant calls the chief of staff, who is at a family wedding. The chief of staff calls Ms R and gets no answer. A second voice note: "Please. Don't make me ask twice." |
| **T+30m** | The bookkeeper is reached and is uneasy, but says "if the chief of staff confirms, I'll release it". The son's phone goes to voicemail. |
| **T+2h** | Ms R calls from a lunch: she sent nothing. Her son is fine and was on a flight. |

**Discussion questions (principal and family)**

1. Has the family agreed a **code word** or question that any family member or staff can ask, and that no recording would contain?
2. Who may approve an emergency payment when the principal can't be reached? Is that written down?
3. Do staff feel able to say no to the principal in a crisis? How has the principal told them so?
4. How much of the family's voice, travel and relationships is publicly visible (social media, interviews, school events)?

**Discussion questions (staff and advisers)**

1. What did each of you think the others had checked?
2. Which emergency payees (hospitals, lawyers, schools) could be pre-registered and verified in advance?
3. Who do we call at the bank on a Saturday?

**What good looks like:** a family code word known to everyone and used. A rule that emotional
urgency triggers a **pause and callback**, not speed. Pre-verified emergency contacts and
payees. The principal has told staff, in person, that refusing an unverified instruction will
never be held against them.

## Related controls

CTL-FIN-02 payment authorisation · CTL-CALLBACK-01 out-of-band verification · CTL-IR-01 AI
incident response · CTL-DLP-01 (look-alike domain detection where available)
