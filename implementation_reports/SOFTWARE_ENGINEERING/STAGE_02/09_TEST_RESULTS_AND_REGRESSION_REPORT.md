# 09 · Test results and regression report

31 December 2026 · Ubuntu WSL, Python 3.14.4, PostgreSQL 18.7, Node 24.24.0, Vite 8.3.8, Chrome 159 and Playwright 1.65.1. Test storage was a new cluster on loopback with a non-superuser role and synthetic schemas. [Reproduction steps](../../../docs/software-engineering/04-testing.md) include isolation, required variables and ports.

## Final results

| Scope | Observed result | Evidence |
|---|---|---|
| TypeScript and production assets | npm run check and npm run build both exited 0. Final JS 441.33 kB and CSS 90.06 kB before compression. | [Check](logs/check.txt) · [Build](logs/build.txt) |
| Full Python regression and deployment configuration | 167 passed, zero skipped, one existing Starlette TestClient deprecation warning in 99.64 s. UTC test sessions. | [Pytest](logs/backend.txt) |
| Named backend subset | 52 passed on a separate rerun, including 19 feedback-module file cases, authentication, billing and 18 deployment configuration cases. Included in the 167. | [Named cases](logs/permissions.txt) |
| Full frontend regression | 186 passed, zero skipped in 3.9 min, two workers. Mocked API responses. The seven support cases are included. | [Playwright](logs/frontend.txt) · [Focused rerun](logs/support-final.txt) |
| PostgreSQL migration | Fresh schema, exact ledger, forced policies, real 018 upgrade and repeat pass. Compared 4 users, 4 workspaces, 3 projects, 3 rankings, 3 subscriptions, 3 payment rows and 0 Enterprise requests with their original values. | [Database comparison](logs/upgrade2.txt) |
| Feedback integration | Fresh Free signup, sign-out/in, real submission and reference, hidden admin navigation, direct UI and API denial, database read after shutdown, admin search and review, reload and second SQL check. Exactly one row changed from New to Resolved. | [Runner output](logs/feedback.txt) · [Screenshots](04_FEEDBACK_MODULE_IMPLEMENTATION.md) |
| Existing purchasing journeys | All five passed in 36 s. Projects, suppliers, criteria, evidence, eligibility, manual weights, matrix, rankings, saved sensitivity, decisions, AHP, synthetic AI, accounts, shared workspace workflows and downloaded PDF content checked. | [Real API and browser](logs/decisions.txt) |
| Subscriptions and teams | Billing simulation and restart passed, including delegation, seat cap and removal. Backend coverage includes invoices, metrics, Enterprise submission, resource limits and isolation. | [Billing](logs/billing.txt) · [Named cases](logs/permissions.txt) |
| Academic deployment rehearsal | Local production entry point passed using a separate TLS database and temporary certificate. Includes startup, denied signup, forced password rotation, security checks, customer isolation, feedback status Closed across restart and AI quota rejection. | [Local HTTPS](logs/hosted.txt) |
| Genuine Cloudflare, latest timed check | **PARTIAL**. Two validated responses. A timeout on request three stopped the run. No fourth request or retry. | [Timed results and original responses](logs/cloudflare-live.json) |
| Genuine Cloudflare, earlier untimed check | Three weighting scenarios and one explanation returned 200. Approval, restart, TOPSIS and unchanged approved ranking after editing a draft were verified in that run. | [Earlier output](logs/ai.txt) · [Assertions](../../../frontend/ai-journey.mjs) |

The browser journey and HTTPS runner use actual API handlers and PostgreSQL. Their results are separate from the intercepted frontend suite. The existing decision runner labels its fixture “isolated cloud storage” in its console text. This run used the local cluster. Log files are text extracts with private paths, test secrets, parameter values and process noise excluded.

## Opt-in Cloudflare live check · 31 December 2026

**Latest result: partial, stopped on the first error.** Three real HTTPS calls were attempted. Two returned valid model output. The third exceeded the transport timeout. The fourth call was withheld and no request was retried. There was no observed HTTP 429 or explicit quota rejection. The timeout does not establish whether Cloudflare processed or counted the third request.

The existing model was `@cf/meta/llama-3.3-70b-instruct-fp8-fast`. The timing run used a separate WSL copy of the existing [live journey](../../../frontend/ai-journey.mjs), a fresh guarded synthetic PostgreSQL schema, the built application and the existing [Windows HTTPS transport](../../../backend/windows_ai_transport.py). The temporary measurement wrapper checked the existing scenario order, expected model and synthetic laptop criteria. No feedback, supplier records, documents or personal information were included. The test stopped the private database after use. There were no Render or Neon changes.

The durations below measure elapsed time from entering the real backend transport to its return or exception with a monotonic clock. They include process startup, networking and the provider response. They are not server-only inference times. Test timestamps in the [machine-readable record](logs/cloudflare-live.json) use UTC. Local time was UTC+5.

| Existing example | Local start | Transport elapsed | Upstream / SSDSS | Outcome |
|---|---|---:|---|---|
| 1 · Price first | 01:24:38.843 | 6,007.91 ms | 200 / 200 | Valid draft. Price led, quality and reliability tied for second. |
| 2 · Quality and reliability first | 01:24:45.475 | 5,172.87 ms | 200 / 200 | Valid draft. Both priorities outranked price, delivery and warranty. |
| 3 · Urgent delivery | 01:24:51.301 | 30,607.75 ms | No HTTP response / 503 | Transport TimeoutError. No new suggestion persisted. |
| 4 · Ranking explanation | — | — | Not sent | Stopped on the third call. No result or latency for this run. |

