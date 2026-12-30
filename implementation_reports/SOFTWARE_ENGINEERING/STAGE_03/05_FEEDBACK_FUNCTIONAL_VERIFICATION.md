# 05 · Feedback and management

**Core workflow passed locally.** [Production bundle with local API and PostgreSQL](logs/feedback.txt) · [Independent test cases](probes/test_extra.py.txt) · [Observed responses](logs/extra.txt).

A new synthetic Free user registered, signed out and back in, submitted a question and received a [reference](screenshots/integration-receipt.png). Customer admin UI and API access were denied. The runner shut down the servers and checked one row in New state directly. After restart the administrator searched for it, reviewed the detail, saved Resolved and reloaded. A second post-shutdown read checked the exact subject, message, username, score and reviewer. [Administrator view](screenshots/integration-management.png). Local TLS tests also verified Closed after restart.

| Independent challenge | Observed |
|---|---|
| Five categories across each of Free, Professional and Business | All 15 returned 201 with persisted fields matching detail. Enterprise is inquiry-only. |
| Boundaries | Subjects of 3 and 120, messages of 10 and 4,000 passed. Blank, whitespace, short, oversized, unexpected field, invalid ratings and malformed JSON rejected with 422. |
| Optional rating | Initially null average. Five omitted and ten ratings 1–5 gave 15 total, 10 rated, mean 3.0. |
| Search and filters | Literal % and underscore returned three, uppercase username five, each category three. Reference plus category and status matched one after every transition. Two pages covered all IDs once. |
| Review races | Two simultaneous edits with the same timestamp returned 200 and 409. New → Under Review → Resolved → Closed → New verified. Target message unchanged. All 14 other details identical. Reopened item counts as both new and previously reviewed. |
| Retry and quota | Identical concurrent retries returned the same reference in [existing tests](../../../backend/test_feedback.py). A conflicting retry returned 409. A completed retry succeeded after reaching quota. Six distinct simultaneous submissions by a delegated officer gave five 201 and one 429. |
| Recoverability and UI | [Seven support tests](../../../frontend/tests/support.spec.ts) in the [full run](logs/frontend.txt) exercise blocked double-submit, retained draft, same UUID retry after 503, validation alerts, placeholders, admin failure, retry, empty state and page controls. These responses were intercepted. |

[Backend](../../../backend/feedback.py) serializes per sender and limits new submissions to five in ten minutes. The summary is global while filtering affects the list. [Browser state](../../../frontend/src/support.tsx) retains an unsent draft and request key in memory. A reload can lose this state. A brand new request ID after a lost response can create a second submission. Receipt lookup is restricted to administrators. The test did not simulate a full ten-minute wait. Focus and contrast defects are recorded in [UI review](11_ACCESSIBILITY_AND_RESPONSIVE_TESTING.md).

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
