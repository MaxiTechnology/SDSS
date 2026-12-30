# System design

The existing React hash router serves separate views behind AuthBoundary. FastAPI applies the session and workspace rules before routing requests. The production process serves the built UI and API on one origin. See [the application entry](../../backend/app.py), [the browser shell](../../frontend/src/main.tsx) and [production startup](../../backend/production.py).

```mermaid
flowchart LR
  UI[React session and navigation] --> Help[Help and example images]
  UI --> HTTP[Same-origin API helper]
  HTTP --> Auth[FastAPI authorization]
  Auth --> DSS[Projects and eligibility]
  DSS --> Weights[Manual, AHP or reviewed AI weights]
  Weights --> Rank[TOPSIS and sensitivity]
  Rank --> Decisions[Decisions and reports]
  Auth --> Billing[Plans, teams and Enterprise inquiries]
  Auth --> Submit[Feedback submission]
  Auth --> Admin[Administrator review]
  Submit --> Rows[(Feedback with row policies)]
  Admin --> Rows
  Decisions --> PG[(PostgreSQL)]
  Billing --> PG
  Rows --> PG
```

The optional AI boundary receives the supported evaluation context only. Feedback has no connection to the provider, invoice or revenue pipelines. The guide uses local static assets.

```mermaid
erDiagram
  WORKSPACES ||--o{ AUTH_USERS : contains
  WORKSPACES ||--o{ PURCHASING_PROJECTS : owns
  WORKSPACES ||--o| SUBSCRIPTIONS : has
  SUBSCRIPTIONS ||--o{ ENTERPRISE_INQUIRIES : receives
  WORKSPACES ||--o{ FEEDBACK : scopes
  AUTH_USERS ||--o{ FEEDBACK : submits
  AUTH_USERS o|--o{ FEEDBACK : reviews
```

A composite foreign key ensures the submitting account belongs to the stored workspace. The authenticated user ID is transaction-local. Two senders may reuse the same request UUID without sharing records. A system administrator can read across workspaces. A stale review cannot overwrite another administrator's change. Only the most recent review is stored. The [schema and endpoint contract](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_02/05_DATABASE_AND_API_DOCUMENTATION.md) defines the details.
