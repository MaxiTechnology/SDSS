# 11 · Deployment readiness and rollback plan

**Local rehearsal passed. Production approval is outstanding.** See the [operator runbook](../../../docs/software-engineering/05-deployment.md).

| Gate | Result |
|---|---|
| TypeScript and production assets | [Check](logs/check.txt) and [build](logs/build.txt) succeeded under Ubuntu. |
| Fresh database, upgrade and replay | [Populated 018 → 019 and replay](logs/upgrade2.txt) preserved all compared synthetic records. The test read customer projects with each workspace selected. |
| Production entry point | [Local TLS](logs/hosted.txt) verified HTTPS, session controls, denied signup, role boundaries, simulated billing, feedback persistence and restart. |
| Candidate image, production backup and deployment | Pending a separate review. No production restore, image release, Neon migration or Render change occurred. |

An authorized operator must verify the image SHA, database role, exact origins, TLS, release settings, tested recovery point and maintenance plan. Coordinate code and schema because the academic validator accepts an exact ledger. If migration fails, stop and investigate before opening traffic. After 019 commits, prefer a forward correction or restore the verified pre-upgrade backup in separate storage with the matching previous image. Preserve post-upgrade writes for reconciliation. The local source archive cannot restore a database.

Do not publish the private configuration, credentials, database snapshots or raw traces. A publication decision belongs to a later stage.
