# 05 · Database and API

[019_feedback.sql](../../../backend/migrations/019_feedback.sql) follows 018. [database.migrate](../../../backend/database.py) checks the ledger under the existing transaction lock. [hosted.verify](../../../backend/hosted.py) checks the exact 1–19 sequence and forced policies. Execute migrations through the runner. Individual SQL statements are intended for ordered application.

| feedback columns | Constraint and purpose |
|---|---|
| id, request_id | Random UUID primary key used as the receipt and required client UUID unique per user. |
| user_id, workspace_id | Required IDs from the authenticated account. Workspace FK and composite membership FK to auth_users. |
| category, subject, message | Five constrained categories, bounded plain text and minimum trimmed lengths. |
| rating | Nullable smallint 1–5. Omitted ratings do not contribute to the mean. |
| status | New by default. Also Under Review, Resolved and Closed. |
| created_at, updated_at | Server timestamps with time zone. The latter is the review concurrency token. |
| reviewed_at, reviewed_by | Nullable pair, last status change and reviewer FK. A reviewed record may be reopened. |

Indexes cover recent-first ordering, sender/time and status/category/time. Forced row policies scope sender reads and inserts. The review policy checks the active administrator account at the SQL boundary. There is no application delete endpoint.

## API contract

All paths use the existing session cookie. Writes require the trusted Origin and current CSRF header. JSON only. The client never supplies the sender or workspace.

| Request | Successful response |
|---|---|
| POST `/api/feedback` | 201 with `id`. Required request_id UUID, category, subject, message and optional rating. Repeating an identical request returns the same receipt. |
| GET `/api/admin/feedback` | 200 with global summary and filtered count, page, size and items. Optional q up to 120 characters, category, status and page starting at 1. |
| GET `/api/admin/feedback/{id}` | 200 with sender username, workspace ID, category, subject, message, rating, status, timestamps and reviewer. |
| PATCH `/api/admin/feedback/{id}` | 200 with id and status. Supply status and the unmodified expected_updated_at value from detail.updated_at. |

Summary fields are total, new, reviewed, resolved, rated and average. Reviewed counts rows with a status change, including previously reviewed records now resolved or closed. Resolved counts the current status. The average is rounded to one decimal and is null when unrated. These counters overlap. Filters change the matching list and count only.

A missing session returns 401. Forbidden role, origin, CSRF or pending password rotation returns 403. Unknown records return 404 for administrators. Conflicting retries and stale edits return 409. Invalid fields return 422. A sender may create five new records per rolling ten minutes, with 429 for additional submissions. Existing hosted write limits also apply. A storage outage can return 503. See [the router](../../../backend/feedback.py).
