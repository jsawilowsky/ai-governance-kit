# Reference control catalogue

The register's `linked_controls`, the demo controls assessment and the tabletop scenarios all
use these IDs. It's a **starter catalogue**: rename the IDs to your own control library, or
map them to it. The IDs are illustrative and are not taken from any standard.

| ID | Control | What "implemented" looks like |
|---|---|---|
| CTL-AC-01 | Sanctioned access | AI tools reached only via SSO; joiner/mover/leaver applied; personal accounts blocked. |
| CTL-AC-02 | Least-privilege data access for AI | Retrieval and tools are scoped to the requesting user's entitlements, never a service account's superset. |
| CTL-AC-03 | Segregated workspaces | Restricted material (MNPI, deal data, privileged) sits in ring-fenced workspaces with separate indexes and logs. |
| CTL-LOG-01 | Prompt, response and tool-call logging | Logs are tamper-evident, retained per schedule, and searchable by use case, user and client. |
| CTL-DLP-01 | Data-loss prevention on AI channels | Sensitive data patterns are detected or blocked in prompts, uploads and outputs. |
| CTL-PI-01 | Content provenance and prompt-injection screening | Documents entering a RAG corpus have a named source and owner and are screened for embedded instructions. Retrieval shows sources. |
| CTL-HO-01 | Human-oversight design | The register records who reviews what, when, and with what authority to override, and the design is tested. |
| CTL-HO-02 | Agent action guardrails | Allow-lists of tools, recipients and amounts; same-customer checks; approval required above thresholds. |
| CTL-MRM-01 | Independent validation | Tier 3–4 use cases are validated by someone independent of the build team before production and after material change. |
| CTL-GATE-01 | Model-upgrade gate | Any model or prompt change runs the use case's golden set; thresholds are agreed with the business owner (see `gov gate run`). |
| CTL-VEND-01 | Vendor change notification | Contracts require advance notice of model or sub-processor changes; vendor-side AI features are off by default. |
| CTL-SHADOW-01 | Approved-tool list and egress control | Unsanctioned AI domains are blocked or monitored on managed devices; a fast path exists to request a tool. |
| CTL-COST-01 | Spend caps and circuit breakers | Per-run and per-day token and cost limits; agents stop on repeated tool errors; alerts go to a named owner. |
| CTL-FIN-02 | Payment authorisation | Dual authorisation and out-of-band verification for payments and changes to payee details, whatever the channel. |
| CTL-CALLBACK-01 | Out-of-band verification | Urgent or unusual requests are verified on a known number or in person. Code words are used for principals and executives. |
| CTL-IR-01 | AI incident response | An AI-specific runbook with kill switches, evidence capture, notification decision tree and named roles is in place and exercised. |
| CTL-SDLC-02 | Secure development for AI-assisted code | AI-generated code goes through the same review, scanning and licence checks as other code. |
