# Private academic SaaS on Linux

This optional mode is for invited users with fictional projects. Cloudflare inference is real and may consume quota. Payments, subscriptions, financial metrics and text invoices are demonstrations. No card data, monetary settlement, public registration, shared administrator password or automatic data import is supported.

## Server contract

Use the repository Dockerfile and deploy/start.sh with production:app. The default SDSS_HOSTED_DEMO=off retains the internal installation. Only the exact value academic-v1 activates the hosted controls after startup checks. The browser has no activation, bootstrap, seed or reset route. Never reuse the local presentation database. Keep auto deploy off.

| Backend setting | Operator action |
|---|---|
| DATABASE_URL | Supply privately. Use a new dedicated PostgreSQL database with TLS, an empty public schema and a non-superuser role without BYPASSRLS. Use sslmode=verify-full and a trusted CA wherever possible. |
| SDSS_ALLOWED_ORIGINS | Use the exact HTTPS origin without a trailing slash. On Render, render resolves only the platform-assigned HTTPS *.onrender.com origin. Use the actual origin for an operator terminal outside Render. |
| SDSS_HOSTED_DEMO | Set academic-v1 in both the operator environment and service only for a dedicated academic installation. |
| CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN | Set both in the private backend environment. Scope Workers AI Read and Edit to the selected account. Never use VITE variables. |
| SDSS_AI_MODE and SDSS_AI_TRANSPORT | Omit both or use cloudflare and python. No settings file override or Windows transport is allowed in hosted mode. The model is fixed in cloudflare_ai.py at @cf/meta/llama-3.3-70b-instruct-fp8-fast. |
| PORT and FORWARDED_ALLOW_IPS | Let the platform set PORT. Keep loopback-only proxy trust unless the exact reverse-proxy addresses are documented and verified. Do not trust arbitrary forwarded client addresses. |

Terminate TLS at the trusted proxy, restrict direct origin access and enforce request and upload limits at the edge. Verify that HTTPS reaches the assigned service, sessions are Secure, HttpOnly and SameSite Strict, and origins and CSRF failures are rejected. Login uses account and peer limits. A shared proxy may share the peer allowance. Hosted authenticated writes are capped at 120 per workspace per minute. Inference attempts share a 5/minute and 25/24-hour workspace limit plus 100/24 hours across the demonstration. These are PostgreSQL fixed windows starting on first use, including failed provider attempts. Set external billing alerts and restrict access to invited participants.

## Stage 2 upgrade

The hosted startup check now requires an exact 1-19 ledger and forced row security on feedback. Follow the [coordinated upgrade and rollback plan](../docs/software-engineering/05-deployment.md) for existing deployments. Never rerun initialization on an existing installation. Keep public signup disabled.

## Initialization and access

1. Build the image or install backend/requirements-lock.txt with Python 3.14. Provide the above variables privately from a secret manager or [Render environment settings](https://render.com/docs/configure-environment-variables). Never put secrets into shell history, screenshots, source, build arguments or browser configuration.
2. On a trusted terminal in backend (or /app in the image), run **python academic_setup.py init** once. Enter a unique private administrator identity and password at the prompts. This command checks the dedicated empty database, runs migrations 1-19 and adds public.academic_usage for the mode marker and shared rate counters. This opt-in table is outside the ordinary migration ledger. Startup never applies DDL. Repeated initialization is refused. If admin creation is interrupted after initialization, inspect the database first and use deployment_setup.py solely to complete first administrator setup in that empty-account database. Never reset.
3. For each invited synthetic customer run **python academic_setup.py owner**. Use a distinct fictional username and a unique temporary password communicated privately. Each owner starts on Free and must replace the password. Sign in, open Plans & Billing and simulate Professional or Business. Business owners invite team members with temporary passwords. Team managers are distinct from system administrators. Use only synthetic content even when preparing AI examples.
4. Confirm the application at /api/health and /#/dashboard. Check a database-backed authenticated read and a cross-workspace denial. The health path alone does not check the database. Test the service after a restart. The server verifies the database marker, migration ledger, current role, TLS, forced row security, administrator presence and simulated-only transactions on startup.
5. Check native inference with **python configure_ai.py --check** in the configured backend. This makes a small external request. Confirm the model and consent notice before requesting suggestions. Review, edit and approve the weights before ranking. The ranking request button authorizes a separate anonymized disclosure. There is no automatic offline fallback. See the [provider REST guide](https://developers.cloudflare.com/workers-ai/get-started/rest-api/).

## Reproducible verification

Use fresh isolated storage. Run python -m pytest -q in backend with SDSS_RUN_DATABASE_TESTS=1 and SDSS_PROFILE_TEST_DATABASE_URL pointing at the disposable loopback ssdss_ui04_isolated database, and DATABASE_URL targeting that same disposable instance. Use python database.py first. At repository root run python -m pytest -q deploy/tests. In frontend run npm ci, npm run check, npm run build and npx playwright test --workers=2. Install Chrome in the test environment.

In backend set SDSS_RUN_BROWSER_DATABASE_TESTS=1 for run_browser_journey.py (8001 / 5174, synthetic AI) and run_billing_journey.py (8002 / 5176). Run run_feedback_journey.py separately on the same pair after the ports clear. Use UTC test sessions (PGTZ=UTC). Run run_ai_journey.py separately on 8002 / 5176 with SDSS_RUN_LIVE_AI_TESTS=1 and effective backend settings. It sends three synthetic priority scenarios and a ranking explanation to Cloudflare. CHROME_BIN optionally supplies the executable for the dedicated AI and billing tests. Never opt a working database into these runners.

For the hosted HTTPS test, copy a clean backend into an isolated folder and copy the built frontend/dist to its frontend_dist directory. Set SDSS_ACADEMIC_TEST_DATABASE_URL to a **new** TLS loopback database named rc_hosted, SDSS_TEST_CERT and SDSS_TEST_KEY to a disposable server certificate with IP SAN 127.0.0.1 and its key, and SDSS_RUN_BROWSER_DATABASE_TESTS=1. Run python run_hosted_journey.py from that backend. This launches local HTTPS on 8553, provisions synthetic accounts, tests persistence and verifies quota rejection without sending provider requests. It refuses to initialize an existing schema.

## Docker verification before any publication

From a clean checkout run these commands on a Linux host with Docker. Use a private, mode-600 environment file outside the build context at the path held in SSDSS_TEST_ENV, pointing exclusively to a disposable TLS database reachable from the container. Use the correct HTTPS test proxy origin, synthetic accounts and a scoped provider token. Place a trusted HTTPS proxy on the test host in front of loopback port 10080. Use a fresh container name.

~~~bash
docker build --pull -t ssdss:stage4b .
docker run --rm -it --env-file "$SSDSS_TEST_ENV" ssdss:stage4b python academic_setup.py init
docker run --rm -it --env-file "$SSDSS_TEST_ENV" ssdss:stage4b python academic_setup.py owner
docker run -d --name ssdss-stage4b-check -p 127.0.0.1:10080:10000 --env-file "$SSDSS_TEST_ENV" ssdss:stage4b
curl --fail http://127.0.0.1:10080/api/health
docker exec ssdss-stage4b-check python configure_ai.py --check
docker restart ssdss-stage4b-check
curl --retry 8 --retry-connrefused --fail http://127.0.0.1:10080/api/health
~~~

Verify assets, signed sessions and persistent projects through the HTTPS proxy. Repeat the two-workspace, billing, team, AI approval, PDF and administrator checks on the actual image. Do not expose a public service until independently authorized. Keep the prior image, a compatible database backup and post-backup changes for rollback. Never point a rollback at the local demonstration database.
