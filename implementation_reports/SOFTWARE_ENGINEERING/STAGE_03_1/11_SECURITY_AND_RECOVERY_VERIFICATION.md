# 11 · Security and recovery

## Control verification

- [Backend and deployment suite](logs/suite.txt) exercises authentication, password rules, expiry and revocation, project permissions, workspace boundaries, billing, AI consent, feedback and deployment configuration. [Local academic HTTPS](logs/finalhosted.txt) checked origin, CSRF, startup role, RLS, rotation, sessions, plan, invoice and quota persistence. Open hosted signup and real charging remain disabled.
- [Browser journey](logs/finalfeedback.txt) created a local Free user, signed in, submitted one item, verified customer denial and confirmed administrator changes against storage after shutdown. [Additional probes](logs/extra.txt) rejected 14 invalid field cases and malformed JSON, checked optional ratings and average 3.0 from 10 rated out of 15, page separation and filters. Competing reviewers got 200 and 409. A six-way request burst yielded five 201s and one 429. Workspace roles were denied management list, detail and patch.
- [Billing and team](logs/finalbilling.txt) checked delegation, mandatory changes, removal and the ten-seat Business limit. [Decision journeys](logs/finalbrowser.txt) exercised evidence, attributed approvals, failure recovery and preservation of earlier reports. [AI boundaries](07_AI_CONCURRENCY_AND_RESILIENCE.md) used controlled fixtures only. No feedback was submitted to external providers.
- The [file comparison](logs/identity.txt) checks selected secret patterns and historical evidence. This is a bounded check. Reinspect the staged set before publication. Keep private connection data, TLS keys, raw storage and recovery archives outside source control.

## PostgreSQL and restoration

The WSL cluster used separate local storage and port 56747 with synthetic records. [Fresh initialization](logs/fresh.txt) and the [academic startup](logs/finalhosted.txt) reached 019. [Migration probe](logs/migration.txt) checked a populated 018 database, injected an error after DDL and ledger insertion, observed rollback to 018 and verified success and replay through 019. Constraints, primary and request keys, recent, sender and queue indexes, four policies and forced RLS were inspected. Older table contents matched the [018 digests](integrity/tables-018.json).

The ledger records `pg_dump -Fc -f $T/backup18 upgrade3` and `pg_restore --exit-on-error -d restore3 $T/backup18`. Both exited 0 into dedicated storage. Their successful commands were silent. Use [seed driver](probes/migration.py.txt), [restore and upgrade checks](probes/upgrade.py.txt) and [legacy checks](05_LEGACY_COMPATIBILITY_AND_DATA_INTEGRITY.md) for data verification. The isolated WSL PostgreSQL instance was stopped with `pg_ctl -m fast stop` and status confirmed no server running. The Docker smoke test used independent storage. This exercise cannot certify production recovery times or the state of Neon.

## Filesystem recovery

Use a **new empty directory** per recovery. Verify [before archive checksums](integrity/checkpoint.txt) or [release archive checksums](integrity/release.txt) under `~/ssdss-q31-1231`. For example, from that directory run the following in Ubuntu for the pre-edit copy.

```bash
target=$(mktemp -d)
tar -xf before.tar -C "$target"
manifest="$PWD/before.sha256"
(cd "$target" && sha256sum --check "$manifest")
```

For the release substitute `rc.tar` and `rc.sha256`. Confirm 396 or 400 matching files respectively. Compare restored paths with local edits before any selective recovery. Never extract over an active working tree. These files do not replace independent encrypted backups of business data.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
