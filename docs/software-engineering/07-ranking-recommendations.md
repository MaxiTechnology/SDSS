# Ranking recommendation reliability

## How the decision is protected

From a current saved TOPSIS ranking, an authorized user can request an advisory explanation. Explicit consent, plan and workspace checks, and existing usage limits apply. The model selects evidence. SSDSS determines the leader, score and comparison from the saved evaluation. The authorized user makes the final decision.

The backend compares the leader with the next eligible supplier. A criterion qualifies only if it has positive approved weight and a strictly better value in its cost or benefit direction. The provider receives anonymous criterion references with their weights and anonymized sensitivity context. Keep project names, supplier identities, score tables, evidence documents and feedback out of the request. Anonymized facts can still convey business information.

## Provider contract

The existing Cloudflare Workers AI client uses non-streaming JSON mode with `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, temperature 0 and a maximum of 500 output tokens. The request uses the [documented array-of-strings shape](https://developers.cloudflare.com/workers-ai/features/json-mode/).

```json
{
  "type": "json_schema",
  "json_schema": {
    "type": "object",
    "properties": {
      "reason_criteria": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["reason_criteria"]
  }
}
```

A valid example for one eligible advantage is `{"reason_criteria":["C1"]}`. Provider formatting alone is insufficient. The local validator enforces the following rules.

- Accept one to three distinct references from the verified set when a unique leader exists. Reject a unique leader without a verified advantage. A tie requires an empty selection and produces no single winner.
- Reject extra fields, duplicate keys, unsupported references, conflicting evidence and invalid JSON. A single supported Markdown fence is permitted. Legacy candidate objects require exactly a reference and an unsigned plain decimal weight string matching the approved value. The backend never updates weights from model output.
- Limit the selection to 4,096 UTF-8 bytes and the transport envelope to 1 MiB. Build the explanation locally with a highest-weighted advantage and applicable tradeoffs.
- Check the current ranking and evaluation context again when the provider returns. Changes invalidate the pending answer. Never automatically retry or fall back to another inference.

## Failure handling

| Event | Application behavior |
|---|---|
| Concurrent request for the same actor, workspace, project and evaluation | PostgreSQL transaction lock rejects the duplicate with HTTP 409 and `X-SSDSS-Error-Code: recommendation_busy`. The current ranking remains usable. Wait before retrying manually. |
| Stale ranking or unmarked ranking conflict | Clear the cached answer and recalculate before requesting a new explanation. |
| Provider rejection, access denial, timeout, throttling or invalid evidence | HTTP 503 with a safe message. The saved ranking remains unchanged. Follow the displayed guidance. |
| Hosted usage limit | HTTP 429 retains the retry interval. |

For a failed recommendation, correlate `X-SSDSS-Request-ID` with the server warning. The warning uses a generated identifier, a fixed category, available HTTP status, allowlisted numeric provider code and fixed diagnostic hint. Both transports inspect at most 8 KiB of error data plus one byte for overflow detection. A hint identifies a possible cause. Avoid recording prompts, bodies, credentials or sensitive business fields. See [Workers AI errors](https://developers.cloudflare.com/workers-ai/platform/errors/).

## Offline verification

Run the following from the repository root with the documented development dependencies. The concurrency test requires the opt-in disposable PostgreSQL fixture described in the [README](../README.md). Never target a hosted database.

```bash
python -m pytest -q backend/test_recommendation.py backend/test_recommendation_reliability.py backend/test_ai_transport_compatibility.py backend/test_cloudflare_ai.py backend/test_ai_concurrency.py
cd frontend
npm run check
npm run build
npx --no-install playwright test tests/rankings.spec.ts
```

The regression suites use synthetic fixtures. A separate controlled live verification on 31 December 2026 returned HTTP 200 for a two-criterion synthetic case with a single eligible price advantage. The validated result was replayed in the local production build without another inference. The test verifies this case only. The original rejected payload and the exact cause of the earlier HTTP 400 remain unknown.

The change requires no new database migration, deployment setting, model or dependency. Both this revision and its predecessor use migration 019.
