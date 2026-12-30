# 08 · Authentication, accounts and subscriptions

| Capability | Independent result and source |
|---|---|
| Account lifecycle | [Feedback journey](logs/feedback.txt) registered a Free account and verified logout and sign-in. [Feedback tests](../../../backend/test_feedback.py) exercised short password rejection, duplicate username 409, incorrect password 401, automatic Free assignment and invalidated session. |
| Session safety | [Authentication tests](../../../backend/test_auth.py) exercised password and role changes, revocation after edits, replay after logout, explicit expiry and idle timeout. Browser account journey covered mandatory first-login change and attributed approval. |
| Plans and isolation | [Billing tests](../../../backend/test_billing.py) verified Free resource limits, Professional access, Business team permissions, tenant separation, protected historical approvals after downgrade and contention. |
| Payments and reports | The checkout, events, invoices and administrator metrics test included renewal confirmation, Enterprise inquiry, expiration and revenue. [TLS rehearsal](logs/hosted.txt) verified invoice and plan persistence. All payment results were simulated. |
| Team access | [Billing browser journey](logs/billing.txt) verified invitation, rotation, member denial, manager delegation/removal, ten seats and capacity recovery. Free and Professional team operations were denied. |
| Profiles | [Full suite](logs/suite.txt) includes real profile persistence, supported image formats, rejected invalid uploads and unauthorized denial. [Frontend cases](logs/frontend.txt) exercise profile interactions with fixtures. |

Enterprise is an inquiry product under [migration 017](../../../backend/migrations/017_subscriptions.sql), with no public checkout. Enterprise owner inquiry and administrative metrics were tested. No paid Enterprise tenancy was invented for acceptance.

**Deployment distinction.** The initialized local demonstration permits Free registration. Ordinary internal setup and hosted academic mode use controlled account creation. The [academic TLS runner](../../../backend/run_hosted_journey.py) verified a denied registration POST and invited account workflow on the isolated installation. The public signed-out session returned registration false. No POST, sign-in or private setting inspection occurred on production. This anonymous response alone cannot identify the enabled hosting mode.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
