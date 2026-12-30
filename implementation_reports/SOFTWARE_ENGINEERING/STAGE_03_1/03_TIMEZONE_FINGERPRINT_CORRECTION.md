# 03 · Q3-01 · Matrix identity and freshness

## Reproduction

Open a saved purchase with approved weights, eligible suppliers, saved matrix, TOPSIS run and Deferred decision through a connection with a different session timezone. The former token included the offset-bearing ISO representation of supplier modification times. An identical instant could become a different token, triggering Needs review. Stage 3 observed two passes and six failures across two trees. This round repeated the original projection test against `ed927f0` and compared the corrected reader.

|Session|Baseline|Corrected|
|---|---|---|
|UTC|[Pass](logs/ctrl-UTC.txt)|[Pass](logs/tz-UTC.txt)|
|Europe/Berlin|[Fail](logs/ctrl-Berlin.txt)|[Pass](logs/tz-Berlin.txt)|
|Asia/Yekaterinburg|[Fail](logs/ctrl-Yekaterinburg.txt)|[Pass](logs/tz-Yekaterinburg.txt)|
|America/New_York|[Fail](logs/ctrl-New_York.txt)|[Pass](logs/tz-New_York.txt)|

## Algorithm and trust boundary

1. `backend/workflow.py::instant` requires an offset for datetime inputs and converts to UTC. `matrix_token` retains the input order and renders each supplier ID, updated instant and review revision. ISO output retains microseconds when present and uses `+00:00`. Historical date-only literals remain literal. No inferred local timezone is applied to naive datetimes.
2. Keep the existing JSON sequence of criteria revision, currency, weight revision and supplier tuples. Retain the independent price-unit discriminator where applicable. Hash the exact serialization with SHA-256. A UTC writer produces the old UTC encoding.
3. For an existing matrix only, compare its database token to that result. On mismatch, independently render the **entire** ordered set into Europe/Berlin, Asia/Yekaterinburg or America/New_York using IANA rules for each instant. Retain the original token only if the full digest matches. Never mix writer zones per row. Missing zone data skips that alternative. Unmatched records remain stale. A browser cannot supply the evidence for legacy acceptance.
4. `backend/project_read.py` and `backend/app.py` matrix contexts and `workflow.derive` share this interpretation. Matrix revision and ranking validity checks still apply independently. Exact retries avoid replacing the old token. A deliberate content change advances the matrix revision with the canonical token. The decision history keeps its original snapshot.

`backend/test_workflow_read.py` compares the presentation timestamp as an instant while still asserting workflow state. `backend/test_workflow_time.py` exercises precision and changed inputs. [Historical API and storage tests](05_LEGACY_COMPATIBILITY_AND_DATA_INTEGRITY.md) check outcomes independently of that assertion. Session-specific display remains intact.

**Disposition — closed for the verified encodings.** The token proves equivalence under the revision discipline of the application. It cannot identify a writer's actual location or certify out-of-band edits that bypass revision and timestamp updates. Unprovable historical encodings require explicit review and recalculation. No data backfill.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
