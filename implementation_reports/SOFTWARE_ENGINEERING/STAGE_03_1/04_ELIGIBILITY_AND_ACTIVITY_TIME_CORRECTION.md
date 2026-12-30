# 04 · Q3-02 and Q3-03 · Chronology

## Eligibility and optimistic edits

In a repeated local hour, two aware Python datetimes sharing a timezone object can compare equal by wall time across different folds. The previous comparison could preserve an outdated supplier review or accept a stale edit. In `backend/workflow.py`, `same_instant` requires two aware values and compares their UTC instants. `backend/app.py` uses this approach for supplier and project modification checks, eligibility and matching review and evidence paths. No freshness window or rounding is allowed. Old attribution remains available.

[API reproduction after correction](logs/revisions.txt) advanced the supplier timestamp exactly one elapsed hour to the repeated clock reading in America/New_York and Europe/Berlin. The old review remained stored but became pending for workflow purposes. Ranking returned 422 and submitting a stale review returned 409. [Spring transition](logs/oldreader.txt) retained two current reviews across four sessions. The time tests also cover equal instants and microsecond differences.

## Dashboard and project lists

Comparing ISO strings could put a later instant first or last depending on its printed offset. A local clock rollback could hide the newest activity. The shared workflow projection selects by UTC instant while retaining the original displayed timestamp. `workflow.activity_key` orders by instant then project ID, both descending. `backend/workspace.py` uses the same ordering for lists. Equal instants therefore have deterministic placement.

[Time tests](logs/timeunit.txt) and the project, workflow, matrix, decision and eligibility selections passed in [Berlin](logs/regional-Berlin.txt), [New York](logs/regional-New_York.txt) and [Yekaterinburg](logs/regional-Yekaterinburg.txt), 22 per regional run. UTC is covered by the [full suite](logs/suite.txt). These repeat some of the same assertions, so their counts are kept separate. Both defects are closed. No ordering column, persisted timestamp or review history was changed.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
