# Database and migrations

Migration 18 in `backend/migrations/018_team_management.sql` adds `auth_users.manage_team` with a default of false. Only active customer officers and approvers can hold this grant. Ownership remains in `workspaces.owner_id`. Resume the same presentation to apply missing versions. For an application rollback to version 17, keep the additive column and migration ledger intact. Review delegated grants before re-enabling version 18.

Migration 17 is in `backend/migrations/017_subscriptions.sql`. The existing migration runner uses a transaction, an advisory lock and `sdss_migrations`. It applies missing versions in order. The normal application requires this migration before serving requests. The presentation launcher applies it only inside a dedicated schema.

| Data | Invariant |
| --- | --- |
| workspaces, auth_users | One membership per user. A composite foreign key keeps an owner in their own workspace. The all-zero UUID identifies the original team. |
| purchasing_projects | Workspace foreign key and index. Project ownership is immutable through the API. Original records default to the shared workspace. |
| subscription_plans | Price in integer USD cents, interval, project, supplier and seat allowances, fair use, self-service flag and feature codes |
| subscriptions | One current record per customer workspace. Tracks start, period, expiry, renewal, cancellation, revision and payment reference |
| payment_transactions | Immutable quoted amount and currency, unique workspace request UUID and at most one pending payment per workspace |
| payment_events, invoices | One terminal event and at most one numbered invoice per transaction |
| subscription_history | Time, actor where applicable, action, plan and payment link |
| enterprise_inquiries | Workspace, fictional contact, request and timestamp |

Usage is calculated from persisted project, supplier and active membership rows. No separate counter can drift. There is no project archive state, so every retained project counts. Adjust plan configuration through a reviewed database change to `subscription_plans`. Use a new migration for existing databases. Updating the original seed SQL alone does not change installed catalogs.

## Upgrade procedure

1. Stop application writes. Take a verified private backup and test restoration in isolation. Record the current version and counts of users, projects, decisions and evidence.
2. With the intended private connection configured, run `python database.py` from the backend using the repository environment. Repeat to verify the version ledger. Start the new application only after migration succeeds.
3. Check `SELECT max(version) FROM sdss_migrations` returns 18. Verify the original administrator, an existing project and a historical report using their original credentials. The legacy workspace receives no paid charges or new limits.

A separate local probe created a version 16 schema with the archived baseline, inserted an administrator and 22 projects and ran the new migrations twice. Identity, password hash, role, project numbers and update times matched the originals. No subscription was assigned. The probe rolled back.

## Recovery

A failed migration rolls back atomically. For a presentation, stop the processes and resume an earlier printed schema. Reset always allocates another schema. No existing schema is truncated or dropped by the presentation launcher.

For a regular installation, stop writes and preserve a second backup before recovery. Restore the verified pre-upgrade backup into a separate database, validate counts and account access with the corresponding earlier release, then switch the private connection. Reconcile any post-upgrade writes before opening access. Never expose a database containing customer workspaces to the previous shared-access application. No automatic down migration removes billing or historical data.
