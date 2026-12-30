# 13 · Defect register and corrections

**Seven open defects. P0 0, P1 2, P2 4, P3 1.** P0 means critical compromise or loss. P1 means a release-blocking correctness or protection failure. P2 means significant but bounded impact with an alternative or recovery. P3 is low impact. No product files were changed. The two test harness adjustments are documented in [07](07_DATABASE_MIGRATION_VERIFICATION.md) and [11](11_ACCESSIBILITY_AND_RESPONSIVE_TESTING.md).

## Q3-01 · P1 · Equivalent timestamps invalidate work · BLOCKS

- **Reproduce** using the [four-zone comparison](04_TIMEZONE_REGRESSION_INVESTIGATION.md) and the [restored project](logs/dst.txt). Open a UTC-saved deferred decision from a session in Berlin, New York or Yekaterinburg.
- **Expected and actual.** An unchanged project should remain current. The matrix required review, ranking and decision became stale and a decision revision returned 409. This can prevent legitimate approvals or prompt unnecessary recalculation.
- **Cause and location.** `backend/app.py` supplier_json, matrix_context and decision_current, `backend/workflow.py` matrix_token/derive and `backend/project_read.py` matrix_context use a fingerprint containing offset-dependent ISO strings. `backend/test_workflow_read.py:60` also compares representation-sensitive activity text.
- **Correction and retest.** Owner approval required for [compatible UTC fingerprint proposal](04_TIMEZONE_REGRESSION_INVESTIGATION.md). Reopen both UTC and historical regional writer examples across all zones. Verify genuine changes still invalidate, historical PDFs remain readable and approval cannot bypass stale inputs.

## Q3-02 · P1 · Repeated-hour supplier edits can retain outdated eligibility · BLOCKS

- **Reproduce** with [dst.py](probes/dst.py.txt). Compare two PostgreSQL values at 01:30 in New York or 02:30 in Berlin, before and after the backward transition. Keep the review and evidence revisions unchanged.
- **Expected and actual.** A supplier edit one hour later must require fresh review. The directly typed price review stayed eligible while the JSON-based path correctly returned pending. This can affect mandatory screening. The exact repeated wall timestamp, including microseconds, is an uncommon precondition. No actual incorrect supplier selection was observed.
- **Cause and location.** `backend/app.py:449–465` uses datetime equality with a shared zone object. Python treats these folds as equal. `backend/workflow.py` reconstructs fixed offsets for nested JSON.
- **Correction and retest.** Compare aware instants in UTC at freshness boundaries. Include direct and projected reads, both transition directions, distinct folds, equal instants and changed evidence. Review timestamp concurrency tokens separately before changing any contract.

## Q3-03 · P3 · Recent activity misordered at clock rollback · Does not independently block

- **Reproduce** with [two synthetic rows](logs/dst.txt) spanning 01:59 EDT and the later 01:00 EST, or their Berlin equivalents. Expected the later event first. The list showed the earlier event first.
- **Cause and impact.** `backend/workflow.py` load_projects and `backend/workspace.py` sort ISO text. Wall time sorts before offset. Users can resume an older project in error.
- **Correction and retest.** Sort normalized instants with the existing ID tie-breaker. Check mixed offsets, equal timestamps and repeated hours in project lists and dashboards.

## Q3-04 · P2 · Matrix can hide leading price digits · Resolve before mobile sign-off

- **Reproduce** at 375 px with the matrix fixture, focus the scrolling region and press Right once. [Screenshot](screenshots/matrix-375.png). A visible numeric value should be unambiguous. The sticky column obscured leading characters of 100 and 110 and clipped the price header.
- **Cause and impact.** `frontend/src/matrix.tsx:22–23` and `frontend/src/style.css:796–811` allow partial offsets beneath the fixed column. Stored values remain accurate. Users may misread prices.
- **Correction and retest.** Align columns after scrolling or use a narrow-screen layout without overlap. Test keyboard, drag, focus and touch at 320–390 px, long headings, decimals and zoom. This does not independently block desktop qualification.

## Q3-05 · P2 · Text contrast below AA · Blocks an AA claim

- **Reproduce** on the three support views at any tested width. [Measurements](logs/ux2.txt) show roughly 4.40:1 for normal text where 4.5:1 is required.
- **Cause and impact.** `frontend/src/style.css:5–8` pairs muted #64748B with #F4F6F9 in subtitles and breadcrumbs. Users with low vision may struggle to read these elements.
- **Correction and retest.** Darken the muted foreground on the page surface and measure normal, active, focus and error variants across pages. Does not independently block publication under the assignment rubric.

## Q3-06 · P2 · Dialog dismissal loses keyboard position · Does not independently block

- **Reproduce** with [the focus probe](logs/focus.txt) at 320 or 1440 px. Activate a subject using Enter, then Escape or Close. Expected the subject button to regain focus. BODY remained active after 300 ms in all four cases.
- **Cause and impact.** `frontend/src/support.tsx` ReviewDialog prevents default cancellation and removes the dialog through parent state. Its effect cleanup closes after removal without explicitly restoring focus. Keyboard users must find the row again.
- **Correction and retest.** Track the invoking element and restore focus on dismissal, falling back to the queue heading if filtering removes the row. Assert focus after Escape, Close, successful update and error.

## Q3-07 · P2 · Concurrent identical AI requests duplicate provider work · Does not independently block

- **Reproduce** with the [barrier test](probes/test_extra.py.txt) using a provider fixture. Two requests with one UUID should consume one inference. Both returned 200 and invoked the fixture twice. A later replay made no call.
- **Cause and impact.** `backend/app.py:1225–1256` checks persistence on either side of generation without reserving the active key. Duplicate work may consume quota. Approved weights remained unchanged.
- **Correction and retest.** Design a bounded, shared in-flight reservation with request matching, cleanup and safe failure recovery. Seek approval for persistent coordination changes. Test parallel same and different requests, cancellation, provider failure and replay without live calls.

The previous real-provider timeout remains an availability risk. It was not independently reproduced as a current provider fault. Desktop engine absence and harness assumptions are test limitations, separate from product defects.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
