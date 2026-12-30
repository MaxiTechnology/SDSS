# 02 · Implementation plan and baseline

31 December 2026 · Stage 1 audit at `audit_reports/STAGE_1_FINAL_SOFTWARE_ENGINEERING_AUDIT_2026-12-31.md`. Baseline score 76/100. Stage 1 recommended implementation and held final submission.

## Preflight

- Local main, origin/main and Stage 1 identify ed927f059dafc078bc49371ec4d0ffb30a7d8330. WSL Git 2.53 with core.autocrlf=true reported a clean checkout. The index matched the tree and 247 files matched Git content, including 167 with CRLF conversion. Seven apparent Markdown differences in default Linux Git disappeared after normalization. Ignored local settings and a legacy capture remain private.
- Created local feature/assignment-stage-02 and verified an independent git archive against a second export and extracted it in Ubuntu. Recovery location is ~/ssdss-assignment-02-ed927f0/baseline.tar, SHA-256 78821627b75781654256f94560c35e7a517921ea763495ef822127e1a31888ab. It contains tracked source only. No database restoration or production backup access is assumed.
- Ubuntu WSL supplies Python 3.14.4, Node 24.24.0, Vite 8.3.8, Playwright 1.65.1 and Chrome 159. PostgreSQL 18.7 uses a new private cluster on loopback port 56739 with a restricted test role. Existing presentation, Neon and Render are outside the write scope.
- React hash views in frontend/src/main.tsx cover dashboard, projects, suppliers, criteria, evaluations, reports, profile, accounts, billing, team and revenue. backend/app.py registers FastAPI routers. auth.authorize applies session, first-login, role, origin, CSRF and workspace checks. billing.authorize_resource adds entitlements. Internal administrators alone manage accounts. Desktop sidebar collapses and phone buttons wrap at 700 px. Preserve both layouts.
- backend/database.py applies 1–15 inline, then 016 photos, 017 workspaces and subscriptions, 018 team delegation. backend/hosted.py checks an exact ledger. Enterprise inquiries already use the billing router and are owner-only.

## Ordered work

1. Add migration 019, update exact-version guards, scope rows to sender and workspace, and test replay and status permissions.
2. Connect separate feedback, administration and help routes. Preserve all plans and account modes. Use synthetic UI captures only.
3. Exercise real signup, failure, submission, review and refresh. Validate PostgreSQL rows outside the browser. Run the existing suites, build and journeys in isolation.
4. Record results, screenshots, release gates, known limits and scoring. Leave publication, production migration and hosting for separate approval.
