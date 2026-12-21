# Regression and verification record

## Team Management verification on 21 December 2026

The running presentation used ports 5175 and 8000. Read-only inspection confirmed that `demo-business` was an active Procurement Officer, the owner of its active Business workspace, and the sole seat holder. The previous interface offered creation and revocation inside My Subscription. It lacked a team route, a complete roster, role editing and delegated management. The administrator-only User Accounts screen was correctly restricted.

| Check | Result |
| --- | --- |
| Backend, `python -m pytest -q --tb=short` | 120 passed in 80.23 seconds. One existing Starlette TestClient deprecation warning |
| Frontend, `npm run check` and `npm run build` | Both passed |
| Frontend, `npx playwright test --workers=2` | 179 passed with mocked APIs |
| Billing browser journey including `frontend/team-journey.mjs` | Passed in real Chrome against the local FastAPI server and PostgreSQL. The test copy used ports 5174 and 8001 and the installed Chrome executable. The billing runner restarted the isolated services before the team checks |
| Migration rehearsal | Applied the migration runner twice to a populated disposable version 17 presentation. Version 18 preserved existing account fields, roles, workspaces, projects, suppliers and billing rows. No manager privileges assigned by default |
| Workspace isolation | A second Business owner could neither list the first team's members nor change them by ID. Direct cross-workspace edits and removals returned 404. Concurrent attempts at the last seat returned one 201 and one 402 |

Chrome verified the seeded Business owner's sidebar and roster, inviting an Approver, first-login password replacement, denial for an ordinary member, changing the role to Procurement Officer, delegating management, manager invitations and removal, session revocation, capacity at ten and reuse of a seat. Free and Professional accounts were denied. The administrator retained User Accounts access. The initial browser run timed out looking for the role selector by label. The final run located it by accessible combobox role and passed. [Screenshots and walkthrough](09_PRESENTATION_DEMONSTRATION_GUIDE.md#business-team-management)

The original presentation was left running with its prior build. All membership changes used disposable test accounts. The following SHA-256 prefixes for sorted row snapshots matched before and after the checks on the original presentation.

| Records | Count | Matching fingerprint |
| --- | ---: | --- |
| Projects across workspaces | 4 | `924b2b344f3d779e` |
| Project suppliers | 11 | `b2e3924e88032555` |
| Workspaces | 5 | `7e57e2edfd298764` |
| Subscriptions | 4 | `213ba68c8672cbc3` |
| Transactions | 6 | `67ea7e1c9609949a` |
| Invoices | 4 | `d019f37165d8460b` |

### Team implementation files

- Backend changes cover `backend/billing.py`, `backend/database.py`, `backend/migrations/018_team_management.sql`, `backend/test_billing.py` and `backend/test_user_profile.py`.
- Interface and browser verification cover `frontend/src/main.tsx`, `frontend/src/billing.tsx`, `frontend/src/team.tsx`, `frontend/src/team.css`, `frontend/billing-journey.mjs` and `frontend/team-journey.mjs`.
- Documentation includes the README, reports 03, 04, 07, 08 and 09 in this directory, and six team screenshots.

## Earlier monetization verification

The Stage 1 Ubuntu WSL environment supplied native Python dependencies, Node, Chrome and PostgreSQL on loopback port 55494. Tests used a separate copy of the changed source with the existing lock files, disposable schemas and UTC. No hosted database, real AI provider or live payment account was used.

| Executed check | Final outcome |
| --- | --- |
| Backend from backend directory, `python -m pytest -q --tb=short` | 115 passed, one Starlette warning about the current TestClient HTTP dependency |
| Repository root, `python -m pytest -q deploy/tests --tb=short` | 18 passed |
| Frontend, `npm ci --offline --no-audit --no-fund` | Passed in the recovered cache |
| Frontend, `npm run check` | Passed |
| Frontend, `npm run build` | Passed, TypeScript and Vite production bundle |
| Frontend, `npx playwright test --workers=2` | 179 passed with mocked APIs |
| Backend, `python run_browser_journey.py` | Five live journeys passed and the runner verified downloaded PDF contents |
| Backend, `python run_billing_journey.py` | Passed with production preview, Chrome, PostgreSQL, API shutdown and restart |
| Version 16 to 17 probe | Two migration passes preserved a synthetic administrator and 22 projects, then rolled back |
| WSL launcher | Reset and resume verified, sign-up enabled on the local presentation |
| Lint | No repository lint command configured. Git whitespace checking used separately. |

The WSL browser commands ran inside the Stage 1 `chrome.sh` wrapper. Database tests used the existing Stage 1 guard, `SDSS_RUN_DATABASE_TESTS=1`, `SDSS_RUN_BROWSER_DATABASE_TESTS=1` and `SDSS_PROFILE_TEST_DATABASE_URL` pointing to the same disposable local database as `DATABASE_URL`. Build the frontend before the new billing runner. The browser runner creates a new demo schema and saves screenshots under `frontend/test-results/billing/`.

## Coverage

Six new backend tests cover default shutdown of registration, Free assignment, catalog values, workspace isolation, project and supplier limits, team seats, premium tools, forged prices, CSRF, duplicate and concurrent payment attempts, invoices, inquiries, revenue calculations, upgrades, renewal, cancellation, downgrade, expiry, stale checkout and historical approval retention. Concurrent project creation admitted two requests at the Free limit. A paid PDF downloaded successfully. The original decision and ranking response survived downgrade.

Existing tests exercised manual and AHP weighting, AI-assisted drafts with a synthetic provider, full TOPSIS calculations, matrix and eligibility checks, sensitivity and scenario storage, evidence, account roles, templates, approvals and PDF report contents. The integrated browser runner uses a synthetic provider for consent, provider failure, retry and adjusted AI weights. Live external inference was outside this verification.

The monetization browser run registered a fourth customer, checked pricing at 1440, 768 and 390 pixels, submitted an inquiry, declined and cancelled checkouts, activated Professional, reloaded, downloaded an invoice and checked a Free AHP restriction. After an API restart, administrator MRR and successful receipts were both $79. Two failed payments were present after filtering. [Captured dashboard](screenshots/revenue.png).

## Failures found and resolved

- First backend billing runs exposed missing actor attribution in the sample project and a stale join during concurrent confirmations. Seeding now uses the real owner. The service locks before reading the current plan. Three simultaneous confirmations returned success with one invoice.
- The December audit's Q01 browser selectors used outdated sign-in capitalization, a standalone logout button and a single text node for attribution. The tests now use the account menu and assert the actual actor in the decision and saved report. The live runner passed all five journeys.
- The first full mocked run had 171 passes and eight failures. Restoring the existing busy label, clearing visible session state immediately on logout and retaining User Accounts as the final keyboard navigation item restored all 179 checks.
- The first billing browser run used an ambiguous dollar value locator. The test now independently asserts both labeled metrics. Startup health polling waits for the API before opening preview.
- The profile migration assertion checks both the presence of migration 16 and the new maximum version 17.

The earlier root-wide pytest invocation issue Q02 and the UTC+05 projection issue D02 were not requalified. These results refer to the specific commands above. There was no separate Windows-native certification, production deployment, external penetration test or updated readiness score.
