# SUPPLIER-SMART DSS semester MVP audit

**10 December 2026 · Verified technical readiness 79/100 · Defence verdict: Requires significant corrections.**

**Follow-up at `016b73f`.** D01 (price-criterion units) and M01 (zero-weight TOPSIS) are fixed and verified. Both fixes landed in `23a2402`. The 79/100 score and defence verdict record the original audit at `e8b91d8`. The follow-up covered these two findings and did not rescore the MVP. [Verification results](MVP_TEST_RESULTS.md#follow-up-verification-at-016b73f)

The general-purpose supplier-selection MVP can take a real user from login through supplier and criterion entry, weight approval, TOPSIS ranking, sensitivity analysis, a human decision and a saved PDF. All five real-browser journeys passed together against disposable PostgreSQL after the audit harness was aligned with the current UI. The source application's own unchanged live suite failed before completing login. The offline unit tests alone would have given a misleading picture in both directions. [Test results](MVP_TEST_RESULTS.md)

The university passport's central applied decision-support objective is substantially achieved. Full academic acceptance remains open. The strongest product defects are a vulnerable PDF parser on the evidence-upload path and a mismatch between editable criterion semantics and monetary validation. The strongest documentary gaps are the two-student passport versus recorded individual work, trial feedback from target users, and a final release-linked evidence pack. No academic point rubric was identified. [Requirements traceability](MVP_REQUIREMENTS_MATRIX.md)

## 1. Scope and evidence

Audited the working tree at `e8b91d8` on `ssdss-corporate-ui`, including four pre-existing tracked modifications (Dockerfile, database.py, test_user_profile.py, deploy/README.md) and untracked migration 16. Inventory included 193 tracked files, the additional SQL migration, frontend sources and tests, backend and tests, local configuration presence, setup commands, deployment config, repository docs and surrounding SDSS academic documents. Generated distributions, dependency trees, fonts, SVGs, past test artifacts and caches were classified by purpose. Installed libraries were checked through lockfiles and version metadata.

The translated passport was found two folders above the checkout. The SDSS formalization, implementation backlog, design explanation, interim slides and SDSS iteration reports are supporting materials. Other semester-level iteration reports concern a citizen-complaint application. Earlier acceptance reports and the prior code review were treated as historical. The official passport describes AI in analysis, design, development, data processing, testing and documentation. It also requires a formal MCDM recommendation. It does not stipulate a particular model or a results-page AI panel. See passport §§19–29 and §§92–127 in the [matrix](MVP_REQUIREMENTS_MATRIX.md).

Backend, frontend, independent numerical, provider, public deployment and restore checks are recorded individually. Browser fixtures and real database journeys are distinguished. A complete census of every possible button state and input combination, physical device, production configuration and real stakeholder was not established. No production login, write, migration, attack simulation, installation, commit or push was performed. An initial backend run produced a transient JUnit file at the project root after a scratch-directory lookup failed. It was moved out. Existing application source and UI were unchanged.

## 2. Existing architecture

```mermaid
flowchart LR
    person["Individual or organization member"] --> ui["React and TypeScript browser UI"]
    ui -->|"Hash navigation and same-origin HTTP"| entry["Vite proxy locally or FastAPI static host on Render"]
    entry --> auth["FastAPI authentication, role, Origin and CSRF checks"]
    auth --> routes["Project, workspace, profile and search handlers"]
    routes --> algo["AHP and TOPSIS in Python Decimal"]
    routes --> ai["Validated prompts and response parsing"]
    ai -->|"HTTPS"| model["Cloudflare Workers AI"]
    routes --> pool["Psycopg connection pool and transactions"]
    pool --> db[("PostgreSQL inputs, files and versioned snapshots")]
    routes --> pdf["ReportLab web-report data and PDF rendering"]
    pdf --> ui
```

React/React DOM render the hash-routed SPA. TypeScript checks types, Vite builds and proxies the local API, Inter supplies typography, and Playwright runs browser tests. FastAPI/Pydantic handle requests and validation, Uvicorn serves ASGI, Psycopg and psycopg_pool manage PostgreSQL, Argon2 hashes passwords, Pillow validates/re-encodes photos, pypdf reads uploaded PDFs, and ReportLab generates reports using bundled fonts. Cloudflare transport uses Python's HTTP client. Runtime versions are locked for the Docker build. Some frontend manifest ranges use latest, so the committed lockfile matters. `frontend/package.json:6`, `frontend/vite.config.js:1`, `backend/requirements-lock.txt:1`, `backend/production.py:9`, `Dockerfile:1`.

`frontend/src/main.tsx:53` owns the shell, project views and routing. Separate TSX files implement dashboard, alternatives, criteria, weights, matrix, rankings, scenarios, decisions, reports, profile, accounts and directories. `frontend/src/api.ts:13` manages same-origin calls, timeouts and errors; `frontend/src/page-reads.tsx:21` caches reads. `backend/app.py:27` registers authentication, profiles, search and project handlers, with workspace routes added at line 1361. The backend owns authoritative calculation; the frontend computes form totals and formats scores. `backend/project_read.py:51` loads scoped snapshots. `backend/workflow.py:14` derives readiness. Setup scripts and deployment startup are separate. The structure suits a modest MVP. Large central files and repeated eligibility rules increase extension cost.

**Unused, duplicate and placeholder findings.** The tracked root file beginning “sisted supplier recommendations” contains diff-stat text with no established runtime purpose. SVG filenames are also constructed dynamically in `frontend/src/main.tsx:53`, so a text-match scan alone cannot establish dead assets. Both synthetic evidence sample filenames have runtime references. A static scan of undecorated top-level backend functions found no single-occurrence function name; this is not proof every function executes. The substantive duplication is eligibility and matrix-context construction across `backend/app.py:422,533` and `backend/project_read.py:31,47`. UI fixtures, historical example scores, and the runner's deterministic AI substitution are test data. Dashboard counts and saved rankings come from server data. `frontend/tests/fixtures.ts:2`, `backend/run_browser_journey.py:29`, `backend/workflow.py:59`.

## 3. Functional coverage and UI/UX

| Module | Verified behavior | Gaps and limits | Implementation evidence |
|---|---|---|---|
| A. Accounts and sessions | Admin bootstrap, managed accounts, login/logout, forced password change, admin reset, role restrictions, disabling/revocation, own profile and photo. Real account journeys and DB checks. | No public registration, email recovery or separate organization/project membership. One administrator can prepare and confirm a decision. | `backend/auth.py:98,118,195,245,273,310`; `backend/user_profile.py:44,100`; `docs/login-and-permissions.md:3` |
| B. Dashboard | Counts, recent projects, workflow states, filters, navigation, empty/retry states. One SQL projection supplies the project list. | Recent activity is a latest-project summary, not an event log. Counts refer to latest load. No independent live refresh guarantee. Timezone-sensitive freshness can affect status. | `frontend/src/dashboard.tsx:5,16`; `backend/workflow.py:14,59`; `backend/test_workflow_read.py:60` |
| C. Projects | Create, edit, save, reopen after reload, optimistic edit conflict, independently scoped suppliers and results. | No project archive/delete action. Detail serializer uses a fallback supplier count and stored Draft field; list projection supplies the derived workflow status. Consumers should use the documented projection for counts/status. | `backend/app.py:85,97,104,113,130`; `backend/workflow.py:101` |
| D. Suppliers/alternatives | Project-specific add/edit/remove and copying an existing workspace supplier. Rows are decision alternatives. Removing a supplier archives its evidence and invalidates affected current inputs. | No bulk supplier import or external discovery. Distinct UUIDs may display the same name. | `backend/app.py:183,192,210,229`; `frontend/src/suppliers.tsx:89`; `backend/workspace.py:36` |
| E. Criteria/eligibility | Custom criteria, units, bounds, benefit/cost, selection, custom removal, separate pass/fail checks, maximum price, pending/failed exclusion. | Five presets can be deselected; only custom criteria can be deleted in UI. Requires 2–20 selected/configured as applicable. Repurposing the price criterion can produce wrong-unit validation. | `frontend/src/criteria.tsx:25,26`; `backend/app.py:253,285,306,438` |
| F. Weighting | Manual, AHP and genuine AI assistance. Humans can review, adjust where applicable and approve. Unapproved/stale weights block evaluation. Method switch, equal distribution, draft and recovery paths tested. | Exact 100% approval required; arbitrary manual ratios are not automatically renormalized. AHP limited to 2–15. | `frontend/src/weighting.tsx:9,24,28`; `backend/app.py:355,422,501,1075,1229` |
| G. Matrix | Eligible suppliers by selected criteria, numeric input, saved incomplete drafts, range checks, recovery of compatible entries and current-revision gating. | Blank cells block ranking; approved weights of zero do not exempt a selected column from current completeness/norm checks. | `backend/app.py:533,548,568,610,642`; `frontend/src/matrix.tsx:27` |
| H. Results | Correct tested scores, rank order, ties and explicit recalculation. Snapshot stores raw values, normalized and weighted matrices, distances, ideals and scores. | Default details are raw JSON. Rounded display can hide small differences; sorting uses unrounded values. Optional AI commentary is limited to checked evidence. | `backend/topsis.py:12,23`; `backend/app.py:642,678`; `frontend/src/rankings.tsx:60,64` |
| I. Sensitivity | What-if weights and baseline comparison, changed or stable winner set, optional saved scenario tied to original ranking. Approval and baseline remain intact. | Manual exploration can identify influential criteria. No automated sensitivity thresholds, uncertainty intervals or isolated supplier-value edits. Up to 20 saved scenarios per baseline. | `backend/app.py:798,811,858`; `frontend/src/sensitivity.tsx:18,21` |
| J. Human decision/report | Approve unique leader, justify alternative/tie choice, defer, revise, record identity/history, reopen and download versioned PDF with original inputs, weights and scenarios. | Evidence metadata is historical; complete external chain of custody is unverified. PDF fonts have an explicit unsupported-glyph path. | `backend/app.py:876,935,964,985`; `backend/reports.py:29,70`; `backend/test_reports.py:59` |
| Workspace and account tools | Search, menus, role-aware navigation, supplier directory/copy, reusable draft templates, evaluations, report library, profile and account pages exercised. | These are shared views. A successful page mock alone does not establish access control. | `frontend/src/top-navigation.tsx:100`; `backend/global_search.py:20`; `backend/workspace.py:36,64,154`; `frontend/src/profile.tsx:17` |

The audit found working implementations for all ten core areas. Project archive, general extraction and tenant separation are missing rather than visual-only controls. No inert core approval or ranking button was confirmed. Controls disabled for authorization, missing inputs or stale data were observed as intentional. Native confirmations and draft recovery protect selected transitions. Browser refresh reopens saved state; unsaved edits can be lost when explicitly discarded. The scope of verified controls is the 178-case browser ledger plus the real journeys.

The desktop dashboard screenshot showed readable numerical cards, consistent navigation, status labels and visible continuation actions. The phone screenshot showed reflowed navigation and role-specific account actions. Wide tables require scrolling, and the mobile navigation occupies substantial vertical space. The result comparison remains difficult to interpret without domain knowledge. Tests exercised short/narrow screens including 320 px, tablet widths, desktop, focus, keyboard, dialogs, loading and error states. Historic records cover selected Edge, Narrator and 200% zoom checks. No independent first-time-user success rate, full WCAG assessment or physical-device result was obtained. `frontend/tests/responsive.spec.ts:3`, `frontend/tests/global-search.spec.ts:108`, `frontend/src/style.css:1`; SDSS Iteration 4 §31.

## 4. Mathematical results and AI

The independent mixed-cost/benefit calculation returned B **0.6585966102**, A **0.5346544859**, C **0.3414033898**. Independent normalized cells, weighted cells, ideal vectors, distances and scores agreed to within 2.78×10⁻¹⁶. A second trade-off case gave .75/.50/.25 and a tie case gave ranks 1/1/3. Identical alternatives fail clearly instead of yielding an arbitrary winner. The real workflow requires at least two eligible suppliers and two selected criteria. One criterion works in the engine, but is outside application policy. A selected zero-weight all-zero column unnecessarily stops an otherwise valid ranking. Full inputs, outputs and limits appear in M01–M15. `backend/topsis.py:5`, `backend/app.py:285,533,548,642`.

AHP builds the reciprocal pairwise matrix on Saaty's discrete 1–9 scale and reciprocals, uses power iteration for the principal eigenvector, derives λmax, CI and CR from its documented size-dependent RI table, and accepts unrounded CR ≤0.10. Two criteria have RI zero and CR zero by policy. Largest-remainder allocation gives percentages totaling exactly 100.00. A consistent 4:2:1 reference returned 57.14%, 28.57%, 14.29%, CR zero. A cyclic inconsistent example gave CR 6.13026820 and failed approval. Manual approvals reject negatives, excess decimal precision, missing criterion keys and non-100 totals; individual zeros are allowed. AHP/AI approved weights use the same stored ranking path as manual weights. `backend/ahp.py:4,17,39`, `backend/app.py:355,501,649,1075,1229`, `backend/test_ahp.py:23`.

**AI is genuine and advisory.** The server calls Cloudflare Workers AI using Meta Llama 3.3 70B Instruct FP8 Fast. The weighting prompt sends criterion IDs/names/units/directions, category and user-entered priorities with explicit consent. Two identical invented requests returned 33.33/66.67, two rationales and a summary in 2.22 and 2.27 seconds. This verifies live transport and usable outputs for that example. It does not measure expert agreement or predict service availability. Missing settings, rejected credentials, timeouts, rate limits, malformed responses, duplicate keys, wrong IDs, invalid numbers and totals have explicit handling. Users can use manual/AHP weighting during provider outages. Settings and API key stay server-side; user-entered priority notes go to the provider and can contain sensitive text. `backend/cloudflare_ai.py:10,27,45`, `backend/ai_weighting.py:22,30,48`, `backend/app.py:1120,1189,1229`, `frontend/src/ai.tsx:22`. [Cloudflare's model description](https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/)

The existing results-page model call selects up to three server-verified evidence candidates. It receives aliased reason references, weight percentages and summarized scenarios. Backend code determines the leader/tie, validates selected evidence and formats the comparison. That boundary was exercised with provider fixtures, not a third live request. Ranking commentary is optional and its client cache is not the authoritative decision history. TOPSIS and AHP are mathematical MCDM. Eligibility, stale checks and validation are deterministic rules. People choose criteria, approve weights and make the final selection. Runtime inference contributes genuine decision support; the passport separately asks for evidence of AI use throughout development. `backend/recommendation.py:51,75,105,159`, `backend/app.py:678,718,935`, `frontend/src/page-reads.tsx:37`.

## 5. Backend, database, security and performance

FastAPI exposed 62 operations over 44 paths. An endpoint-by-endpoint inventory follows the issue register. Typical outcomes include 201 for creation, 204 for removal, 401/403 for auth, 404 for absent resources, 409 for stale/conflicting requests, 422 for invalid inputs and 503 for storage/provider unavailability. Request IDs, expected revisions, row locks and transactional connections protect duplicate/concurrent saves. The code releases locks around provider requests and rechecks context afterward. SQL statements inspected bind user data; dynamic projection names are internal constants. Routes are mostly synchronous database-backed handlers. The auth and business suites differ in where they substitute identity. `backend/app.py:34,57,113,174,610,1189`, `backend/project_read.py:51`, `backend/conftest.py:6`.

PostgreSQL holds projects (UUID plus human-readable reference), suppliers (many per project), project criteria, current weights and matrix, per-supplier reviews and evidence, ranking runs, versioned decisions/reports, saved scenarios, AHP and AI drafts/history, users, hashed sessions, rate limits, criteria templates/applications and profile photos. Relational PK/FKs and unique constraints protect identity and versions. Structured JSONB holds flexible criteria, entries and snapshots. Supplier deletion archives evidence and deletes active reviews by FK rules; saved decision/ranking JSON retains the evaluated alternative. Decisions reference ranking runs; scenarios reference their baseline. Current edits invalidate or supersede dependent state. Local restore preserved all 16 migration records, decision IDs/version/JSON and the ranking snapshot. Production backup retention and recovery are unverified. `backend/database.py:77,103,143,169,183,222,245,262,279,305,324`, `backend/app.py:229,935`, `backend/migrations/016_profile_photos.sql:1`.

Security review followed OWASP access control, authentication, cryptographic practices, injection, configuration and supply-chain topics. Server-side Argon2 password hashing, session-token digests, HttpOnly/SameSite Strict cookies, HTTPS Secure cookies, expiration, login limits, exact-origin/CSRF checks, authenticated role checks and session revocation have code and test evidence. Frontend fetch uses same-origin credentials. React renders submitted labels as text in inspected paths. No confirmed SQL injection, XSS, public admin bypass or actual tracked credential was identified in the scoped review. Authentication secrets were not printed. Local JSON configs are ignored, not encrypted by application code. API responses use no-store; production headers include HSTS. A file-size cap does not cure parser vulnerabilities. Access scope is one trusted workspace. No exploit testing was performed. Logging/alerting, host proxy settings and unrestricted security assurance remain unverified. `backend/auth.py:48,63,82,93,108,118,195`, `backend/app.py:42`, `backend/evidence.py:25`, `backend/production.py:17`. [OWASP Top 10](https://top10.owasp.org/2025/) · [pypdf security advisory](https://github.com/advisories/GHSA-hqmh-ppp3-xvm7)

The local engine measured **2.24 ms** median at 10 suppliers × 5 criteria and **91.12 ms** at 100 × 20 over seven runs each. Memory grows with supplier–criterion cells; sorting adds supplier-ordering cost. Dashboard projections embed project inputs and derive status in memory. The pool bounds concurrent connections. Historical warm session latency (410 ms median in November) is specific to its recorded environment. Audit public HTTP samples are single observations. No p95 throughput, hosted cold-start distribution, mixed-concurrency capacity or React render profile was established. Error states and retries were exercised. An isolated malformed fixture produced a React decision-screen warning in an exploratory run; a matching real-API crash was not established. `backend/topsis.py:8`, `backend/database.py:45`, `backend/workflow.py:59`, `frontend/src/decision.tsx:12`, `docs/page-loading-performance.md:15`.

## 6. Deployment

The supplied Render site served the local build's JS and CSS byte for byte (SHA-256) and the entire local OpenAPI schema. HTTPS root, health and signed-out session returned 200; anonymous project access returned 401. The signed-out session endpoint also queries account existence, stronger evidence of basic DB reachability than the constant health endpoint. These observations establish public frontend and contract parity, not exact backend code identity or schema version. Local Vite proxies /api; production serves built static files and API from one origin. Hash URLs support browser refresh at the root. Browser reload was verified on the isolated application. Docker uses a Node build stage and non-root Python runtime, exact deploy dependencies, explicit startup origins and a separately applied migration process. No hosted account, operator release record or Docker CLI was available for authenticated hosted checks, image rebuild or production recovery. `frontend/vite.config.js:1`, `backend/production.py:9,17`, `backend/auth.py:187`, `Dockerfile:1,15`, `render.yaml:10`, `deploy/start.sh:7`. [Deployed MVP](https://ssdss-vras.onrender.com/)

## 7. Evidence-weighted technical score

This audit uses the owner's proposed category weights. Each category has four equally weighted gates. A demonstrated gate earns 1, an explicitly demonstrated part earns ½, and an unverified or failed gate earns 0. Points equal category weight × earned gates ÷ 4. These are engineering judgments with disclosed denominators. An academic panel may weigh the same gaps differently. Official acceptance is assessed clause by clause in the matrix.

| Category | Weight | Gates and credits | Earned / 4 | Weighted points |
|---|---:|---|---:|---:|
| Official MVP requirements | 20% | Applied evaluation/ranking 1; full recommendation cycle 1; parameter-change/recalculation 1; academic documentation, trial and final evidence ½ | 3.5 | 17.500 |
| Functional completeness | 15% | Project/supplier lifecycle ½ (archive absent); credentials/roles 1; criteria/weights/matrix/ranking 1; approval/history/reports 1 | 3.5 | 13.125 |
| Mathematical correctness | 15% | Mixed cost/benefit results 1; AHP/CR 1; manual weights/transfer 1; degeneracies/zero-weight dimensions ½ | 3.5 | 13.125 |
| Artificial intelligence | 10% | Live numerical suggestions 1; validation/error safeguards 1; review/approval/provenance 1; general usefulness/reliability evidence ½ | 3.5 | 8.750 |
| Architecture/code | 8% | Typed client build 1; server-owned calculation 1; maintainable separation ½; read/write semantic consistency ½ | 3 | 6.000 |
| UI/UX | 8% | Working navigation/forms 1; viewport/keyboard checks 1; result comprehension ½; observed first-time cross-industry trial 0 | 2.5 | 5.000 |
| Security/privacy | 8% | Session/role/CSRF checks 1; scoped secret handling/transport 1; operational and tenant boundary evidence ½; PDF dependency safety 0 | 2.5 | 5.000 |
| Database/data integrity | 5% | Schema/migrations 1; snapshots/retries 1; persistence/local restore 1; units/freshness integrity ½ | 3.5 | 4.375 |
| Testing/reliability | 5% | Backend integration 1; independent math tests 1; frontend regression evidence across modes ½; shipped live suite as delivered 0 | 2.5 | 3.125 |
| Deployment | 3% | Public availability/TLS headers 1; assets/OpenAPI parity 1; authenticated hosted workflow/recovery 0; exact release/migration attestation 0 | 2 | 1.500 |
| Documentation/defence | 3% | Method/architecture materials 1; reproducible data/test portfolio ½; contribution and staged AI evidence ½; final panel and target-user evidence 0 | 2 | 1.500 |
| **Total** | **100%** | | | **79.000 / 100** |

## 8. Prioritized issue register

No observed P0 is assigned. P1 items affect submission, core input integrity or safe use. Efforts are preliminary person-day estimates. Future items are separated in the [six-phase roadmap](MVP_IMPROVEMENT_ROADMAP.md).

### D01 · P1 High · Criteria, eligibility and currency

**Fixed and verified at `016b73f`.** Lead time in days saved independently of the monetary eligibility review. A change of project currency flagged the old monetary unit for review. The original finding follows. [M12 follow-up](MVP_TEST_RESULTS.md#follow-up-verification-at-016b73f)

The editable criterion with ID price remains tied to monetary eligibility regardless of its label/unit. M12 rejected five days against a price of 100. A project currency edit also leaves stored criterion units in place. `frontend/src/criteria.tsx:26`; `backend/app.py:141,306,548,563`

**Root cause and impact.** Validation binds to a hidden ID independently of visible semantics. Users can be pushed into entering the wrong quantity.

**Recommended solution and effort.** Make monetary linkage explicit, validate unit compatibility and require review after currency changes. Estimate 1–2 d.

**Acceptance and verification.** Nonmonetary values are never compared with currency. Repeat M12 and below/equal/above price-cap cases after a currency change.

### S01 · P1 High · Evidence upload and service availability

The runtime pins pypdf 6.7.5. Uploaded PDFs reach PdfReader and page traversal. Exact-version PyPI metadata flags known advisories, including CVE-2026-31826. `backend/requirements-lock.txt:28`; `backend/evidence.py:25`; `backend/app.py:1318`; `deploy/start.sh:7`

**Root cause and impact.** A vulnerable parser executes within the service. File-size/page limits alone cannot guarantee bounded parser resource use.

**Recommended solution and effort.** Select a supported version after advisory review. Bound parsing resources and retain input restrictions. Estimate 0.5–1.5 d.

**Acceptance and verification.** Applicable advisories resolved and ordinary valid/invalid uploads handled safely. Rerun dependency, evidence and PDF tests.

### Q01 · P1 High · Release acceptance suite

Unmodified five-journey suite times out at the old exact sign-in label; four serial tests never start. Sign-out navigation and actor attribution selectors have also drifted. Final audit harness passed all five. `frontend/tests-live/manual-journey.spec.ts:4,12,249,277`; `frontend/src/auth.tsx:50`; `frontend/src/profile.tsx:68`; `frontend/src/decision.tsx:25`

**Root cause and impact.** Locators follow older presentation. A single failure masks downstream release evidence.

**Recommended solution and effort.** Update locators to current accessible roles and preserve the separate real-DB runner. Estimate 0.5–1 d.

**Acceptance and verification.** All five shipped journeys pass on the submitted revision, including preserved prior reports and PDF contents.

### A01 · P1 High · Academic acceptance and trial

Passport specifies a two-student team. SDSS reports individual work. Consultant design review and author walkthroughs are documented; final target-user feedback and approval of the role arrangement were not established. Passport §§53–75,121–127; SDSS Iteration 1 §5; Iteration 2 §30; `docs/manual-workflow-verification.md:5`

**Root cause and impact.** The record does not resolve an administrative condition or demonstrate the final trial to the panel.

**Recommended solution and effort.** Obtain supervisor confirmation and collect feedback on the implemented release from appropriate target users. Estimate 1–3 d plus supervisor availability.

**Acceptance and verification.** A reviewer can trace role approval, participant role, tasks, outcomes, feedback and response to dated evidence.

### F01 · P1 High for the owner's scope · General-purpose positioning

The UI labels the workspace a procurement suite, requires one of five currencies and offers a closed category list with Other. AI weighting uses a synthetic purchasing prompt. `frontend/src/main.tsx:285,442,461`; `backend/app.py:63`; `backend/ai_weighting.py:48`

**Root cause and impact.** Earlier purchasing assumptions survived into visible vocabulary and model context. Some individuals and industries cannot describe their decision faithfully.

**Recommended solution and effort.** Agree neutral vocabulary, free category and conditional monetary fields, preserving existing records. Estimate 1–2 d.

**Acceptance and verification.** Two materially different sectors, including a non-price evaluation, can complete and explain a project in appropriate terms.

### S02 · P1 High for independent tenants · Project access scope

Signed-in users share project, supplier, ranking and evidence reads. Profile photos have separate owner access. This behavior matches the shared-workspace design. `backend/auth.py:118`; `backend/app.py:97,104`; `backend/workspace.py:36`; `backend/user_profile.py:114`; `docs/login-and-permissions.md:3`

**Root cause and impact.** Roles restrict actions without assigning project membership. Unrelated customers on one deployment could see one another's decisions.

**Recommended solution and effort.** Use one trusted workspace per instance for this MVP. Introduce tenant scoping if independent customers will share an instance. Estimate 0.5 d disclosure; 4–8 d for tenancy.

**Acceptance and verification.** For demonstration, document access boundaries. For multi-tenant use, verify membership across search, reads, writes, evidence and reports using two organizations.

### M01 · P2 Medium · TOPSIS zero-weight criteria

**Fixed and verified at `016b73f`.** A zero-weight, all-zero column gave the same scores, distances and ties as omitting the column. The original finding follows. [M06 follow-up](MVP_TEST_RESULTS.md#follow-up-verification-at-016b73f)

An all-zero column aborts calculation even when its weight is zero and another criterion distinguishes the suppliers. M06 expects B=1, A=0 on the active dimension. `backend/topsis.py:12`; `backend/app.py:355`; `backend/test_topsis.py:16`

**Root cause and impact.** Norm check precedes weighting. This causes a false rejection, not an observed wrong winner.

**Recommended solution and effort.** Exclude zero-weight dimensions explicitly from distances and define the positive-weight zero-column policy. Estimate 0.5 d.

**Acceptance and verification.** M06 returns the active-dimension result, with transparent treatment of the ignored column. Test all-zero and identical alternatives separately.

### D02 · P2 Medium · Snapshot freshness and dashboard

One supplier update instant expressed in UTC and +05:00 yields distinct fingerprints. Real workflow projection test failed on the local-time cluster and passed on UTC. `backend/app.py:169`; `backend/workflow.py:10`; `backend/test_workflow.py:9`; `backend/test_workflow_read.py:60`

**Root cause and impact.** Hash input includes the offset-specific timestamp string. A timezone/configuration change can needlessly invalidate unchanged inputs.

**Recommended solution and effort.** Canonicalize instants and address historical fingerprint compatibility. Estimate 1–2 d.

**Acceptance and verification.** Same instant produces the same context under both offsets; genuine input edits still invalidate the ranking.

### F02 · P2 Medium; core where formally retained · Earlier product specification

Project archive absent; five standard presets instead of ten. Mandatory checks are manual, document evidence has no structured extraction and isolated scenarios change weights only. `backend/app.py:97,130,274,306,811,1291`; Task 3 §§83–84,266–318; `../SDSS-implementation-backlog.md:150`

**Root cause and impact.** Task 3 and the later backlog describe different delivery scopes. Marketing every earlier feature as complete would mislead.

**Recommended solution and effort.** Confirm which FRs remain accepted. Prioritize archive/presets if retained; record explicit dispositions of staged items. Estimate 0.5 d reconciliation; 2–5 d archive/presets.

**Acceptance and verification.** Every FR has an agreed disposition. Verify retained archive/presets and stable historic reports.

### U01 · P2 Medium · Result explanation

Default calculation details show JSON. Optional AI compares selected evidence; confidence in entries and general per-supplier risk summaries are not modeled. `frontend/src/rankings.tsx:60,64,70`; `backend/recommendation.py:75`; `backend/app.py:527`

**Root cause and impact.** Saved inputs contain decision evidence, but a first-time user must interpret technical fields when AI is unavailable.

**Recommended solution and effort.** Use actual values, units, weights and trade-offs for a short deterministic explanation. Estimate 1 d.

**Acceptance and verification.** A user can explain a win and a tie with AI unavailable. Verify wording against the snapshot in a target-user walkthrough.

### O01 · P2 Medium · Deployment and recovery assurance

Health is constant. Public assets and contracts match; backend commit, hosted migration level and hosted recovery lack attestation. Migration 16 SQL was untracked in this checkout. `backend/app.py:52`; `backend/database.py:324`; `Dockerfile:17`; `render.yaml:10`; `deploy/README.md:44`

**Root cause and impact.** Public probes establish only part of release identity and health. Explicit migrations are separate from startup.

**Recommended solution and effort.** Include migration 16 in the intended release and capture image, schema, staged login and backup evidence. Estimate 1–2 d.

**Acceptance and verification.** Verify recorded release ID, migration 16 and functional profile. Rehearse restore and compare saved decisions.

### P01 · P2 Medium · Workspace scalability

The project-list query aggregates all project suppliers, reviews and matrix entries and derives status for every project. Frontend filters the loaded list. `backend/workflow.py:59,111`; `frontend/src/main.tsx:272`; `backend/database.py:45`

**Root cause and impact.** One SQL round trip still grows with the total number of inputs. Response cost under sustained concurrency is unknown.

**Recommended solution and effort.** Measure representative sizes, then paginate or reduce server projections if needed. Estimate 0.5–2 d.

**Acceptance and verification.** Publish cold/warm p50/p95 and failure rates under agreed demo/large workloads.

### Q02 · P2 Medium · Test reproducibility

Profile restart subprocess expects app on the import path. Root invocation failed there; documented backend cwd passed. No frontend lint script. Four production-bundle fixture checks depend on development behavior. `backend/test_user_profile.py:162,177`; `frontend/package.json:6`; `frontend/tests/page-reads.spec.ts:37`; `frontend/tests/weighting-stale-load.spec.ts:2,14`

**Root cause and impact.** Test harness assumes cwd/development module loading and multiple initial requests.

**Recommended solution and effort.** Make subprocess import path stable and separate dev-specific fixtures from production smoke tests. Estimate 0.5–1 d.

**Acceptance and verification.** Agreed release commands reproduce the results from a clean checkout. Each mode's expected tests are explicit.

### C01 · P2 Medium · Maintainability

app.py combines routing, validation and SQL in 1,361 lines. Read and write eligibility paths repeat rules. main.tsx has 693 lines and style.css 1,730. `backend/app.py:422,533`; `backend/project_read.py:31,47`; `frontend/src/main.tsx:53`; `frontend/src/style.css:1`

**Root cause and impact.** Optimized reads and locked writes were implemented separately. Domain rules can drift.

**Recommended solution and effort.** After core acceptance, consolidate pure rules behind parity tests while retaining read snapshots and write locking. Estimate 2–4 d.

**Acceptance and verification.** Read/write paths agree for each revision, role, currency and eligibility state.

### D03 · P2 Medium · Supplier identification

Distinct UUIDs may share a display name in the same project. Ranking table presents names without an identifying code or location. `backend/database.py:103`; `backend/app.py:192,210`; `frontend/src/rankings.tsx:63`

**Root cause and impact.** UUID-based retry protection does not prevent human ambiguity.

**Recommended solution and effort.** Warn on matching names; show an identifier or location for ambiguous rows. Estimate 0.5–1 d.

**Acceptance and verification.** Two legitimate same-name suppliers can be distinguished through ranking and approval.

### S03 · P2 Medium · Hosted browser protection and operations

HSTS, nosniff and Referrer-Policy present on the deployed root. No CSP or X-Frame-Options observed. Operator alerts and trusted proxy behavior unverified. `backend/production.py:17`; `deploy/start.sh:7`; `deploy/README.md:41`

**Root cause and impact.** Minimal browser security headers and untested operational controls leave framing protections and visibility incomplete.

**Recommended solution and effort.** Define a frame policy and verify approved proxy and alert configuration. Estimate 0.5–1 d.

**Acceptance and verification.** Expected anti-framing header is observable and an operator can detect a safe simulated service failure on staging.

### C02 · P3 Low · Terminology and repository housekeeping

SDSS, SSDSS and SUPPLIER-SMART DSS coexist. Tracked root file beginning 'sisted supplier recommendations' contains diff-stat text; earlier review predates the present tree. `README.md:1,148,171`; `frontend/src/auth.tsx:35`; stray root file line 1; `docs/SSDSS_COMPREHENSIVE_CODE_REVIEW.md:19`

**Root cause and impact.** Naming and housekeeping drift complicate defence evidence.

**Recommended solution and effort.** Curate the submission index, choose the public name and review the stray file with its owner. Estimate 0.25 d.

**Acceptance and verification.** One presentation name and clear dated status for historical evidence.

## 9. API inventory

Exact runtime documentation matched the hosted OpenAPI. Each entry below points to its handler in the audited tree. Read-only calls, locally tested mutations and public hosted probes are distinguished in the test register. Presence in this inventory alone does not establish hosted behavior.

| Method | Path | Handler and source |
|---|---|---|
| GET | `/api/health` | `health`, `backend/app.py:53` |
| GET | `/api/projects` | `projects`, `backend/app.py:98` |
| GET | `/api/projects/{project_id}` | `project`, `backend/app.py:105` |
| POST | `/api/projects` | `create_project`, `backend/app.py:114` |
| PUT | `/api/projects/{project_id}` | `update_project`, `backend/app.py:131` |
| GET | `/api/projects/{project_id}/suppliers` | `suppliers`, `backend/app.py:184` |
| POST | `/api/projects/{project_id}/suppliers` | `add_supplier`, `backend/app.py:192` |
| PUT | `/api/projects/{project_id}/suppliers/{supplier_id}` | `edit_supplier`, `backend/app.py:210` |
| DELETE | `/api/projects/{project_id}/suppliers/{supplier_id}` | `remove_supplier`, `backend/app.py:229` |
| GET | `/api/projects/{project_id}/supplier-readiness` | `supplier_readiness`, `backend/app.py:244` |
| GET | `/api/projects/{project_id}/criteria` | `get_criteria`, `backend/app.py:327` |
| PUT | `/api/projects/{project_id}/criteria` | `save_criteria`, `backend/app.py:336` |
| GET | `/api/projects/{project_id}/weights/manual` | `get_manual_weights`, `backend/app.py:394` |
| GET | `/api/projects/{project_id}/eligibility` | `get_eligibility`, `backend/app.py:458` |
| PUT | `/api/projects/{project_id}/eligibility/{supplier_id}` | `save_eligibility`, `backend/app.py:470` |
| PUT | `/api/projects/{project_id}/weights/manual` | `save_manual_weights`, `backend/app.py:502` |
| GET | `/api/projects/{project_id}/matrix` | `get_matrix`, `backend/app.py:599` |
| PUT | `/api/projects/{project_id}/matrix` | `save_matrix`, `backend/app.py:610` |
| POST | `/api/projects/{project_id}/rankings` | `create_ranking`, `backend/app.py:642` |
| GET | `/api/projects/{project_id}/rankings` | `get_ranking`, `backend/app.py:666` |
| POST | `/api/projects/{project_id}/rankings/recommendation` | `generate_ranking_recommendation`, `backend/app.py:679` |
| POST | `/api/projects/{project_id}/sensitivity` | `simulate_sensitivity`, `backend/app.py:828` |
| GET | `/api/projects/{project_id}/sensitivity/scenarios` | `get_scenarios`, `backend/app.py:850` |
| POST | `/api/projects/{project_id}/sensitivity/scenarios` | `save_scenario`, `backend/app.py:858` |
| GET | `/api/projects/{project_id}/decisions` | `get_decisions`, `backend/app.py:921` |
| POST | `/api/projects/{project_id}/decisions` | `confirm_decision`, `backend/app.py:935` |
| GET | `/api/projects/{project_id}/decisions/{decision_id}/report` | `get_decision_report`, `backend/app.py:995` |
| GET | `/api/projects/{project_id}/decisions/{decision_id}/report.pdf` | `download_decision_report`, `backend/app.py:1000` |
| GET | `/api/projects/{project_id}/weights/ahp` | `get_ahp`, `backend/app.py:1054` |
| POST | `/api/projects/{project_id}/weights/ahp/calculate` | `calculate_ahp`, `backend/app.py:1065` |
| PUT | `/api/projects/{project_id}/weights/ahp` | `save_ahp`, `backend/app.py:1075` |
| GET | `/api/projects/{project_id}/weights/ahp/history` | `ahp_history`, `backend/app.py:1113` |
| GET | `/api/projects/{project_id}/weights/ai` | `get_ai_weights`, `backend/app.py:1178` |
| POST | `/api/projects/{project_id}/weights/ai/suggest` | `suggest_ai_weights`, `backend/app.py:1189` |
| PUT | `/api/projects/{project_id}/weights/ai` | `save_ai_weights`, `backend/app.py:1229` |
| GET | `/api/projects/{project_id}/weights/ai/history` | `get_ai_history`, `backend/app.py:1260` |
| GET | `/api/projects/{project_id}/suppliers/{supplier_id}/evidence` | `list_evidence`, `backend/app.py:1283` |
| PUT | `/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}` | `upload_evidence`, `backend/app.py:1319` |
| DELETE | `/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}` | `archive_evidence`, `backend/app.py:1334` |
| GET | `/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}/content` | `download_evidence`, `backend/app.py:1348` |
| GET | `/api/auth/session` | `session`, `backend/auth.py:187` |
| POST | `/api/auth/login` | `login`, `backend/auth.py:221` |
| POST | `/api/auth/logout` | `logout`, `backend/auth.py:230` |
| GET | `/api/auth/users` | `users`, `backend/auth.py:240` |
| POST | `/api/auth/users` | `create_user`, `backend/auth.py:245` |
| PUT | `/api/auth/users/{user_id}` | `update_user`, `backend/auth.py:258` |
| POST | `/api/auth/users/{user_id}/reset-password` | `reset_password`, `backend/auth.py:273` |
| POST | `/api/auth/change-password` | `change_password`, `backend/auth.py:284` |
| GET | `/api/search` | `search`, `backend/global_search.py:20` |
| GET | `/api/profile` | `get_profile`, `backend/user_profile.py:45` |
| PUT | `/api/profile` | `update_profile`, `backend/user_profile.py:51` |
| PUT | `/api/profile/photo` | `upload_photo`, `backend/user_profile.py:101` |
| GET | `/api/profile/photo` | `get_photo`, `backend/user_profile.py:115` |
| DELETE | `/api/profile/photo` | `remove_photo`, `backend/user_profile.py:129` |
| GET | `/api/workspace/suppliers` | `supplier_directory`, `backend/workspace.py:37` |
| GET | `/api/workspace/evaluations` | `evaluations`, `backend/workspace.py:49` |
| GET | `/api/workspace/reports` | `report_directory`, `backend/workspace.py:58` |
| GET | `/api/workspace/templates` | `templates`, `backend/workspace.py:65` |
| POST | `/api/workspace/templates` | `create_template`, `backend/workspace.py:96` |
| PUT | `/api/workspace/templates/{template_id}` | `edit_template`, `backend/workspace.py:122` |
| GET | `/api/workspace/templates/{template_id}/preview` | `preview_template`, `backend/workspace.py:133` |
| POST | `/api/workspace/templates/{template_id}/apply` | `apply_template`, `backend/workspace.py:155` |

## 10. Academic panel questions

| Question | Evidence-based answer |
|---|---|
| What is the decision problem? | Select among eligible suppliers for a particular person's or organization's conditions. Suppliers are alternatives, criteria measure performance, and weights express preferences. The model accepts custom numeric criteria and explicit benefit/cost directions. |
| Where is AI involved? | The live model proposes weights and rationales for review. A separate optional call selects verified ranking evidence. Development documents also describe AI-assisted work. The ranking itself is deterministic TOPSIS. |
| How can the winner be challenged? | Examine inputs and ideal distances, change approved priorities or simulate scenario weights, then compare leaders. A tie requires an explained choice; humans may also defer. See M01–M05 and J01–03. |
| Can you reproduce the decision after a supplier changes? | A saved decision contains its historical ranking inputs, method, human reason, identity and scenario snapshot. Real journeys preserved previous reports across later approvals. A local restore independently retained stored JSON. |
| Does it work across industries? | Custom criteria and units support different sectors. Current language, mandatory currency and the editable price binding constrain the claim. Show a concrete non-price example and state the current shared-workspace model. |
| What did you test independently? | Numeric reference cases, a real provider, real database and browser workflows, a synthetic backup/restore, registry metadata and hosted public assets/API contracts. The original browser test drift and non-UTC failure are disclosed. |

Avoid claiming that AI autonomously selects suppliers, every AI suggestion is correct, the model was trained by this project, scoring predicts real supplier quality, every earlier FR is delivered, outsiders on one instance have tenant isolation, uploaded PDFs are risk-free, tests prove all-device accessibility or production capacity, or that supervisor approval and target-user validation have already been obtained.

## 11. Final verdict

1. **Official MVP requirements:** substantial functional compliance; full acceptance remains unverified for the documented academic and explanation gaps.
2. **Official objective:** the implemented system supports an applied supplier choice based on requirements, preferences and priorities. The central objective is achieved in the verified scenarios.
3. **Required results:** alternatives, evaluation, comparison, ranking, preferred options, recalculation and human justification are demonstrable. Final documentation, trial evidence and administrative acceptance remain incomplete.
4. **Genuine AI:** yes. Two live weighting calls produced validated numerical suggestions. Optional ranking commentary was tested at its provider boundary.
5. **Mathematical correctness:** verified for ordinary mixed-direction TOPSIS, AHP/CR and manual transfer; zero-weight zero columns, currency semantics and timezone-sensitive freshness require correction.
6. **Complete workflow:** yes, on the isolated application with real PostgreSQL and current UI. The original shipped browser test cannot certify it until its selectors are updated.
7. **Security and reliability:** suitable for a supervised single-workspace demonstration with trusted synthetic data and disclosed limits. Public operation for unrelated customers is not established; address the PDF dependency before accepting untrusted evidence.
8. **Missing, partial or incorrect:** see F02, D01–03, M01, U01 and the 18-row student specification. Important gaps include archive, full presets/extraction claims, default readable rationale, and independent-tenant scope if promised.
9. **Before final submission:** close input-unit and PDF risks, repair the release test, reconcile the academic arrangement and FR scope, record target-user feedback and bind the evidence to a reproducible release.
10. **Can wait:** broad tenant platform, external discovery, bulk extraction, automatic sensitivity sweeps, large refactors and additional AI panels unless expressly required by the approved scope.
11. **Defence classification:** **Requires significant corrections.** A supervised demonstration is feasible now. Formal sign-off needs the identified corrections and academic evidence.
12. **Verified technical readiness:** **79/100** under the disclosed framework. This is neither a university grade nor a security certification.
