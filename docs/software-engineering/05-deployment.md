# Deployment and recovery

**Release gate closed.** Stage 2 has no authorized publication, Render update or Neon migration. This procedure is for a future approved release. The [existing Dockerfile](../../Dockerfile) packages backend modules, migrations and built frontend assets. The startup script does not apply schema changes.

## Before any release

- Review the candidate diff and tests, pin an exact source revision and build the Docker image in staging. Confirm real automatic deployment settings before a push. Capture the old image, migration ledger and an encrypted, restorable database recovery point. Prove restoration in isolation.
- Verify the target identity, restricted database role, TLS, allowed origin, authentication mode and provider configuration. Use the invitation-only [academic contract](../../deploy/ACADEMIC.md) when applicable. Never initialize an existing database or mix it with the local demo.
- Rehearse with synthetic data. Coordinate a maintenance window. The old academic startup expects exactly 1–18. The new startup expects exactly 1–19 and active feedback row policies. A mixed rollout can fail on restart.

## Approved upgrade sequence

1. Drain writes and record baseline counts for each workspace with authorized access. Check that the existing ledger and backup match the intended database.
2. From the reviewed backend run the migration runner `python database.py` once with private operator settings. It serializes upgrades and consults sdss_migrations. Verify versions 1–19, the feedback table, forced row security and unchanged project counts. Use the runner for replay, since individual SQL files are ordered migration steps.
3. Start the matching candidate, then verify HTTPS assets, session, invited login, disabled public registration, authenticated project read, isolated test feedback receipt, administrator status, cross-workspace denial, reports, plans and restart. Use an approved test workspace only. Record the SHA, test date and sanitized outcomes before reopening access.

## Recovery

Stop on a migration failure, mismatched ledger, access-control regression or unexpected data change. Keep writes paused and diagnose the transaction. If 019 has committed, the old academic image rejects the newer ledger. Prefer a reviewed forward fix. If a rollback is necessary, preserve the current data and any post-upgrade submissions, restore the verified pre-upgrade backup into separate storage, reconcile intervening writes and verify the matching previous image before cutover. Never remove the migration record or drop feedback to make the old image start.

No production recovery or restore was carried out for this local assignment.
