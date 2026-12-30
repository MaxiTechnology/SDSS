# 10 · Cloudflare resilience

**Zero live Stage 3 requests.** All current provider results came from local fixtures. There is no current latency or provider availability claim.

## Historical evidence reviewed

The [Stage 2 transport log](../STAGE_02/logs/cloudflare-live.json) records the configured `@cf/meta/llama-3.3-70b-instruct-fp8-fast` model. Price and quality/reliability calls returned HTTP 200 in 6,007.91 and 5,172.87 ms. The third transport timed out at 30,607.75 ms with no HTTP status. No fourth request followed. [Independent parsing](logs/integrity.txt) confirmed two stored totals of 100.00%. An [earlier untimed run](../STAGE_02/logs/ai.txt) records all three distributions and one successful explanation. Those observations cannot establish current uptime or explain the timeout.

## New failure injection

[Additional tests](probes/test_extra.py.txt) used authenticated API clients with the isolated database, synthetic settings and an intercepted transport. [Observed messages and call counts](logs/extra.txt).

| Injected condition | Response to SSDSS client |
|---|---|
| Timeout, connection unavailable | 503 with saved work / retry or connection guidance |
| 503 and 429 | 503 with retry later or allowance reset guidance |
| 401 and 403 | 503 identifying account and permission configuration |
| Malformed body | 503 unexpected response |
| Wrong criterion or 99% total | 503 invalid suggestion with retry or Manual Weighting guidance |

Each of nine cases ran once with approved manual weights and once with approved AHP weights. All 18 produced one fixture invocation per request, with no automatic retry and no change to the stored approval row. An AHP approval succeeded after the manual series failed. Consent, unavailable configuration, response schema and edited-draft behavior also have [regression coverage](logs/suite.txt). A credential error is written for an administrator and could better direct ordinary users to support.

**Concurrency finding.** A barrier synchronized two copies of one request UUID. Both returned 200. The fixture was called twice. A subsequent sequential replay made no additional call. [app.py](../../../backend/app.py) 1225–1256 checks before and after generation, leaving a gap while the first call is in flight. Data deduplication does not guarantee quota deduplication. Use an owner-reviewed in-flight reservation and test multiple server workers, failure cleanup and same-key conflicts. No actual provider quota was consumed by these simulations.

No change to the provider, transport or timeout is warranted from the available timings. Another live request is unnecessary for this diagnosis and would require separate authorization.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
