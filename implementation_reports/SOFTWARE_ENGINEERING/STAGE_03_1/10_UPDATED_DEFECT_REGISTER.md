# 10 · Updated defect register

The [Stage 3 findings](../STAGE_03/13_DEFECT_REGISTER_AND_CORRECTIONS.md) remain the original reproduction record. Severity is retained for traceability. **Two P1, four P2 and one P3 closed locally. No open P0 or P1 found in this scope.**

|ID|Original reproduction and impact|Correction and affected files|Release test and disposition|
|---|---|---|---|
|Q3-01 P1|Change PostgreSQL session zone after a deferred decision. Offset strings changed identity and could block revision.|UTC and bounded whole-input legacy comparisons in `backend/workflow.py`, `app.py` and `project_read.py`. Updated `test_workflow_read.py` and added `test_workflow_time.py`.|[Four-session controls](03_TIMEZONE_FINGERPRINT_CORRECTION.md) and [legacy comparisons](05_LEGACY_COMPATIBILITY_AND_DATA_INTEGRITY.md) keep valid work and reject stale edits. Closed. Unknown encodings require review.|
|Q3-02 P1|Edit a supplier in the second repeated hour at the same local time. Direct datetime equality kept a prior price review eligible.|UTC comparison in `backend/app.py` and `workflow.py`. Preserve reviewer metadata.|[Fold tests](04_ELIGIBILITY_AND_ACTIVITY_TIME_CORRECTION.md) require pending, ranking 422 and stale save 409. Closed.|
|Q3-03 P3|Roll back the local clock or compare mixed offsets. Wall time and strings could misorder the last activity.|Instant maximum and stable ID tie-break in `backend/workflow.py` and `workspace.py`.|[Time tests](04_ELIGIBILITY_AND_ACTIVITY_TIME_CORRECTION.md) preserve display and order equal or distinct instants. Closed.|
|Q3-04 P2|Scroll the narrow matrix. Partial sticky overlap concealed a price prefix and could affect decisions.|Whole-column alignment, focus visibility and long-amount text in `frontend/src/matrix.tsx` and `style.css`.|[Seven widths](06_RESPONSIVE_AND_ACCESSIBILITY_CORRECTIONS.md), keyboard, precision and boundary tests passed. Closed.|
|Q3-05 P2|Measure muted text on the page background and control edges. Low luminance difference reduced readability.|Darker text, borders and focus in `frontend/src/style.css` and `support.css`.|[Paired ratios](06_RESPONSIVE_AND_ACCESSIBILITY_CORRECTIONS.md) pass selected thresholds. Closed for measured states.|
|Q3-06 P2|Close a review with the keyboard. Losing the originating control interrupted keyboard work.|Explicit modal cycle, return and fallback in `frontend/src/support.tsx`.|[Escape, Close, failed update and removal](06_RESPONSIVE_AND_ACCESSIBILITY_CORRECTIONS.md) passed. Closed.|
|Q3-07 P2|Race identical requests before either result persists. Both could consume quota.|Database advisory reservation and scoped replay in `backend/app.py`. `test_ai_concurrency.py` and `test_recommendation.py` cover coordination and independent logic.|[Concurrent workers and failure recovery](07_AI_CONCURRENCY_AND_RESILIENCE.md) passed. Closed within shared database assumptions.|

The [exact change inventory](logs/identity.txt) includes `frontend/tests/requalification.spec.ts` and operating documentation. No schema change or snapshot rewrite. Keep the tests as release gates. [Execution exceptions](09_COMPLETE_REGRESSION_RESULTS.md) distinguish original failures, trial versions and the final candidate.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