The application reported “Cloudflare timed out. Your saved work was kept. Please retry.” The operator's stop condition took precedence over retrying.

### Actual weighting results

The provider returns importance points and explanations. [SSDSS normalization](../../../backend/ai_weighting.py) distributes exactly 10,000 basis points by largest remainder. Each cell below shows **provider points → SSDSS percent**. The first two numeric distributions happened to match the previous run. The third row is historical evidence only.

| Scenario | Price | Quality | Reliability | Delivery | Warranty | Total |
|---|---:|---:|---:|---:|---:|---:|
| Timed 1 | 100 → 38.46% | 60 → 23.08% | 60 → 23.08% | 20 → 7.69% | 20 → 7.69% | 100.00% |
| Timed 2 | 60 → 20.00% | 100 → 33.33% | 100 → 33.33% | 20 → 6.67% | 20 → 6.67% | 100.00% |
| Earlier untimed 3 only | 20 → 8.70% | 10 → 4.35% | 80 → 34.78% | 100 → 43.48% | 20 → 8.69% | 100.00% |

The JSON attachment contains the synthetic priority texts, generated summaries, all criterion rationales, points, percentages and timestamps for both successful timed responses and the earlier three untimed suggestions. It omits credentials, request headers and private IDs. The [earlier run](logs/ai.txt) did not measure per-request latency, so no time estimates are supplied for it.

### Validation and authority

1. **Real provider and payload.** The current browser run checked simulation=false, provider, model, input text, the five criterion IDs, two-decimal formatting, individual explanations and a 10,000 basis-point sum. Reloading preserved each successful draft. Both remained unapproved.
2. **Approval.** An offline replay of all five stored response sets recalculated percentages from the points and matched the persisted weights. The [AIWeightsSave and ManualWeightsSave validators](../../../backend/app.py) defaulted to unapproved, accepted exactly 100.00% for approval and rejected 99.99% and 100.01% for each set. Read-only SQL showed two suggestion events, no approval, no ranking and the five existing manual weights still active at 20.00% each after the timeout. The [review screen](../../../frontend/src/ai.tsx) requires a review checkbox and explicit approval action. The [mocked UI test](../../../frontend/tests/ai.spec.ts) verifies the disabled button and invalid total. The backend requires an explicit approval flag, current revisions and valid weights. It cannot certify that a human actually read the text. The earlier real browser journey automated the review and approval actions.
3. **Earlier ranking evidence.** The earlier successful live run moved one percentage point from delivery to warranty before explicit approval. The approved weights were 8.70% price, 4.35% quality, 34.78% reliability, 42.48% delivery and 9.69% warranty. Its database event sequence was three suggestions, draft, approval, then another draft. The last draft did not replace the approved ranking.
4. **Mathematical authority.** A read-only check replayed [TOPSIS](../../../backend/topsis.py) using that earlier ranking's saved entries, suppliers, criteria and approved weights. Its full result matched the stored snapshot exactly. North Sample ranked first (0.978692), East Sample second (0.685362), and West Sample third (0.102454), rounded here to six decimals. The earlier browser journey verified the ranking was unchanged after the explanation. [The explanation service](../../../backend/recommendation.py) supplies anonymized, precomputed advantages for the model to select. SSDSS verifies the references and writes the display text locally. The returned explanation identified North Sample's shorter delivery time, higher reliability and longer warranty compared with East Sample. Cloudflare did not calculate the scores or select the winning supplier.

**Mocked tests remain separate.** The five existing decision journeys include a synthetic provider fixture for outage, recovery and approval. The seven support tests intercept application responses. Neither contributes to these provider counts or timings. The current live run did not reach approval or ranking. Stage 3 should retain this provider availability limitation.

## Failures investigated

1. The first backend run produced 146 passes and two failures before the new tests were added. The profile subprocess relied on its caller's directory. It now resolves backend explicitly. The workflow projection test compares UTC fixtures with database-returned timestamps. Its non-UTC discrepancy was reproduced on both [untouched ed927f0](logs/old-timezone.txt) and [the candidate](logs/src-timezone.txt) using PGTZ=Asia/Yekaterinburg. The complete run passed with PGTZ=UTC. The comparison and workflow fingerprint behavior warrant independent review if installations change session time zones. No production timezone or decision algorithm was changed.
2. The added management fixture initially depended on request ordering during development rerenders. It now holds the simulated outage until the alert appears. An intermediate full run passed 184 cases and timed out on a category locator. The test now selects the accessible combobox by role. Pagination coverage was added. The focused run and full rerun passed.
3. During the earlier implementation phase, shared test ports were briefly unavailable in TIME_WAIT. Billing and team checks passed after the connections cleared. The initial native HTTPS attempt returned HTTP 200 on scenario one and timed out on scenario two. The subsequent untimed Windows HTTPS journey succeeded. The later timed check documented above stopped on scenario three with no retry. Future provider availability and model output can vary.

## Evidence limits

No production login, hosted write, Neon migration, Render configuration change, Docker image publication, physical-device or screen-reader assessment occurred. The synthetic live AI runner sent only the existing fictional decision examples. A check of 205 backend, frontend and deployment test files found no differences between the candidate and the WSL implementation copy after line-ending normalization. Git diff whitespace checks passed. The private test cluster was stopped after testing.
