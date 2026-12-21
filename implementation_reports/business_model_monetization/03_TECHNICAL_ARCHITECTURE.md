# Technical architecture

The React application uses the existing hash router, sign-in context, API helper, cookie sessions, CSS tokens and Vite proxy. FastAPI applies its global authorization dependency before dispatch. Psycopg and versioned SQL migrations remain the persistence layer. No new package, framework or hosted service is required.

## Routes

| Browser hash | Purpose |
| --- | --- |
| `#/pricing` | Compare plans, choose changes, request enterprise terms |
| `#/subscription` | Manage plan, allowance, renewal and cancellation |
| `#/team` | Business member roster and permissions |
| `#/checkout` | Resume the owner's pending simulated transaction |
| `#/billing` | Review transactions and download invoices |
| `#/revenue` | Administrator dashboard |

Registration uses the existing sign-in screen. The **Plans & Billing** navigation item opens My Subscription. An owner can return to an unfinished checkout after a refresh.

| API method and path | Access and effect |
| --- | --- |
| POST /api/auth/register | Local demo registration, Free assignment and session |
| GET /api/billing | Catalog, effective plan, usage and owner-only management data |
| POST /api/billing/checkout | Owner opens a plan change or renewal with a request UUID |
| POST /api/billing/checkout/{payment}/{action} | Owner chooses confirm, decline or cancel in the simulator |
| POST /api/billing/subscription/{action} | Owner cancels renewal, expires access or downgrades with cancel, expire or downgrade |
| GET /api/billing/members | Business owner or delegated manager reads their roster, invitation status, allowed actions and seat cap |
| POST /api/billing/members | Owner or manager creates a provisional officer or approver |
| PATCH /api/billing/members/{user_id} | Change a role with a version check. Only owners may appoint or edit managers |
| DELETE /api/billing/members/{user_id} | Deactivate a permitted member and end their sessions |
| POST /api/billing/inquiries | Owner records a fictional contact and message |
| GET /api/billing/invoices/{number} | Owner downloads a text invoice for a successful simulation |
| GET /api/billing/revenue | Administrator sees aggregated metrics, recent transactions and inquiries |

## Source inventory

| Area | New files | Modified files |
| --- | --- | --- |
| Backend | `backend/billing.py`, `subscriptions.py`, `demo.py`, `migrations/017_subscriptions.sql` | `backend/app.py`, `auth.py`, `database.py` |
| React under frontend/src | `billing.tsx`, `revenue.tsx`, `billing.css` | `main.tsx`, `auth.tsx`, `ai.tsx`, `decision.tsx`, `rankings.tsx`, `report.tsx`, `suppliers.tsx`, `workspace.tsx` |
| Verification | `backend/test_billing.py`, `backend/run_billing_journey.py`, `frontend/billing-journey.mjs` | `backend/test_user_profile.py`, `frontend/tests-live/manual-journey.spec.ts` |
| Operations | `presentation.sh`, these ten reports and eight PNG files | `README.md` |

The payment boundary separates the simulator's test actions from subscription settlement. A future adapter must authenticate provider events, match merchant, payment, amount, currency and ownership, and enforce durable provider event uniqueness before invoking settlement. The current schema intentionally accepts only demo transactions.
