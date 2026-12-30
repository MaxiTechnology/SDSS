# Operating the corrected workflow

## Time and project identity

PostgreSQL timestamps carry an instant. Readers can format this instant with a local offset. SSDSS preserves offset-aware presentation and normalizes to UTC for comparisons and new evaluation identities. The project list and evaluations use the same ordering by latest instant and then project ID, both descending.

The [workflow code](../../backend/workflow.py) reconstructs the complete ordered supplier input from current records. UTC serialization preserves microseconds and the old UTC encoding. If an existing matrix has another digest, SSDSS renders every supplier instant in a single supported historical writer zone and checks the complete digest, including all original revision, currency and price-unit rules. Supported regional encodings are Europe/Berlin, America/New_York and Asia/Yekaterinburg. The actual historical zone cannot be inferred from the digest. Equivalent encodings are safe if the complete recomputation matches.

Keep the operating system's IANA zone data available. If no representation matches, keep the record for review. Avoid changing the database timezone to force a match. Verify eligibility and compare the old report before recovering entries and intentionally saving a fresh calculation. Exact retries keep the old revision. A real matrix edit saves a new revision and canonical identity. Decisions and historical snapshots are never rewritten by reads. Migration 019 remains the latest schema.

## Concurrency and recovery

For AI weighting, duplicate in-flight work returns 409. Wait for the first request to finish and reload. An unchanged request UUID may replay the current matching result for its original caller. Deliberate regeneration uses a new UUID and the current revision. Old requests without caller metadata require reload instead of replay. A transient failure permits an explicit retry. The system never auto-approves or automatically retries inference.

A PostgreSQL transaction advisory lock coordinates API processes sharing the same database. Allow one extra database connection for each active inference and keep transaction timeouts compatible with the configured provider call. No project row is locked during network inference. Separate workspaces and callers never share an inference response via the reservation. A process crash or broken database connection can release the reservation before external work finishes. This mechanism cannot promise exactly-once billing by a remote service. See the [concurrency evidence](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_03_1/07_AI_CONCURRENCY_AND_RESILIENCE.md).

## Keyboard and matrix use

Focus the matrix scrolling region and use arrow keys to advance between whole columns. Tab through values beside the pinned supplier and inspect the full text for long entries. In Feedback Management use Enter on a submission, Tab or Shift+Tab between its controls, and Escape or Close to return. A status change that removes the row returns focus to search.
