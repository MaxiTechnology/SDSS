# 06 · Access, privacy and security

**Local access checks passed within scope.** The exercise covered application permissions and data handling using synthetic callers on loopback. It did not assess the live infrastructure.

| Boundary | Evidence and result |
|---|---|
| Session | [auth.py](../../../backend/auth.py) controls origins, CSRF, roles and workspace before the router. Anonymous list and submit returned 401. Wrong origin, wrong token, missing PATCH token and pending first password rotation were denied. |
| Administrative reads and writes | [Independent cases](logs/extra.txt) denied list, direct detail and PATCH for all three owners, a team approver and a delegated officer. A real administrator succeeded. [Original cases](../../../backend/test_feedback.py) cover another workspace, random references, forbidden self-service lookup and unauthorized edits. |
| Row isolation | [019](../../../backend/migrations/019_feedback.sql) forces row security. Sender and workspace context are transaction-local. Under a restricted role the same ID produced zero rows with no actor or a different workspace, and one with the verified sender. Administrative policy checks active account, role and workspace. |
| Content | Strict ratings and bounded text, forbidden extra fields, parameterized search, literal pattern characters and React text rendering. Script-like input round-tripped as text. [Dialog](screenshots/dialog.png) shows literal markup. |
| Process boundary | [TLS journey](logs/hosted.txt) verified HTTPS login, secure HttpOnly Strict cookies, denied public registration, CSRF and isolation in an academic configuration. |
| Service separation | Feedback router imports authentication and storage. No model or sales calls. Feedback test replaced the AI generation method with a failing guard. It did not fire. [Production review](logs/package.txt) was local with synthetic provider settings. No live AI calls were initiated. |

The full [suite](logs/suite.txt) includes logic tests using the test identity in [conftest.py](../../../backend/conftest.py). Authentication conclusions use actual authenticated cases, external probes and local journeys. SQL checks trust backend-assigned identity and a restricted database role. They do not prove safety for users with direct privileged SQL access. No production credentials were inspected for validity. Search terms may appear in URLs and infrastructure logs. Use reference IDs and exclude sensitive material. Only latest reviewer information is kept.

The [candidate scan](probes/audit.py.txt) checked a limited set of secret patterns, configuration exclusions and links. Repeat a full staged-content review before publication, including images and reports. Keep private checkpoints, test TLS keys, raw logs, database backups and all local configuration outside version control.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
