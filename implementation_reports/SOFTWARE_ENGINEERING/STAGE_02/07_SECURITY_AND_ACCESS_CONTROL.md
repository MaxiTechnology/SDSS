# 07 · Security and access control

| Actor | Submit | List, search, read details or change status |
|---|---|---|
| Anonymous or expired session | No | No |
| Account awaiting mandatory password change | No | No |
| Active officer, approver, workspace owner or team manager | Yes, subject to existing account and team access | No |
| Active system administrator | Yes | Yes, across workspaces |

The frontend hides the management link and rejects direct navigation. [auth.permitted and authorize](../../../backend/auth.py) check the administrator prefix before the general read rule. The feedback router checks again before opening a management transaction. Existing origin, CSRF, workspace and hosted write checks remain. No entitlement was added to the subscription catalog.

PostgreSQL receives a transaction-local actor set by trusted backend code. Forced policies verify workspace and sender. The active administrator check uses auth_users and the workspace constraint from migration 017. Parameterized values and fixed filter clauses keep user text out of executable SQL. The UI renders strings through React text nodes. A literal markup sample was stored and retrieved in the integration test and displayed without creating HTML elements in the browser fixture.

A sender-row lock serializes matching requests and rate accounting. The unique constraint covers sender and request UUID. Concurrent duplicates were tested. Rate controls do not replace the hosted write limit. Status updates lock the row and compare the prior timestamp. Changes store the most recent reviewer and review time, not an immutable event history.

## Privacy and limitations

Only signed-in identity, workspace and submitted fields are used. Feedback is outside the AI and Enterprise paths. No public reference lookup is available. Administrators should search by reference where possible because URLs containing search terms can appear in infrastructure logs. Avoid confidential material and define retention before any non-academic rollout. The application does not implement a scheduled purge or notifications. The tests validate application behavior under a restricted PostgreSQL role and do not certify infrastructure or external hosting.
