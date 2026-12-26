# SUPPLIER-SMART DSS test results

10 December 2026. Working tree at `e8b91d8` with pre-existing local changes. IDs below identify individual scenarios. Repeated runs overlap; adding their pass counts would overstate coverage. Production requests were public and read-only. All audit-created database records were synthetic and local. Two isolated provider calls used invented inputs and did not store suggestions in the application.

## Follow-up verification at 016b73f

The local run used the committed source and a disposable PostgreSQL instance. All 16 targeted tests passed in 27.80 seconds with one Starlette test-client deprecation warning. The rows below describe two regression cases from that run. The original execution record and its M06 and M12 failures follow.

| Original test / issue | Expected result | Observed at `016b73f` | Status | Regression evidence |
|---|---|---|---|---|
| M12 / D01 · Price-criterion units | Evaluate lead time in days and enforce eligibility in project currency. | Five days saved alongside a €100 review. A €110 ceiling admitted €110 and excluded €111. Changing USD to EUR flagged the stored USD unit. An affected legacy matrix required a fresh measurement. | Fixed and verified | [API journey](https://github.com/MaxiTechnology/SDSS/blob/016b73f/backend/test_manual_journey.py#L86) · [Legacy matrix](https://github.com/MaxiTechnology/SDSS/blob/016b73f/backend/test_matrix.py#L97) |
| M06 / M01 · Zero-weight TOPSIS | An all-zero column with 0% weight contributes zero distance. | Scores, distances and ranks matched the calculation with the column omitted. Scores were 1, 1, 0 and ranks were 1, 1, 3. Assigning the column positive weight produced a validation error. | Fixed and verified | [TOPSIS regression](https://github.com/MaxiTechnology/SDSS/blob/016b73f/backend/test_topsis.py#L31) |

## Execution record

| Test ID | Module | Test scenario | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| B00 | Backend | Default DB opt-outs | Unit/deployment tests pass; DB tests identified | 109 passed, 15 skipped, one Starlette test-client deprecation warning | Pass with skips | `backend/conftest.py:6`; `pytest.ini:1` |
| B01 | Backend/DB | All backend/deployment cases from repo root; local-time PostgreSQL | All 124 pass | 122 passed. Profile subprocess import and workflow projection failed | Fail | `backend/test_user_profile.py:162,177`; `backend/test_workflow_read.py:60` |
| B02 | Backend/DB | All cases from backend directory, database sessions in UTC | All 124 pass | 124 passed in 59.53 s; one deprecation warning | Pass | B001–B124 below |
| F01 | Frontend | TypeScript check and Vite production build using installed modules | Successful compilation/bundling | Build passed. JS 399.32 kB / gzip 111.45 kB. CSS 78.58 kB / gzip 12.44 kB | Pass | `frontend/package.json:6`; Vite 8.3.8 output |
| F02 | Frontend | Lint existing application | Lint result | No lint command configured. TypeScript check ran with build | Not run | `frontend/package.json:6` |
| F03 | Browser | Chrome + Vite, 178 existing page tests, mock API routes | Every test passes | 178 passed with the Vite process managed separately and individual results recorded | Pass | U001–U178 below; `frontend/tests/fixtures.ts:2` |
| F04 | Browser | Same 178 fixture tests on static production bundle | Tests applicable to production pass | 174 passed. One test imports /src/api.ts, unavailable in dist. Three delayed-first-response tests timed out while waiting for a second request | Mixed; harness assumptions | `frontend/tests/page-reads.spec.ts:37`; `frontend/tests/weighting-stale-load.spec.ts:2,14` |
| J00 | Live database browser suite | Run shipped serial manual/AHP/AI/accounts/workspace journeys | Five pass | First timed out at exact Sign In locator; four did not run. Current control is Sign in. Sign Out moved into a menu | Fail | `frontend/tests-live/manual-journey.spec.ts:4,12`; `frontend/src/auth.tsx:50`; `frontend/src/profile.tsx:68` |
| J01 | Real UI + DB | Manual journey incl. evidence, exclusions, equal weights, matrix, ranking, scenario, approval, report and reload | Complete through current UI and preserve report | Passed with audit-only locator adjustments, synthetic records, unmodified application | Pass | `frontend/tests-live/manual-journey.spec.ts:16` |
| J02 | Real UI + DB | AHP consistency, approval, recovered matrix, revised decision and PDF | Reject inconsistent draft; save consistent version and preserve prior report | Passed | Pass | `frontend/tests-live/manual-journey.spec.ts:142` |
| J03 | Real UI + DB | AI consent, provider outage/retry, adjustment, approval and PDF | Retain draft on outage; save provenance after human approval | Passed with deterministic provider substitution; L01–02 separately test live model | Pass | `frontend/tests-live/manual-journey.spec.ts:178`; `backend/run_browser_journey.py:29` |
| J04 | Real UI + DB | Officer/approver accounts and signed decision | Enforce role restrictions and retain approver identity | Passed. Current decision screen displays Confirmed by and identity in separate definition-list elements | Pass | `frontend/tests-live/manual-journey.spec.ts:232`; `frontend/src/decision.tsx:25` |
| J05 | Real UI + DB | Supplier copy, reusable draft template, historical report and export | Fresh approval on target and stable original report | Passed. All five journeys passed together; runner verified contents of downloaded PDFs and removed its test schema | Pass | `frontend/tests-live/manual-journey.spec.ts:287`; `backend/run_browser_journey.py:106` |
| L01 | Live AI | Invented fee/reliability criteria; reliability about twice as important | Valid IDs, rationales, summary and percentages totaling 100 | 33.33% fee / 66.67% reliability, two rationales and summary, 2.22 s | Pass | `backend/ai_weighting.py:30,48`; `backend/cloudflare_ai.py:45` |
| L02 | Live AI | Repeat identical synthetic request | Independently validate second response | Same numeric allocation, two rationales and summary, 2.27 s. This sample cannot establish general repeatability | Pass | Same code and context as L01 |
| D01 | Deployment | Public HTTPS landing, health and signed-out session | HTTP 200 and restricted protected data | Root 200 in 1.465 s, health 200 in 0.681 s, signed-out session 200 in 0.610 s. Separate ordinary project request returned 401 | Pass, sampled | `backend/app.py:52`; `backend/auth.py:129,187`; supplied Render origin |
| D02 | Deployment | Compare built public assets and OpenAPI | SHA-256 digests and contracts match | Matching JS/CSS bytes and complete OpenAPI, 44 paths / 62 operations. No backend commit fingerprint | Pass for named artifacts | `backend/production.py:9`; `Dockerfile:8,19` |
| D03 | Recovery | Dump fresh local PostgreSQL DB and restore into a different empty DB | Preserve migrations, decision IDs/versions/JSON and ranking snapshot | 16 migrations, one seeded decision, equal IDs, version and JSON, equal ranking snapshot | Pass for synthetic restore | `backend/database.py:77,169,183`; pg_dump and pg_restore |
| D04 | Hosted operations | Authenticated hosted evaluation, exact image/migrations, hosted restore and proxy verification | Attested results | Public checks only. No production writes or hosted authenticated exercise; local restore verified separately | Not run | `deploy/README.md:40,60`; `deploy/start.sh:7` |
| D05 | Container | Build Linux deployment image | Successful Docker build | Docker CLI unavailable in audit environment. Frontend built locally; configuration tests ran | Not run | `Dockerfile:1`; `deploy/tests/test_configuration.py:9` |
| S01 | Dependencies | Frontend npm advisory query | Current registry result for locked tree | 0 reported advisories across 78 dependencies. No fixes or installs | Pass at query time | `frontend/package-lock.json:1` |
| S02 | Dependencies | Exact version PyPI advisory metadata for 35 pins | No known affected runtime packages | pypdf 6.7.5 flagged; annotated-doc lookup timed out on retry. Other 33 pins returned no listed advisories | Finding, one lookup unresolved | `backend/requirements-lock.txt:28`; `backend/evidence.py:25` |
| S03 | Secrets | Tracked-file pattern scan and available Git path history | No confirmed actual credential in sample or tracked config | Candidate lines limited to .env.example and synthetic deployment tests; private local JSON files are ignored. No local-config filenames found in available Git history | Pass for scoped scan | `.gitignore:1`; `backend/cloudflare_ai.py:27`; `backend/database.py:30` |
| P01 | Performance | Seven in-process TOPSIS calculations per size | Record median wall time | 10×5 median 2.24 ms; 100×20 median 91.12 ms. Local interpreter, concurrent audit activity, no DB/network | Measured | `backend/topsis.py:5` |
| P02 | Usability/reliability | Physical devices, independent first-time participants, sustained mixed-user load | Observed trial and availability results | Outside executed checks. Chrome viewport and keyboard results appear below | Not run | `frontend/tests/responsive.spec.ts:3`; `docs/page-loading-performance.md:15` |

The first backend run wrote a generated JUnit result in the repository root when a temporary-directory change failed. It was moved to the audit workspace. Subsequent build and browser outputs were isolated. A first scratch frontend copy omitted Vite's internal dist directory; the build passed after recopying the installed modules. That setup failure is excluded from product defects. The original managed Vite browser invocation did not supply a usable final result; F03 uses the independent completed run. The temporary live-browser harness adapted sign-in capitalization, account-menu/logout navigation and separate label/value attribution assertions. Intermediate adapted runs passed three then four journeys. J01–05 describe the final consecutive run. No repository tests were edited.

## Independent mathematical checks

Reference computations used binary64 Euclidean norms and distances independently of production Decimal arithmetic. For mixed case M01, column norms were 180.2775637732 and 140.1784576888. A normalized to (0.5547001962, 0.5707011000) and weighted to (0.2218800785, 0.3424206600). The positive ideal was (0.1996920706, 0.4066245338), the negative ideal (0.2662560942, 0.2782167863). A's distances to best/worst were 0.0679297070 and 0.0780472176. Dividing the latter by their sum gives 0.5346544859. The largest absolute difference across normalized and weighted cells, ideals, distances and scores was 2.78×10⁻¹⁶. Exact ties share a rank; the ID orders tied rows for display. See `backend/topsis.py:5`, `backend/ahp.py:17`, `backend/app.py:285,355,548` and `backend/workflow.py:10`.

| Test ID | Module | Test scenario | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| M01 | Mixed directions | (cost,benefit) A (100,80), B (120,95), C (90,65); 40/60 | B .6585966102, A .5346544859, C .3414033898 | Matched order and all shown scores | Pass |
| M02 | Trade-off | A (1,1), B (2,2), C (3,3); cost/benefit 75/25 | A .75, B .50, C .25 | Matched | Pass |
| M03 | Tie with third supplier | Both benefit 50/50; A,B (2,2), C (1,1) | 1,1,0; ranks 1,1,3 | Matched | Pass |
| M04 | Zero entries | Cost/benefit 50/50; A (0,5), B (5,0) | A 1, B 0 | Matched | Pass |
| M05 | Identical alternatives | Both rows (2,2), 50/50 | Closeness undefined, reject | Explicit nondiscrimination error | Pass |
| M06 | Zero-weight dimension | A (0,1), B (0,2); weights 0/100, second benefit | Dropping dimension of zero importance gives A 0, B 1 | Engine rejects zero norm before weighting | Fail |
| M07 | Positive-weight all-zero column | Same entries, 10/90 | Raw vector normalization undefined; refuse or document explicit exclusion | Refused with criterion-specific message | Pass for documented rejection |
| M08 | Single supplier | One row (1,2), 20/80 | No comparative winner | Engine refuses; API requires ≥2 eligible suppliers | Pass |
| M09 | Single criterion | Benefit 100%; A 1, B 2 | Engine returns A 0, B 1 | Matched. Application enforces ≥2 selected criteria by product policy | Pass for engine |
| M10 | Scale extremes | A (.0001,99999999999999), B reversed; benefit/cost 1/99 | A 0, B 1 | Matched. App rejects magnitudes over 99999999999999.99 or finer than 4 decimals | Pass |
| M11 | Missing/invalid weights and values | Missing cell; approve [-1,101], [0,0], [30,40], [0,100] | Missing cell flagged; only final weight vector approved | Matched; missing entries save only as drafts | Pass |
| M12 | Custom criterion semantics | Rename ID price to Lead time in days; total-price ceiling 100, recorded price 100; enter 5 days | Lead time independent of currency | Rejected with price-must-match message | Fail |
| M13 | AHP consistent | A:B=2, A:C=4, B:C=2 | Priorities 4:2:1, λ=3, CI=CR=0 | 57.14/28.57/14.29%, λ=3, CI=CR=0; accepted | Pass |
| M14 | AHP strongly inconsistent | A:B=9, A:C=1/9, B:C=9 | Equal priorities, λ=1+9+1/9; CI=(λ−3)/2; CR=CI/.58 | λ=10.11111111, CI=3.55555556, CR=6.13026820; rejected for approval | Pass |
| M15 | Freshness | Same supplier instant serialized UTC vs +05:00 | Identical input fingerprints | Different fingerprints; non-UTC list parity failure | Fail |

## Backend and deployment cases

Each row reports one collected pytest case in B02. The scenario and expectation are identified by the original assertion-bearing test name. Source links lead to the exact assertions and fixture setup. Auth-required tests exercise real auth. Other business tests may use the test-only identity override in `backend/conftest.py:6`.

| Test ID | Module | Test scenario and expected behavior | Actual result | Status | Evidence |
|---|---|---|---|---|---|
| B001 | ahp | consistent reference reciprocity and exact total | Assertions satisfied (0.001 s) | Pass | `backend/test_ahp.py:6` |
| B002 | ahp | independent inconsistent cyclic reference | Assertions satisfied (0.001 s) | Pass | `backend/test_ahp.py:15` |
| B003 | ahp | two criteria reverse equal and invalid inputs | Assertions satisfied (0.001 s) | Pass | `backend/test_ahp.py:23` |
| B004 | ahp | unrounded consistency boundary | Assertions satisfied (0.001 s) | Pass | `backend/test_ahp.py:33` |
| B005 | ahp | ahp pdf records method and consistency | Assertions satisfied (0.225 s) | Pass | `backend/test_ahp.py:39` |
| B006 | ahp_storage | ahp approval history and downstream provenance | Assertions satisfied (3.213 s) | Pass | `backend/test_ahp_storage.py:11` |
| B007 | ai_storage | ai consent generation approval provenance and conflicts | Assertions satisfied (3.678 s) | Pass | `backend/test_ai_storage.py:11` |
| B008 | ai_weighting | strict schema ids ranges total and explanations | Assertions satisfied (0.002 s) | Pass | `backend/test_ai_weighting.py:11` |
| B009 | ai_weighting | context allowlist and provider prompt | Assertions satisfied (0.001 s) | Pass | `backend/test_ai_weighting.py:20` |
| B010 | ai_weighting | ai provenance in pdf | Assertions satisfied (0.052 s) | Pass | `backend/test_ai_weighting.py:34` |
| B011 | auth | default origins allow the local vite fallback port | Assertions satisfied (0.001 s) | Pass | `backend/test_auth.py:13` |
| B012 | auth | passwords roles and origins | Assertions satisfied (0.662 s) | Pass | `backend/test_auth.py:24` |
| B013 | auth | real sessions permissions account lifecycle and attribution | Assertions satisfied (5.491 s) | Pass | `backend/test_auth.py:44` |
| B014 | cloudflare_ai | validation and fixed endpoint | Assertions satisfied (0.001 s) | Pass | `backend/test_cloudflare_ai.py:11` |
| B015 | cloudflare_ai | verified save and failure keep previous credentials | Assertions satisfied (0.027 s) | Pass | `backend/test_cloudflare_ai.py:17` |
| B016 | cloudflare_ai | transport payload and private errors | Assertions satisfied (0.004 s) | Pass | `backend/test_cloudflare_ai.py:33` |
| B017 | cloudflare_ai | malformed response is private | Assertions satisfied (0.001 s) | Pass | `backend/test_cloudflare_ai.py:52` |
| B018 | cloudflare_ai | structured response object is preserved for schema validation | Assertions satisfied (0.001 s) | Pass | `backend/test_cloudflare_ai.py:63` |
| B019 | cloudflare_ai | duplicate keys rejected even for structured output | Assertions satisfied (0.001 s) | Pass | `backend/test_cloudflare_ai.py:74` |
| B020 | connection_pool | reuse reset rollback broken connection and shutdown | Assertions satisfied (0.367 s) | Pass | `backend/test_connection_pool.py:10` |
| B021 | decisions | required reasons and confirmation | Assertions satisfied (0.001 s) | Pass | `backend/test_decisions.py:10` |
| B022 | decisions | decision history retries and stale inputs | Assertions satisfied (3.030 s) | Pass | `backend/test_decisions.py:19` |
| B023 | eligibility | determination requires notes[passed] | Assertions satisfied (0.001 s) | Pass | `backend/test_eligibility.py:13` |
| B024 | eligibility | determination requires notes[failed] | Assertions satisfied (0.001 s) | Pass | `backend/test_eligibility.py:13` |
| B025 | eligibility | eligibility derivation and invalidation | Assertions satisfied (0.001 s) | Pass | `backend/test_eligibility.py:17` |
| B026 | eligibility | review persistence gates and isolation | Assertions satisfied (2.352 s) | Pass | `backend/test_eligibility.py:38` |
| B027 | evidence | pdf text content hash and filename validation | Assertions satisfied (0.021 s) | Pass | `backend/test_evidence.py:14` |
| B028 | evidence | evidence change invalidates review but not general eligibility | Assertions satisfied (0.001 s) | Pass | `backend/test_evidence.py:24` |
| B029 | evidence | saved report preserves attachment identity and hash | Assertions satisfied (0.045 s) | Pass | `backend/test_evidence.py:37` |
| B030 | evidence_storage | cloud evidence review versions downloads and history | Assertions satisfied (3.591 s) | Pass | `backend/test_evidence_storage.py:12` |
| B031 | global_search | search requires authentication | Assertions satisfied (0.072 s) | Pass | `backend/test_global_search.py:20` |
| B032 | global_search | search groups limits permissions and literal input | Assertions satisfied (3.985 s) | Pass | `backend/test_global_search.py:26` |
| B033 | health | health | Assertions satisfied (0.008 s) | Pass | `backend/test_health.py:5` |
| B034 | manual_journey | manual journey with mandatory checks and report | Assertions satisfied (4.265 s) | Pass | `backend/test_manual_journey.py:14` |
| B035 | matrix | matrix ranges missing and price review | Assertions satisfied (0.001 s) | Pass | `backend/test_matrix.py:9` |
| B036 | matrix | matrix persistence and conflicts | Assertions satisfied (3.701 s) | Pass | `backend/test_matrix.py:18` |
| B037 | matrix | recovery requires matching meaning currency and current validation | Assertions satisfied (0.001 s) | Pass | `backend/test_matrix.py:77` |
| B038 | projects | invalid input[changes0] | Assertions satisfied (0.013 s) | Pass | `backend/test_projects.py:14` |
| B039 | projects | invalid input[changes1] | Assertions satisfied (0.015 s) | Pass | `backend/test_projects.py:14` |
| B040 | projects | invalid input[changes2] | Assertions satisfied (0.014 s) | Pass | `backend/test_projects.py:14` |
| B041 | projects | invalid input[changes3] | Assertions satisfied (0.013 s) | Pass | `backend/test_projects.py:14` |
| B042 | projects | invalid input[changes4] | Assertions satisfied (0.012 s) | Pass | `backend/test_projects.py:14` |
| B043 | projects | storage error is private | Assertions satisfied (0.007 s) | Pass | `backend/test_projects.py:18` |
| B044 | projects | persistence migration and retry | Assertions satisfied (5.318 s) | Pass | `backend/test_projects.py:26` |
| B045 | projects | criterion validation[change0] | Assertions satisfied (0.002 s) | Pass | `backend/test_projects.py:156` |
| B046 | projects | criterion validation[change1] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B047 | projects | criterion validation[change2] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B048 | projects | criterion validation[change3] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B049 | projects | criterion validation[change4] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B050 | projects | criterion validation[change5] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B051 | projects | criterion validation[change6] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:156` |
| B052 | projects | criteria configuration validation | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:163` |
| B053 | projects | manual weight rejects invalid values[-1] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:182` |
| B054 | projects | manual weight rejects invalid values[100.01] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:182` |
| B055 | projects | manual weight rejects invalid values[NaN] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:182` |
| B056 | projects | manual weight rejects invalid values[Infinity] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:182` |
| B057 | projects | manual weight rejects invalid values[1.001] | Assertions satisfied (0.001 s) | Pass | `backend/test_projects.py:182` |
| B058 | recommendation | recommendation context uses anonymous supplier references | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:43` |
| B059 | recommendation | recommendation context includes saved sensitivity results | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:56` |
| B060 | recommendation | parse recommendation accepts supplier and tie shapes | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:76` |
| B061 | recommendation | parse recommendation rejects invalid or duplicate json | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:86` |
| B062 | recommendation | fenced json is unwrapped without weakening validation | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:95` |
| B063 | recommendation | generation sends only anonymous derived data and restores names | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:111` |
| B064 | recommendation | explanations follow actual ranking and priorities[weights0-Confidential Alpha-C1-lower Price-Quality] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:168` |
| B065 | recommendation | explanations follow actual ranking and priorities[weights1-Confidential Beta-C2-higher Quality-Price] | Assertions satisfied (0.002 s) | Pass | `backend/test_recommendation.py:168` |
| B066 | recommendation | valid lower weight selection keeps highest priority without rejection | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:194` |
| B067 | recommendation | accepts provider returning verified candidate objects | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:211` |
| B068 | recommendation | model can select a verified advantage outside top three | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:227` |
| B069 | recommendation | rejects unsupported model selections[selection0] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B070 | recommendation | rejects unsupported model selections[selection1] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B071 | recommendation | rejects unsupported model selections[selection2] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B072 | recommendation | rejects unsupported model selections[selection3] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B073 | recommendation | rejects unsupported model selections[selection4] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B074 | recommendation | rejects unsupported model selections[selection5] | Assertions satisfied (0.002 s) | Pass | `backend/test_recommendation.py:265` |
| B075 | recommendation | rejects unsupported model selections[selection6] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B076 | recommendation | rejects unsupported model selections[selection7] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B077 | recommendation | rejects unsupported model selections[selection8] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B078 | recommendation | rejects unsupported model selections[selection9] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B079 | recommendation | rejects unsupported model selections[selection10] | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:265` |
| B080 | recommendation | rejects competitor advantage as a reason | Assertions satisfied (0.001 s) | Pass | `backend/test_recommendation.py:274` |
| B081 | recommendation | recommendation endpoint uses saved ranking and handles failures | Assertions satisfied (0.058 s) | Pass | `backend/test_recommendation.py:287` |
| B082 | recommendation | recommendation requires authentication | Assertions satisfied (0.007 s) | Pass | `backend/test_recommendation.py:382` |
| B083 | reports | pdf matches saved decision[approve] | Assertions satisfied (0.060 s) | Pass | `backend/test_reports.py:19` |
| B084 | reports | pdf matches saved decision[alternative] | Assertions satisfied (0.057 s) | Pass | `backend/test_reports.py:19` |
| B085 | reports | pdf matches saved decision[defer] | Assertions satisfied (0.056 s) | Pass | `backend/test_reports.py:19` |
| B086 | reports | saved report endpoint never reads current drafts | Assertions satisfied (0.051 s) | Pass | `backend/test_reports.py:29` |
| B087 | reports | long reason and large tables paginate | Assertions satisfied (0.144 s) | Pass | `backend/test_reports.py:48` |
| B088 | reports | pdf rejects unsupported glyphs instead of corrupting supplier names | Assertions satisfied (0.002 s) | Pass | `backend/test_reports.py:59` |
| B089 | saved_sensitivity | saved scenario validation and report | Assertions satisfied (0.043 s) | Pass | `backend/test_saved_sensitivity.py:13` |
| B090 | saved_sensitivity | cloud saved scenarios and decision snapshot | Assertions satisfied (2.396 s) | Pass | `backend/test_saved_sensitivity.py:26` |
| B091 | sensitivity | scenario weight validation | Assertions satisfied (0.001 s) | Pass | `backend/test_sensitivity.py:9` |
| B092 | sensitivity | scenario reversal and stale baseline | Assertions satisfied (0.020 s) | Pass | `backend/test_sensitivity.py:14` |
| B093 | topsis | worked symmetric example | Assertions satisfied (0.001 s) | Pass | `backend/test_topsis.py:8` |
| B094 | topsis | ties zero weights and degenerate cases | Assertions satisfied (0.001 s) | Pass | `backend/test_topsis.py:16` |
| B095 | topsis | scale invariance | Assertions satisfied (0.001 s) | Pass | `backend/test_topsis.py:25` |
| B096 | user_profile | image validation decodes and reencodes supported images[image/jpeg-JPEG] | Assertions satisfied (0.018 s) | Pass | `backend/test_user_profile.py:33` |
| B097 | user_profile | image validation decodes and reencodes supported images[image/png-PNG] | Assertions satisfied (0.001 s) | Pass | `backend/test_user_profile.py:33` |
| B098 | user_profile | image validation decodes and reencodes supported images[image/webp-WEBP] | Assertions satisfied (0.064 s) | Pass | `backend/test_user_profile.py:33` |
| B099 | user_profile | image validation rejects forged and unsupported content | Assertions satisfied (0.001 s) | Pass | `backend/test_user_profile.py:42` |
| B100 | user_profile | anonymous profile requests are rejected | Assertions satisfied (0.034 s) | Pass | `backend/test_user_profile.py:53` |
| B101 | user_profile | profile persistence permissions and migrations | Assertions satisfied (13.441 s) | Pass | `backend/test_user_profile.py:66` |
| B102 | workflow | draft setup weights and ready stages | Assertions satisfied (0.002 s) | Pass | `backend/test_workflow.py:26` |
| B103 | workflow | evaluation decision deferral and stale inputs | Assertions satisfied (0.001 s) | Pass | `backend/test_workflow.py:39` |
| B104 | workflow | ai context and supplier changes invalidate current decision | Assertions satisfied (0.001 s) | Pass | `backend/test_workflow.py:53` |
| B105 | workflow_read | one read preserves workflow states precision and latest versions | Assertions satisfied (0.677 s) | Pass | `backend/test_workflow_read.py:15` |
| B106 | workspace | directories template lifecycle atomic apply and saved reports | Assertions satisfied (1.215 s) | Pass | `backend/test_workspace.py:11` |
| B107 | configuration | rejects unsafe or ambiguous origins[] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B108 | configuration | rejects unsafe or ambiguous origins[http://example.com] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B109 | configuration | rejects unsafe or ambiguous origins[https://example.com/] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B110 | configuration | rejects unsafe or ambiguous origins[https://example.com/path] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B111 | configuration | rejects unsafe or ambiguous origins[https://user:secret@example.com] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B112 | configuration | rejects unsafe or ambiguous origins[https://example.com?secret=x] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:10` |
| B113 | configuration | no local database fallback | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:13` |
| B114 | configuration | valid separate https service | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:16` |
| B115 | configuration | database transport must require tls | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:19` |
| B116 | configuration | render uses assigned address before validating login origin | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:22` |
| B117 | configuration | render mode rejects unexpected runtime addresses[] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B118 | configuration | render mode rejects unexpected runtime addresses[http://example.onrender.com] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B119 | configuration | render mode rejects unexpected runtime addresses[https://other.example.com] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B120 | configuration | render mode rejects unexpected runtime addresses[https://example.onrender.com/path] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B121 | configuration | render mode rejects unexpected runtime addresses[https://user:secret@example.onrender.com] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B122 | configuration | render mode rejects unexpected runtime addresses[https://example.onrender.com:443] | Assertions satisfied (0.001 s) | Pass | `deploy/tests/test_configuration.py:29` |
| B123 | configuration | render mode requires render runtime | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:34` |
| B124 | configuration | explicit custom domain is not replaced by render address | Assertions satisfied (0.000 s) | Pass | `deploy/tests/test_configuration.py:37` |

## Browser control and responsive cases

Existing Chrome tests ran against the Vite UI with isolated network fixtures, including a signed-in test identity. Their names describe expected behavior. Tests cover controls, forms, status messages, menu focus, invalid input, retries, keyboard navigation, scroll and viewports. These results do not prove that every possible interaction, device, assistive technology or real API combination works.

| Test ID | Module | Test scenario and expected behavior | Actual result | Status | Evidence |
|---|---|---|---|---|---|
| U001 | accounts | administrator creates a role-specific account, retries safely and resets its initial password | Assertions satisfied (3.82 s) | Pass | `frontend/tests/accounts.spec.ts:2` |
| U002 | ai | AI consent, unavailable retry, edits, exact total, approval and reload | Assertions satisfied (5.49 s) | Pass | `frontend/tests/ai.spec.ts:2` |
| U003 | ahp | AHP incomplete, inconsistent, save retry, approval and reopening | Assertions satisfied (5.67 s) | Pass | `frontend/tests/ahp.spec.ts:2` |
| U004 | ai | AI weighting sections remain usable at 1440px | Assertions satisfied (2.62 s) | Pass | `frontend/tests/ai.spec.ts:31` |
| U005 | ahp | AHP control groups and history remain usable at 1440px | Assertions satisfied (2.76 s) | Pass | `frontend/tests/ahp.spec.ts:26` |
| U006 | accounts | account list remains readable and accessible at 1440px | Assertions satisfied (4.56 s) | Pass | `frontend/tests/accounts.spec.ts:16` |
| U007 | ai | AI weighting sections remain usable at 320px | Assertions satisfied (2.36 s) | Pass | `frontend/tests/ai.spec.ts:31` |
| U008 | ahp | AHP control groups and history remain usable at 320px | Assertions satisfied (2.50 s) | Pass | `frontend/tests/ahp.spec.ts:26` |
| U009 | accounts | account list remains readable and accessible at 320px | Assertions satisfied (2.63 s) | Pass | `frontend/tests/accounts.spec.ts:16` |
| U010 | auth | sign-in outage retry, identity, csrf, session expiry and no browser token storage | Assertions satisfied (2.63 s) | Pass | `frontend/tests/auth.spec.ts:4` |
| U011 | accounts | create account groups and keyboard order at 1440px | Assertions satisfied (2.88 s) | Pass | `frontend/tests/accounts.spec.ts:56` |
| U012 | auth | sign-in validates fields, toggles password visibility and blocks duplicate requests | Assertions satisfied (2.12 s) | Pass | `frontend/tests/auth.spec.ts:16` |
| U013 | criteria | criteria configure, validate, recover failed saves and reopen saved revision | Assertions satisfied (5.22 s) | Pass | `frontend/tests/criteria.spec.ts:2` |
| U014 | auth | sign-in layout fits 1440px | Assertions satisfied (1.41 s) | Pass | `frontend/tests/auth.spec.ts:34` |
| U015 | accounts | create account groups and keyboard order at 320px | Assertions satisfied (2.82 s) | Pass | `frontend/tests/accounts.spec.ts:56` |
| U016 | auth | sign-in layout fits 1024px | Assertions satisfied (1.77 s) | Pass | `frontend/tests/auth.spec.ts:34` |
| U017 | criteria | active criterion is distinct from scoring selection at 1440px | Assertions satisfied (2.45 s) | Pass | `frontend/tests/criteria.spec.ts:27` |
| U018 | auth | sign-in layout fits 768px | Assertions satisfied (1.49 s) | Pass | `frontend/tests/auth.spec.ts:34` |
| U019 | accounts | account edit layout and keyboard order at 1440px | Assertions satisfied (3.23 s) | Pass | `frontend/tests/accounts.spec.ts:88` |
| U020 | criteria | active criterion is distinct from scoring selection at 320px | Assertions satisfied (2.69 s) | Pass | `frontend/tests/criteria.spec.ts:27` |
| U021 | auth | sign-in layout fits 375px | Assertions satisfied (1.68 s) | Pass | `frontend/tests/auth.spec.ts:34` |
| U022 | accounts | account edit layout and keyboard order at 320px | Assertions satisfied (2.93 s) | Pass | `frontend/tests/accounts.spec.ts:88` |
| U023 | auth | sign-in layout fits 320px | Assertions satisfied (1.41 s) | Pass | `frontend/tests/auth.spec.ts:34` |
| U024 | criteria | criteria save and weighting actions fit and remain keyboard accessible at 1440px | Assertions satisfied (2.77 s) | Pass | `frontend/tests/criteria.spec.ts:61` |
| U025 | auth | sign out sends csrf and clears visible workspace after confirmation | Assertions satisfied (1.90 s) | Pass | `frontend/tests/auth.spec.ts:45` |
| U026 | criteria | criteria save and weighting actions fit and remain keyboard accessible at 320px | Assertions satisfied (2.31 s) | Pass | `frontend/tests/criteria.spec.ts:61` |
| U027 | auth | first account setup offers local administrator tool without public registration | Assertions satisfied (1.32 s) | Pass | `frontend/tests/auth.spec.ts:49` |
| U028 | dashboard | dashboard real totals, status filtering, search, pagination and workflow navigation | Assertions satisfied (3.80 s) | Pass | `frontend/tests/dashboard.spec.ts:2` |
| U029 | dashboard | dashboard unavailable state does not invent zero totals and retry recovers | Assertions satisfied (1.67 s) | Pass | `frontend/tests/dashboard.spec.ts:23` |
| U030 | auth | change password opens at the top from a scrolled workspace at 1440x850 | Assertions satisfied (3.33 s) | Pass | `frontend/tests/auth.spec.ts:53` |
| U031 | decision | confirm alternative, retry safely, revise to deferral and preserve history | Assertions satisfied (3.86 s) | Pass | `frontend/tests/decision.spec.ts:3` |
| U032 | dashboard | backend outage explains server availability and retry restores saved counts | Assertions satisfied (1.86 s) | Pass | `frontend/tests/dashboard.spec.ts:34` |
| U033 | auth | change password opens at the top from a scrolled workspace at 320x850 | Assertions satisfied (2.35 s) | Pass | `frontend/tests/auth.spec.ts:53` |
| U034 | dashboard | recent activity table remains readable and accessible at 1440px | Assertions satisfied (3.16 s) | Pass | `frontend/tests/dashboard.spec.ts:51` |
| U035 | decision | saved decision summary and actions fit 1440px | Assertions satisfied (4.05 s) | Pass | `frontend/tests/decision.spec.ts:31` |
| U036 | auth | change password opens at the top from a scrolled workspace at 320x320 | Assertions satisfied (2.79 s) | Pass | `frontend/tests/auth.spec.ts:53` |
| U037 | auth | required password change retains its guidance and sign-out action | Assertions satisfied (1.19 s) | Pass | `frontend/tests/auth.spec.ts:90` |
| U038 | dashboard | recent activity table remains readable and accessible at 320px | Assertions satisfied (2.95 s) | Pass | `frontend/tests/dashboard.spec.ts:51` |
| U039 | decision | saved decision summary and actions fit 320px | Assertions satisfied (3.80 s) | Pass | `frontend/tests/decision.spec.ts:31` |
| U040 | auth | password form busy and error updates do not reset scrolling | Assertions satisfied (2.11 s) | Pass | `frontend/tests/auth.spec.ts:102` |
| U041 | dashboard | activity scrolling hint follows viewport and table content changes | Assertions satisfied (2.80 s) | Pass | `frontend/tests/dashboard.spec.ts:100` |
| U042 | decision | officers see the saved deferred decision without a revision action | Assertions satisfied (1.69 s) | Pass | `frontend/tests/decision.spec.ts:80` |
| U043 | auth | Approver reads review notes and downloads evidence without editing at phone width | Assertions satisfied (2.49 s) | Pass | `frontend/tests/auth.spec.ts:129` |
| U044 | eligibility | eligibility cancellation, failed save and persistence | Assertions satisfied (4.30 s) | Pass | `frontend/tests/eligibility.spec.ts:2` |
| U045 | evidence | evidence upload retry, review revision, cloud download and removal | Assertions satisfied (2.84 s) | Pass | `frontend/tests/evidence.spec.ts:2` |
| U046 | decision | decision summary shows an absent reason without altering recorded reasons | Assertions satisfied (4.72 s) | Pass | `frontend/tests/decision.spec.ts:98` |
| U047 | evidence | review dialog cannot close while a mocked evidence upload is busy | Assertions satisfied (1.99 s) | Pass | `frontend/tests/evidence.spec.ts:29` |
| U048 | eligibility | eligibility guidance, table and continuation remain clear at 1440px | Assertions satisfied (2.63 s) | Pass | `frontend/tests/eligibility.spec.ts:37` |
| U049 | global-search | debounces, groups results, navigates by keyboard and clears the query | Assertions satisfied (2.95 s) | Pass | `frontend/tests/global-search.spec.ts:24` |
| U050 | eligibility | eligibility guidance, table and continuation remain clear at 320px | Assertions satisfied (2.08 s) | Pass | `frontend/tests/eligibility.spec.ts:37` |
| U051 | matrix-recovery | recovery requires explicit copy and save, keeps typed entries on failure and does not calculate early | Assertions satisfied (2.69 s) | Pass | `frontend/tests/matrix-recovery.spec.ts:2` |
| U052 | global-search | failure, retry, empty results and clear remain distinct | Assertions satisfied (2.55 s) | Pass | `frontend/tests/global-search.spec.ts:40` |
| U053 | matrix | matrix saves drafts, validates ranges and reopens | Assertions satisfied (2.60 s) | Pass | `frontend/tests/matrix.spec.ts:2` |
| U054 | eligibility | review dialog keeps controls accessible at 1440x900 | Assertions satisfied (2.81 s) | Pass | `frontend/tests/eligibility.spec.ts:85` |
| U055 | global-search | outdated responses do not replace newer results | Assertions satisfied (3.09 s) | Pass | `frontend/tests/global-search.spec.ts:50` |
| U056 | eligibility | review dialog keeps controls accessible at 320x400 | Assertions satisfied (2.23 s) | Pass | `frontend/tests/eligibility.spec.ts:85` |
| U057 | matrix | matrix supplier column and controls remain usable at 1440px | Assertions satisfied (2.77 s) | Pass | `frontend/tests/matrix.spec.ts:23` |
| U058 | global-search | search opens the Suppliers project context | Assertions satisfied (2.00 s) | Pass | `frontend/tests/global-search.spec.ts:66` |
| U059 | eligibility | review dialog keeps controls accessible at 320x300 | Assertions satisfied (2.65 s) | Pass | `frontend/tests/eligibility.spec.ts:85` |
| U060 | matrix | matrix supplier column and controls remain usable at 320px | Assertions satisfied (3.01 s) | Pass | `frontend/tests/matrix.spec.ts:23` |
| U061 | global-search | search opens the Evaluations project context | Assertions satisfied (2.28 s) | Pass | `frontend/tests/global-search.spec.ts:66` |
| U062 | matrix | approver matrix controls remain read-only | Assertions satisfied (1.29 s) | Pass | `frontend/tests/matrix.spec.ts:99` |
| U063 | navigation | desktop sidebar toggles, shows keyboard tooltips, persists and keeps navigation functional | Assertions satisfied (3.52 s) | Pass | `frontend/tests/navigation.spec.ts:20` |
| U064 | page-reads | sign-out discards remembered rows before the next account signs in | Assertions satisfied (1.53 s) | Pass | `frontend/tests/page-reads.spec.ts:3` |
| U065 | global-search | search opens the Reports project context | Assertions satisfied (2.61 s) | Pass | `frontend/tests/global-search.spec.ts:66` |
| U066 | page-reads | workspace return navigation renders known rows immediately, shares reads and hides failed refresh data | Assertions satisfied (1.93 s) | Pass | `frontend/tests/page-reads.spec.ts:14` |
| U067 | navigation | breadcrumbs follow project routes and navigate to their ancestors | Assertions satisfied (2.15 s) | Pass | `frontend/tests/navigation.spec.ts:65` |
| U068 | global-search | search navigation preserves the existing unsaved criteria warning | Assertions satisfied (2.23 s) | Pass | `frontend/tests/global-search.spec.ts:76` |
| U069 | page-reads | account return navigation shows known rows but waits for fresh permission-checked data before editing | Assertions satisfied (1.86 s) | Pass | `frontend/tests/page-reads.spec.ts:26` |
| U070 | global-search | workspace and account menus are mutually exclusive and shortcuts respect roles | Assertions satisfied (2.06 s) | Pass | `frontend/tests/global-search.spec.ts:87` |
| U071 | navigation | navigation remains usable at 768px | Assertions satisfied (2.88 s) | Pass | `frontend/tests/navigation.spec.ts:82` |
| U072 | page-reads | menu focus preloads once and successful writes invalidate remembered workspace data | Assertions satisfied (2.08 s) | Pass | `frontend/tests/page-reads.spec.ts:37` |
| U073 | global-search | officers do not see the account management shortcut | Assertions satisfied (1.83 s) | Pass | `frontend/tests/global-search.spec.ts:101` |
| U074 | profile | profile loading reports a missing endpoint and retries successfully | Assertions satisfied (2.16 s) | Pass | `frontend/tests/profile.spec.ts:25` |
| U075 | navigation | navigation remains usable at 375px | Assertions satisfied (4.02 s) | Pass | `frontend/tests/navigation.spec.ts:82` |
| U076 | global-search | search and workspace fit 1440px | Assertions satisfied (2.98 s) | Pass | `frontend/tests/global-search.spec.ts:108` |
| U077 | profile | both account menus support keyboard, outside clicks and profile actions | Assertions satisfied (3.52 s) | Pass | `frontend/tests/profile.spec.ts:39` |
| U078 | global-search | search and workspace fit 1024px | Assertions satisfied (2.80 s) | Pass | `frontend/tests/global-search.spec.ts:108` |
| U079 | navigation | navigation remains usable at 320px | Assertions satisfied (4.22 s) | Pass | `frontend/tests/navigation.spec.ts:82` |
| U080 | global-search | search and workspace fit 768px | Assertions satisfied (2.70 s) | Pass | `frontend/tests/global-search.spec.ts:108` |
| U081 | navigation | officer cannot use account management from the sidebar | Assertions satisfied (1.99 s) | Pass | `frontend/tests/navigation.spec.ts:97` |
| U082 | navigation | approver cannot use account management from the sidebar | Assertions satisfied (2.15 s) | Pass | `frontend/tests/navigation.spec.ts:97` |
| U083 | profile | photo preview, save, replace, refresh, sign-in and remove stay synchronized | Assertions satisfied (6.43 s) | Pass | `frontend/tests/profile.spec.ts:58` |
| U084 | global-search | search and workspace fit 375px | Assertions satisfied (4.15 s) | Pass | `frontend/tests/global-search.spec.ts:108` |
| U085 | project-loading | list navigation renders known data while refreshing, shares pending reads and hides failed totals | Assertions satisfied (3.61 s) | Pass | `frontend/tests/project-loading.spec.ts:3` |
| U086 | profile | profile name updates account controls and protects read-only fields | Assertions satisfied (4.18 s) | Pass | `frontend/tests/profile.spec.ts:83` |
| U087 | global-search | search and workspace fit 320px | Assertions satisfied (4.50 s) | Pass | `frontend/tests/global-search.spec.ts:108` |
| U088 | project-loading | a late list failure cannot overwrite the new-project form | Assertions satisfied (2.85 s) | Pass | `frontend/tests/project-loading.spec.ts:20` |
| U089 | profile | account menus and profile fit 1440px | Assertions satisfied (3.46 s) | Pass | `frontend/tests/profile.spec.ts:95` |
| U090 | global-search | mobile search and workspace remain visible in a short viewport | Assertions satisfied (3.08 s) | Pass | `frontend/tests/global-search.spec.ts:122` |
| U091 | profile | account menus and profile fit 1024px | Assertions satisfied (2.20 s) | Pass | `frontend/tests/profile.spec.ts:95` |
| U092 | profile | account menus and profile fit 768px | Assertions satisfied (2.13 s) | Pass | `frontend/tests/profile.spec.ts:95` |
| U093 | rankings | rankings calculate from a saved matrix and flag stale snapshots | Assertions satisfied (3.54 s) | Pass | `frontend/tests/rankings.spec.ts:2` |
| U094 | projects | save failure preserves entries, retry and reopen survive refresh | Assertions satisfied (8.15 s) | Pass | `frontend/tests/projects.spec.ts:2` |
| U095 | profile | account menus and profile fit 375px | Assertions satisfied (2.58 s) | Pass | `frontend/tests/profile.spec.ts:95` |
| U096 | profile | account menus and profile fit 320px | Assertions satisfied (2.04 s) | Pass | `frontend/tests/profile.spec.ts:95` |
| U097 | rankings | ranking results stay readable and navigable at 1440px | Assertions satisfied (4.44 s) | Pass | `frontend/tests/rankings.spec.ts:23` |
| U098 | projects | budget guidance follows currency and wraps at 1440px | Assertions satisfied (3.27 s) | Pass | `frontend/tests/projects.spec.ts:110` |
| U099 | rankings | ranking results stay readable and navigable at 320px | Assertions satisfied (3.35 s) | Pass | `frontend/tests/rankings.spec.ts:23` |
| U100 | report | saved version report, PDF retry and decision navigation | Assertions satisfied (3.38 s) | Pass | `frontend/tests/report.spec.ts:3` |
| U101 | projects | budget guidance follows currency and wraps at 320px | Assertions satisfied (3.10 s) | Pass | `frontend/tests/projects.spec.ts:110` |
| U102 | projects | project list keeps names visible and actions reachable at 1440px | Assertions satisfied (3.37 s) | Pass | `frontend/tests/projects.spec.ts:141` |
| U103 | report | saved report summary retains its fields and wraps at 1440px | Assertions satisfied (4.84 s) | Pass | `frontend/tests/report.spec.ts:24` |
| U104 | rankings | AI recommendation retries failures and retains only current rankings without repeated requests | Assertions satisfied (6.73 s) | Pass | `frontend/tests/rankings.spec.ts:69` |
| U105 | projects | project list keeps names visible and actions reachable at 768px | Assertions satisfied (4.76 s) | Pass | `frontend/tests/projects.spec.ts:141` |
| U106 | report | saved report summary retains its fields and wraps at 320px | Assertions satisfied (4.25 s) | Pass | `frontend/tests/report.spec.ts:24` |
| U107 | rankings | a concurrent ranking change disables retry until rankings are recalculated | Assertions satisfied (2.45 s) | Pass | `frontend/tests/rankings.spec.ts:145` |
| U108 | report | report errors remain visible outside the summary and disable PDF download | Assertions satisfied (3.04 s) | Pass | `frontend/tests/report.spec.ts:55` |
| U109 | rankings | tied AI recommendation does not select one supplier | Assertions satisfied (3.25 s) | Pass | `frontend/tests/rankings.spec.ts:159` |
| U110 | projects | project list keeps names visible and actions reachable at 375px | Assertions satisfied (5.99 s) | Pass | `frontend/tests/projects.spec.ts:141` |
| U111 | rankings | approvers can continue from rankings without the preparation-only analysis action | Assertions satisfied (3.08 s) | Pass | `frontend/tests/rankings.spec.ts:181` |
| U112 | projects | project list keeps names visible and actions reachable at 320px | Assertions satisfied (3.20 s) | Pass | `frontend/tests/projects.spec.ts:141` |
| U113 | report | saved evidence and eligibility remain readable at 1440px | Assertions satisfied (6.27 s) | Pass | `frontend/tests/report.spec.ts:67` |
| U114 | responsive | workflow indicator describes previous steps without claiming completion | Assertions satisfied (3.51 s) | Pass | `frontend/tests/responsive.spec.ts:3` |
| U115 | projects | project status and stage stay separate and unclipped at 1440px | Assertions satisfied (2.79 s) | Pass | `frontend/tests/projects.spec.ts:194` |
| U116 | report | saved evidence and eligibility remain readable at 320px | Assertions satisfied (4.75 s) | Pass | `frontend/tests/report.spec.ts:67` |
| U117 | projects | project status and stage stay separate and unclipped at 768px | Assertions satisfied (2.88 s) | Pass | `frontend/tests/projects.spec.ts:194` |
| U118 | projects | project status and stage stay separate and unclipped at 375px | Assertions satisfied (2.53 s) | Pass | `frontend/tests/projects.spec.ts:194` |
| U119 | responsive | navigation, forms, tables and review dialog fit 375px | Assertions satisfied (7.21 s) | Pass | `frontend/tests/responsive.spec.ts:22` |
| U120 | report | saved AI assistance remains readable at 1440px | Assertions satisfied (4.64 s) | Pass | `frontend/tests/report.spec.ts:110` |
| U121 | projects | project status and stage stay separate and unclipped at 320px | Assertions satisfied (3.25 s) | Pass | `frontend/tests/projects.spec.ts:194` |
| U122 | responsive | navigation, forms, tables and review dialog fit 768px | Assertions satisfied (5.45 s) | Pass | `frontend/tests/responsive.spec.ts:22` |
| U123 | report | saved AI assistance remains readable at 320px | Assertions satisfied (4.01 s) | Pass | `frontend/tests/report.spec.ts:110` |
| U124 | saved-sensitivity | saved scenarios retry with same identity, survive reload and remain advisory | Assertions satisfied (4.32 s) | Pass | `frontend/tests/saved-sensitivity.spec.ts:2` |
| U125 | report | saved sensitivity text remains unchanged and readable at 1440px | Assertions satisfied (3.07 s) | Pass | `frontend/tests/report.spec.ts:142` |
| U126 | sensitivity | scenario total, retry, comparison, reset and stale baseline | Assertions satisfied (3.53 s) | Pass | `frontend/tests/sensitivity.spec.ts:2` |
| U127 | sensitivity | weight inputs align within each responsive row when labels wrap | Assertions satisfied (1.84 s) | Pass | `frontend/tests/sensitivity.spec.ts:20` |
| U128 | saved-sensitivity | saved scenario cards and weight controls fit 1440px | Assertions satisfied (4.44 s) | Pass | `frontend/tests/saved-sensitivity.spec.ts:35` |
| U129 | report | saved sensitivity text remains unchanged and readable at 320px | Assertions satisfied (3.09 s) | Pass | `frontend/tests/report.spec.ts:142` |
| U130 | subpage-loading | nested pages load before metadata, share pending metadata and refresh editable project details | Assertions satisfied (2.50 s) | Pass | `frontend/tests/subpage-loading.spec.ts:4` |
| U131 | report | saved report detail sections remain readable at 1440px | Assertions satisfied (3.48 s) | Pass | `frontend/tests/report.spec.ts:188` |
| U132 | subpage-loading | late metadata for another project cannot change the current sub-page | Assertions satisfied (1.93 s) | Pass | `frontend/tests/subpage-loading.spec.ts:19` |
| U133 | saved-sensitivity | saved scenario cards and weight controls fit 320px | Assertions satisfied (4.96 s) | Pass | `frontend/tests/saved-sensitivity.spec.ts:35` |
| U134 | saved-sensitivity | viewing a saved scenario focuses its notice at 1440px | Assertions satisfied (3.72 s) | Pass | `frontend/tests/saved-sensitivity.spec.ts:91` |
| U135 | suppliers | supplier records persist through reload, edits and removal; failed saves retain entries | Assertions satisfied (7.22 s) | Pass | `frontend/tests/suppliers.spec.ts:2` |
| U136 | saved-sensitivity | viewing a saved scenario focuses its notice at 320px | Assertions satisfied (4.00 s) | Pass | `frontend/tests/saved-sensitivity.spec.ts:91` |
| U137 | suppliers | supplier loading and error do not show a saved count until retry succeeds | Assertions satisfied (1.70 s) | Pass | `frontend/tests/suppliers.spec.ts:45` |
| U138 | weighting-stale-load | late initial matrix response cannot erase typed values | Assertions satisfied (2.40 s) | Pass | `frontend/tests/weighting-stale-load.spec.ts:2` |
| U139 | report | saved report detail sections remain readable at 320px | Assertions satisfied (11.73 s) | Pass | `frontend/tests/report.spec.ts:188` |
| U140 | suppliers | add supplier dialog supports keyboard, recovery and focus at 1440px | Assertions satisfied (4.20 s) | Pass | `frontend/tests/suppliers.spec.ts:63` |
| U141 | weighting-stale-load | late initial ai response cannot erase edits | Assertions satisfied (2.97 s) | Pass | `frontend/tests/weighting-stale-load.spec.ts:14` |
| U142 | weighting-stale-load | late initial ahp response cannot erase edits | Assertions satisfied (2.00 s) | Pass | `frontend/tests/weighting-stale-load.spec.ts:14` |
| U143 | suppliers | add supplier dialog supports keyboard, recovery and focus at 320px | Assertions satisfied (3.50 s) | Pass | `frontend/tests/suppliers.spec.ts:63` |
| U144 | weighting | manual weighting draft, exact total, failed save, approval and reopening | Assertions satisfied (5.29 s) | Pass | `frontend/tests/weighting.spec.ts:2` |
| U145 | suppliers | supplier actions remain usable with keyboard at 1440px | Assertions satisfied (2.74 s) | Pass | `frontend/tests/suppliers.spec.ts:119` |
| U146 | weighting | manual weighting action groups remain usable at 1440px | Assertions satisfied (2.91 s) | Pass | `frontend/tests/weighting.spec.ts:22` |
| U147 | workspace | workspace navigation, supplier search/copy, evaluation filters and versioned PDF retry | Assertions satisfied (3.41 s) | Pass | `frontend/tests/workspace.spec.ts:10` |
| U148 | suppliers | supplier actions remain usable with keyboard at 375px | Assertions satisfied (2.70 s) | Pass | `frontend/tests/suppliers.spec.ts:119` |
| U149 | weighting | manual weighting action groups remain usable at 320px | Assertions satisfied (2.80 s) | Pass | `frontend/tests/weighting.spec.ts:22` |
| U150 | workspace | template details editor layout and accessibility at 1440x850 | Assertions satisfied (4.66 s) | Pass | `frontend/tests/workspace.spec.ts:23` |
| U151 | workspace | template details editor layout and accessibility at 320x850 | Assertions satisfied (3.41 s) | Pass | `frontend/tests/workspace.spec.ts:23` |
| U152 | workspace | template details editor layout and accessibility at 320x320 | Assertions satisfied (2.65 s) | Pass | `frontend/tests/workspace.spec.ts:23` |
| U153 | workspace | criteria templates preserve capture retries, preview confirmation and application identity | Assertions satisfied (1.43 s) | Pass | `frontend/tests/workspace.spec.ts:77` |
| U154 | workspace | template application dialog layout and focus at 1440x850 | Assertions satisfied (1.91 s) | Pass | `frontend/tests/workspace.spec.ts:90` |
| U155 | workspace | template application dialog layout and focus at 320x850 | Assertions satisfied (8.81 s) | Pass | `frontend/tests/workspace.spec.ts:90` |
| U156 | workspace | template application dialog layout and focus at 320x320 | Assertions satisfied (11.30 s) | Pass | `frontend/tests/workspace.spec.ts:90` |
| U157 | workspace | template configuration scrolling in list and preview at 1440px | Assertions satisfied (5.48 s) | Pass | `frontend/tests/workspace.spec.ts:135` |
| U158 | workspace | template configuration scrolling in list and preview at 320px | Assertions satisfied (7.06 s) | Pass | `frontend/tests/workspace.spec.ts:135` |
| U159 | workspace | reusable template form layout and keyboard order at 1440px | Assertions satisfied (1.58 s) | Pass | `frontend/tests/workspace.spec.ts:178` |
| U160 | workspace | reusable template form layout and keyboard order at 320px | Assertions satisfied (1.48 s) | Pass | `frontend/tests/workspace.spec.ts:178` |
| U161 | workspace | criteria overview preserves details and navigation at 1440px | Assertions satisfied (2.15 s) | Pass | `frontend/tests/workspace.spec.ts:201` |
| U162 | workspace | criteria overview preserves details and navigation at 1024px | Assertions satisfied (2.17 s) | Pass | `frontend/tests/workspace.spec.ts:201` |
| U163 | workspace | criteria overview preserves details and navigation at 320px | Assertions satisfied (2.06 s) | Pass | `frontend/tests/workspace.spec.ts:201` |
| U164 | workspace | Approver can read all workspace pages without preparation controls at phone width | Assertions satisfied (1.49 s) | Pass | `frontend/tests/workspace.spec.ts:246` |
| U165 | workspace | workspace load failure shows retry without invented records | Assertions satisfied (0.99 s) | Pass | `frontend/tests/workspace.spec.ts:253` |
| U166 | workspace | evaluations table and filters remain usable at 1440px | Assertions satisfied (1.95 s) | Pass | `frontend/tests/workspace.spec.ts:255` |
| U167 | workspace | evaluations table and filters remain usable at 768px | Assertions satisfied (2.70 s) | Pass | `frontend/tests/workspace.spec.ts:255` |
| U168 | workspace | evaluations table and filters remain usable at 320px | Assertions satisfied (1.86 s) | Pass | `frontend/tests/workspace.spec.ts:255` |
| U169 | workspace | reports table and filters remain usable at 1440px | Assertions satisfied (2.38 s) | Pass | `frontend/tests/workspace.spec.ts:312` |
| U170 | workspace | reports table and filters remain usable at 320px | Assertions satisfied (2.70 s) | Pass | `frontend/tests/workspace.spec.ts:312` |
| U171 | workspace | global suppliers table, disclosure and filters at 1440px | Assertions satisfied (2.70 s) | Pass | `frontend/tests/workspace.spec.ts:379` |
| U172 | workspace | global suppliers table, disclosure and filters at 1024px | Assertions satisfied (2.60 s) | Pass | `frontend/tests/workspace.spec.ts:379` |
| U173 | workspace | global suppliers table, disclosure and filters at 320px | Assertions satisfied (2.25 s) | Pass | `frontend/tests/workspace.spec.ts:379` |
| U174 | workspace | global add supplier dialog remains accessible at 1440x850 | Assertions satisfied (1.76 s) | Pass | `frontend/tests/workspace.spec.ts:434` |
| U175 | workspace | global add supplier dialog remains accessible at 320x850 | Assertions satisfied (2.11 s) | Pass | `frontend/tests/workspace.spec.ts:434` |
| U176 | workspace | global add supplier dialog remains accessible at 320x320 | Assertions satisfied (1.71 s) | Pass | `frontend/tests/workspace.spec.ts:434` |
| U177 | workspace | copy supplier dialog remains accessible at 1440x850 | Assertions satisfied (1.74 s) | Pass | `frontend/tests/workspace.spec.ts:483` |
| U178 | workspace | copy supplier dialog remains accessible at 320x320 | Assertions satisfied (2.01 s) | Pass | `frontend/tests/workspace.spec.ts:483` |
