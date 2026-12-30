# 07 · Migration 019 and recovery

**Pass for local schema deployment and record preservation.** PostgreSQL 18.7 used a new private cluster, loopback only. The QA role owned the test databases without superuser or row-security bypass privileges. The isolated cluster operator performed backup and full-table comparisons across tenants. API operations used the restricted account. No hosted storage was used.

## Rehearsal

1. [Fresh install](logs/fresh.txt) ran the candidate [migration runner](../../../backend/database.py) and a separate [academic rehearsal](logs/hosted.txt) verified the 1–19 ledger. Migration 019 is the next step after 018, guarded by a transaction and advisory lock.
2. [Seed](logs/seed.txt) used the original backend to migrate to 018, initialize synthetic customers and add a team member, scenario and deferred decision. A custom-format pg_dump of upgrade3 restored to empty restore3 via pg_restore with exit-on-error. Both utilities were silent and exited 0 per [ledger](logs/runs.tsv).
3. [Comparison](probes/rehearsal.py.txt) compared row counts and a SHA-256 digest of every table's sorted JSON records against the [original manifest](integrity/tables-018.json). All 29 existing non-ledger tables matched on restore, after each fault, after upgrade, after replay and after timezone reads. The migration ledger was verified separately.
4. Injected a division error after executing the entire migration SQL inside its transaction. The database retained versions 1–18 without a feedback relation. Then deliberately rolled back an outer transaction after the nested migration. Again it retained 018. This checks transactional abort, not abrupt host or power loss.
5. [Catalog results](logs/rehearsal.txt) confirm 019 exactly once on two successive normal invocations, UUID primary key, sender/request uniqueness, workspace and membership references, reviewer reference, validation constraints, five indexes including the two key indexes, four policies and forced active row security. The API exercised row visibility, duplicate and conflict behavior. Direct negative tests of every possible SQL constraint were outside this run.

| Representative data | Before, restored and upgraded |
|---|---|
| Accounts and collaboration | 5 accounts including the invited member, 4 workspaces, 1 session |
| Purchasing | 3 projects, 9 suppliers, 3 criteria sets, 3 weight sets and 3 matrices |
| Evidence | 3 rankings, 1 decision, 1 scenario |
| Commercial | 3 subscriptions, 2 invoices, 3 transactions, 3 events and 6 subscription history entries |

**Initial harness failure.** In [the first attempt](logs/migration.txt), the fault rolled back correctly. A later rollback issued after `database.migrate` returned was too late because the runner had already committed the outermost transaction. That assertion failed on upgrade3. No ledger was edited. The [corrected probe](logs/rehearsal.txt) on the separately restored backup opened a transaction first. It demonstrated both fault paths and successful replay. Never assume a post-return rollback can undo a committed migration.

**Operational consequences.** [Academic startup](../../../backend/hosted.py) requires exactly 1–19 and active feedback policies. Its predecessor expected 1–18. Restore feasibility was shown locally. Hosted recovery privileges, capacity, time, snapshots and provider-specific behavior remain operator checks. Follow [release and rollback](15_PUBLICATION_AND_DEPLOYMENT_READINESS.md).

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
