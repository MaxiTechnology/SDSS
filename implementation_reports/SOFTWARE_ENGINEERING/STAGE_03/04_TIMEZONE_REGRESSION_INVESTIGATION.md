# 04 · Timezone failure and decision required

**Confirmed publication blocker. No correction applied.** Changing the PostgreSQL session zone changes an input to a saved matrix fingerprint. The consequences extend beyond display formatting.

## Control experiment

Executed `python -m pytest -q --tb=short test_workflow_read.py` from each backend, setting only PGTZ for each experiment. [The test](../../../backend/test_workflow_read.py) creates ten workflow cases. At line 60 it compares the one-query projection to states constructed from UTC fixtures. The failure occurs after the one-query count assertion. Later full-set status and precision checks do not execute in failing runs.

| PGTZ | ed927f0 | Candidate |
|---|---|---|
| UTC | [Pass](logs/tz-base-UTC.txt) | [Pass](logs/tz-src-UTC.txt) |
| Europe/Berlin | [Fail](logs/tz-base-Berlin.txt) | [Fail](logs/tz-src-Berlin.txt) |
| Asia/Yekaterinburg | [Fail](logs/tz-base-Yekaterinburg.txt) | [Fail](logs/tz-src-Yekaterinburg.txt) |
| America/New_York | [Fail](logs/tz-base-New_York.txt) | [Fail](logs/tz-src-New_York.txt) |

## Independent storage experiment

Restored a populated 018 database with a deferred decision, upgraded it to 019 and reopened the same project in each session. [Full experiment](logs/rehearsal.txt) · [Decision and repeated-hour probes](logs/dst.txt).

| Session | Serialized supplier time on 30–31 December | Token prefix | Status | Matrix and ranking |
|---|---|---|---|---|
| UTC | 20:37:00.788439 +00 | cba1554dc24eb07 | Deferred | Current |
| Yekaterinburg | 01:37:00.788439 +05 | 606baa997031239 | Needs review | Stale |
| Berlin | 21:37:00.788439 +01 | ee600b9038f6c2c | Needs review | Stale |
| New York | 15:37:00.788439 −05 | 2e8aa034518931b | Needs review | Stale |
| UTC again | 20:37:00.788439 +00 | cba1554dc24eb07 | Deferred | Current |

The non-UTC decision history marked the latest record stale. Each attempted revision returned 409 and the decision count stayed one. Approved manual weights remained approved. The report and PDF were readable in UTC, New York and Yekaterinburg. Data digests stayed identical. A PDF signature/read check here is weaker than the separate real journey's downloaded content checks. Historical local-offset records could suffer the reverse effect on a move to UTC.

## Causal chain

1. [app.py](../../../backend/app.py) lines 176–179 and 449–465 convert a supplier timestamp to offset-bearing ISO text. [workflow.py](../../../backend/workflow.py) `matrix_token` serializes that text with supplier IDs, review revisions, currency and revisions. The same instant produces different bytes. Both the write path (app.py 544–555) and [project_read.py](../../../backend/project_read.py) 56 use the token.
2. `derive` compares it against matrix and ranking contexts. The API also checks matrix revision. app.py 934–974 propagates stale results to history and decision confirmation. A changed time representation alone defeats the comparison. The timestamp of last activity is also compared as a string by the test. Only normalizing the assertion would leave a functional defect.
3. [Probe source](probes/rehearsal.py.txt) checked both sides of the 2026 Berlin March 29 and October 25 and New York March 8 and November 1 transitions. All eight equivalent UTC/local pairs yielded different tokens. A seasonal change alone does not move a stored instant when rendered in the same fixed regional rules. The representation changes when session rules change.
4. [Repeated-hour probe](probes/dst.py.txt) retrieved two instants 3,600 seconds apart at identical local wall time. Python comparison with the same ZoneInfo object returned equal despite distinct folds. Direct `eligibility_supplier` accepted an obsolete price review while fixed-offset JSON reconstruction marked it pending. The probe composed an eligibility case from real typed timestamps. No incorrect award was made. Separately, `load_projects` sorted 01:59 EDT before the later 01:00 EST, with the analogous Berlin result.

## Owner approval requested before a compatibility change

**Proposed minimal design, pending approval.** At the matrix input boundary, derive a new token from aware supplier instants rendered consistently in UTC, retaining microseconds, existing serialization, input order and all non-time fields. Preserve the existing UTC encoding including +00:00. Do not change timestamps supplied to display fields. Keep the existing token builder as a legacy comparison path. On reads, require a full exact recomputation against unchanged current inputs in a documented original writer zone for existing records. Preserve the stored opaque token for existing matching matrix/ranking pairs until an ordinary authorized save. Apply the same resolver in list, matrix, ranking, sensitivity, decision and save checks. Unverifiable historical contexts must remain stale for explicit review. Do not guess unknown zones, drop revision checks, rewrite history or bulk update snapshots.

Compare aware instants in UTC for eligibility, optimistic concurrency and activity sorting, including folds. Reject ambiguous naive inputs where an aware instant is required after contract review. Adjust the test to compare instants for presentation fields while requiring exact semantic states. Requalify UTC and non-UTC writers against every reader, both folds, spring gaps, unchanged old records, genuine edits, drafts, saved decisions, exports, connection pools and mixed-version rollback.

**Risk.** Switching all writes or sessions to UTC without validating writer provenance can invalidate historical local records. Overly permissive matching could accept truly stale work. Older readers might reject newly generated tokens. A consistent, known writer zone only contains the first issue for homogeneous records. It does not repair mixed historical contexts or fold comparison. Production provenance is unverified. This is insufficient mitigation for publication. No migration, runtime setting or fingerprint change was made.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
