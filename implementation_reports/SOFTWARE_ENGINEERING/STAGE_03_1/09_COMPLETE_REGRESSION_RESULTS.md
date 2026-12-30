# 09 · Complete regression results

## Final runs

Ubuntu 26.04.1 LTS in WSL, Python 3.14.4, pytest 9.2.0, PostgreSQL 18.7, Node 24.24.0, Playwright 1.65.1 and Chromium. Existing dependencies were reused offline. [Run ledger](logs/runs.tsv) gives exact arguments, initial session timezone, exit and elapsed milliseconds. `$T` denotes `~/ssdss-q31-1231` and `$W` the workspace. `base` refers to original code, `src` to the remediation test copy and `release` to the final checkout. The backend suite ran on corrected backend sources. The final UI and journeys ran from the release copy. No full fresh dependency installation was attempted.

|Check|Stage 3 reference|Stage 3.1 observed|Exit and wall time|
|---|---|---|---|
|[Backend and deployment](logs/suite.txt)|167 passed UTC|177 passed, one deprecation warning|0 · 149.298 s|
|[Frontend standalone](logs/standalone.txt)|186 passed|194 passed, two workers|0 · 252.280 s|
|[TypeScript](logs/finalcheck.txt) and [production build](logs/finalbuild.txt)|Passed|Both passed|0 · 1.923 s and 0 · 3.103 s|
|[Production preview](logs/finalux.txt)|Open UI defects|25 passed, one worker|0 · 72.934 s|
|[Decision and account browser journeys](logs/finalbrowser.txt)|5 passed|5 passed including PDF content|0 · 131.625 s|
|[General feedback](logs/finalfeedback.txt)|Earlier pass|New then Resolved after independent storage checks|0 · 24.805 s|
|[Billing and Team](logs/finalbilling.txt)|Earlier pass|Passed including restart|0 · 24.441 s|
|[Local academic HTTPS](logs/finalhosted.txt)|Earlier pass|Passed including startup, isolation and restart|0 · 22.489 s|
|[Regional projections](03_TIMEZONE_FINGERPRINT_CORRECTION.md)|2 passed, 6 failed across both trees|Baseline 1 pass and 3 failures reproduced. Corrected 4 passes. Three additional selections each passed 22|Per-zone ledger|
|[AI and contention](07_AI_CONCURRENCY_AND_RESILIENCE.md)|18 failures handled, duplicate work|18 handled, single leader confirmed|0 for ai, extra and actors|
|[Backup, restore and 019](11_SECURITY_AND_RECOVERY_VERIFICATION.md)|Previous controls|Passed including transactional failure|0 · 0.358, 0.834 and 4.388 s|
|[Docker](08_DOCKER_BUILD_VERIFICATION.md)|Blocked|Built and exercised|0 · 24.218 s and 0 · 33.170 s|

No skips reported in the final 177, 194, 25 or five-test runs. Focused runs overlap and are not additive. The product suites contain 371 passing backend/deployment and frontend cases. The separate browser runs mix UI fixtures and database-backed journeys. AI calls use fixtures only.

## Failures and retries

1. Original non-UTC control failures are retained intentionally. [First trial frontend](logs/frontend.txt) had five failures including unpinned labels, two new geometry cases and an AHP interaction. After layout work the [next full run](logs/frontend2.txt) passed 194. The [trial contrast run](logs/ux31.txt) passed 15 and failed one before the final specificity correction. Development-server checks were supplementary.
2. On final files the [overlapping run](logs/finalfrontend.txt) passed 192 and hit two 30-second test timeouts in the 1440 px decision reload and supplier eligibility click. It overlapped independent browser work. Resource contention is plausible but unproven. The identical command, `npx --no-install playwright test --workers=2`, then passed all 194 alone. No timeout or assertion was relaxed. Keep browser jobs sequential on this host and investigate timing if failures recur.
3. Independent pytest probes outside the project root report marker warnings. The full suite reports a TestClient deprecation warning. Neither prevented execution. [Docker](08_DOCKER_BUILD_VERIFICATION.md) records the first failed context attempt and the actual final build.

## Independent calculation checks

[Reference implementation](probes/mathqa.py.txt) · [numeric output](calculations/math.txt). Normalized AHP row geometric means yielded 60%, 30%, 10% and consistency ratio 0 for comparisons 2, 6, 3. Contradictory 9, 1/9, 9 yielded approximately 6.13027 and failed consistency. For cost/benefit rows (110,95), (130,85), (105,80), equal-weight TOPSIS closeness was A 0.849587, B 0.190115, C 0.556299. At 95% cost C became first. Ties, unscored information, invalid inputs and stale revisions are covered across this calculation and backend suite. The authoritative ranking remains mathematical. AI drafts require approval.

Logs are sanitized extracts. Secret-like lines, identifiers and service chatter may be filtered, including a parametrized deployment case. Use the runner summary for totals. Probes carry a `.txt` suffix to avoid test discovery and assume the isolated harness. Do not point them at a shared database.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
