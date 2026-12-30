# 08 · Authentication verification

Authentication and account creation retain their existing contract. The only change in auth.py is method and role authorization for the new routes.

| Check | Evidence |
|---|---|
| Free signup, duplicate rejection, short password, automatic plan, logout, failed and successful login | [test_registration_and_login_errors](../../../backend/test_feedback.py) and [browser runner](../../../frontend/feedback-journey.mjs) |
| Expired or revoked session, wrong role, required password changes | [real session lifecycle](../../../backend/test_auth.py) and [manual browser scenarios](../../../frontend/tests-live/manual-journey.spec.ts) |
| Owners, Free, Professional, Business, delegated manager and approver boundaries | [feedback tests](../../../backend/test_feedback.py) and [team, billing and tenant cases](../../../backend/test_billing.py) |
| Two workspaces, administrator denial, hosted registration 403, secure session, first-login rotation and persistence | [local HTTPS runner](../../../backend/run_hosted_journey.py) and [record](logs/hosted.txt) |

**Where signup appears.** An initialized, guarded local demonstration on HTTP enables Register for Free. Ordinary internal installations rely on the administrator. The academic deployment accepts invited users, with initial password replacement where required. The hosted rehearsal used the production entry point locally with a private test certificate and a fresh TLS database. No public registration was enabled and no live hosted account was used.
