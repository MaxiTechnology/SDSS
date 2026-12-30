# Testing and reproduction

[Stage 2 results and evidence](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_02/09_TEST_RESULTS_AND_REGRESSION_REPORT.md) distinguish browser fixtures, actual PostgreSQL workflows and external AI. Use the same candidate for frontend and backend.

## Isolated environment

Use a fresh private Linux checkout outside the presentation. Reproduce the locked backend environment from backend/requirements-lock.txt, and the frontend from frontend/package-lock.json. Use an isolated PostgreSQL 18 instance listening only on loopback. Create a non-superuser database owner without BYPASSRLS for the disposable database named `ssdss_ui04_isolated`. Supply its URL privately as DATABASE_URL and SDSS_PROFILE_TEST_DATABASE_URL. Set PGTZ=UTC, SDSS_RUN_DATABASE_TESTS=1 and SDSS_RUN_BROWSER_DATABASE_TESTS=1 in that test shell only. Never reuse presentation or hosted connection details. No private settings belong in evidence.

1. In backend, run `python database.py` against that disposable database. At the repository root run `python -m pytest -q --tb=short backend deploy/tests`. Check the skip count. Database tests rely on the explicit opt-ins and create disposable schemas.
2. In frontend, run `npm run check`, `npm run build` and `npx --no-install playwright test --workers=2`. Set CHROME_BIN to an existing Chrome executable if required. Ensure no existing server is listening on 5173. The standard frontend suite intercepts API calls. Do not equate its results with persistence.
3. In backend, run `python run_browser_journey.py`, `python run_feedback_journey.py` and `python run_billing_journey.py` sequentially. The first uses ports 8001 and 5174. The others use 8002 and 5176. Let prior sockets clear, including TIME_WAIT. Do not terminate an unrelated service. The latter two create distinct new demo schemas. The feedback runner checks PostgreSQL after two API shutdowns.
4. For local academic rehearsal, copy the build into the isolated backend/frontend_dist directory and use a separate new TLS database. Follow [academic verification](../../deploy/ACADEMIC.md#reproducible-verification). The hosted runner uses temporary synthetic accounts and a local certificate on port 8553.
5. The separate `python run_ai_journey.py` opt-in uses provider quota. Supply private settings only to the backend and use synthetic cases. The standard journey substitutes a synthetic provider and requires no provider access.

## Independent checks

For Stage 3.1, repeat the workflow checks from backend with each of UTC, Europe/Berlin, Asia/Yekaterinburg and America/New_York as PGTZ. Keep the disposable database opt-ins enabled. Run `python -m pytest -q test_workflow_read.py test_workflow_time.py test_workflow.py test_matrix.py test_decisions.py test_eligibility.py`. Compare the displayed time as an instant and require identical workflow state. A session restricted to UTC misses the original defect.

Run `python -m pytest -s -q test_ai_concurrency.py` with no live credentials. The process test starts an independent Python interpreter with a failing provider fixture. In frontend, `npx --no-install playwright test requalification.spec.ts` covers the management keyboard path and seven matrix widths. The [test register](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_03_1/09_COMPLETE_REGRESSION_RESULTS.md) distinguishes UI fixtures, database-backed journeys, historical data checks and disposable Docker evidence.

Try a malformed rating, a duplicate retry and a stale status update. Compare the returned reference with the administrator queue. Verify another workspace receives 403. Check the Help images at narrow widths, keyboard navigation, error announcements and empty management data. Rehearse an upgrade with populated 018 test data before accepting a release. See [feedback tests](../../backend/test_feedback.py) and [the new UI tests](../../frontend/tests/support.spec.ts).
