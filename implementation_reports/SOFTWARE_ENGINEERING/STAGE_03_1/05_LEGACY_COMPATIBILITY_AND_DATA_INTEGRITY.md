# 05 · Historical compatibility and integrity

The [writer](probes/seed.py.txt) used the original baseline with synthetic purchasing data. The [comparison](probes/compare.py.txt) reads the upgraded copy in UTC, Asia/Yekaterinburg, Europe/Berlin and America/New_York. Checks span workflow projection, current matrix, approved weights, evaluation, scenarios, ranking and decision history. Compare table digests before and after the reads. The [run ledger](logs/runs.tsv) records writer settings separately from reader settings.

|Writer or source|Result across four reader sessions|
|---|---|
|[Restored prior synthetic control](logs/compare-legacy.txt), token prefix `cba1554dc24eb07`|4 Deferred, ready, current|
|[UTC](logs/compare-writer1.txt), [Yekaterinburg](logs/compare-writer2.txt), [Berlin](logs/compare-writer3.txt), [New York](logs/compare-writer4.txt) using old code|16 of 16 Deferred, matrix ready and current ranking and decision|
|[Kolkata negative control](logs/compare-writer5.txt)|4 of 4 Needs review, stale ranking and decision. Unsupported encoding was never promoted|
|[Corrected Berlin writer](logs/newreader.txt)|4 of 4 Deferred and current with canonical output|
|[Old Berlin writer with mandatory checks](logs/oldreader.txt)|2 price and certificate reviews retained, approval current in all four sessions|

All 29 measured prior table digests matched in the read comparisons. See [writer 1](integrity/writer1.json), [new writer](integrity/writer6.json) and [reviewed](integrity/reviewed.json) controls. The latter uses supplier instants on opposite sides of the spring transition. [Changed save in a disposable clone](logs/cloneedit.txt) produced canonical matrix revision 2 and invalidated the previous ranking and approval while keeping historical records intact. [Decision revision and PDF exercise](logs/revisions.txt) checked Approved after Deferred and reopening the older PDF in all four zones. The [browser journeys](logs/finalbrowser.txt) also exercised earlier reports after AHP and AI revisions.

These comparisons establish unchanged stored payloads and usable exports on representative synthetic records. They do not assert identical binary bytes for freshly rendered PDFs or cover every historical timezone. For a record requiring review, inspect the saved report, verify requirements and approved weights, then intentionally save and rerank before making a new decision. Never edit a stored digest to restore current status.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
