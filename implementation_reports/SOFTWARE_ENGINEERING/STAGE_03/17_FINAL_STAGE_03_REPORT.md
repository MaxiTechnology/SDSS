# 17 · SUPPLIER-SMART DSS — independent final testing

**31 December 2026 · Stage 3 acceptance INCOMPLETE · NO-GO for Stage 4**

The local candidate satisfies the missing feedback and media requirements. The release gate failed because identical saved inputs can be treated as stale, and direct eligibility checks can accept an old review during a repeated daylight-saving hour. The first defect is present on ed927f0 and the candidate. A high academic evidence score cannot make these conditions safe for deployment.

## Findings for the owner

- **Integrity.** Branch `feature/assignment-stage-02`, base ed927f0. The archive contains 305 files including 70 modified or new paths. All files matched on recovery and after testing. Ubuntu recovery path `~/ssdss-q3-1231/candidate.tar`, SHA-256 `5f614274612e6260ca74242d645c2d84633f8563717b2464e48b84fc32cff989`.
- **Core results.** 167 backend and deployment tests in UTC plus 186 frontend tests passed, zero skips. Five integrated decision journeys and the separate feedback, billing/team and local academic HTTPS runners passed. The focused timezone comparison had two UTC passes and six regional failures. The same stored decision returned 409 on revision in three zones. No changes were made to historical decisions.
- **Additional checks.** Two independent API tests passed. Fifteen extended production layout checks completed on rerun and one diagnostic confirmed lost focus. Independent AHP and TOPSIS calculations matched. The first migration and UI harness assumptions, diagnostic failures and corrected test conditions are preserved. See [execution details](12_COMPLETE_REGRESSION_AND_BUILD_RESULTS.md).
- **Storage and protection.** Real PostgreSQL persistence, restart, receipt replay, access denial, race handling and role restrictions were demonstrated. Restore, transaction abort, upgrade and replay preserved all 29 prior non-ledger table digests. The private test cluster was stopped.
- **AI.** All 18 fixture error cases preserved approved weights. Same-key simultaneous calls invoked the simulated provider twice. No new external inference. The Stage 2 timeout remains historical evidence.
- **Defects.** Two P1, four P2, one P3. No P0. No application corrections applied. The harness changes only affect independent evidence. Further issues concern recent activity ordering, matrix visibility, text contrast, dialog focus and duplicate provider work.
- **Limits.** Real Docker image build blocked by unavailable engine. No clean install, production restore, authenticated hosted workflow, physical-device evaluation, screen-reader certification or current provider availability test. Local file selection and TLS rehearsals succeeded. The public website and repository still identify the older revision.
- **Assignment.** [Original scoring model](14_ASSIGNMENT_COMPLIANCE_MATRIX.md) gives **95.5/100**, ten verified, one implemented but not verified and one partially implemented. Final submission remains on hold.

## Decision requested

Approve or revise the [historical compatibility proposal](04_TIMEZONE_REGRESSION_INVESTIGATION.md) before implementation. Preserve existing token encodings on valid legacy reads, normalize new instant comparisons, avoid rewriting snapshots and test both old and new records. Approval for that correction would leave publication and database operations subject to separate authorization.

## Report index

| Area | Records |
|---|---|
| Scope | [01 Summary](01_EXECUTIVE_SUMMARY.md) · [02 Plan](02_INDEPENDENT_TEST_PLAN.md) · [03 Identity](03_CANDIDATE_BASELINE_AND_INTEGRITY.md) |
| Critical defect | [04 Timezone investigation and proposed correction](04_TIMEZONE_REGRESSION_INVESTIGATION.md) |
| Customer and database | [05 Feedback](05_FEEDBACK_FUNCTIONAL_VERIFICATION.md) · [06 Security](06_SECURITY_AND_ACCESS_CONTROL_REPORT.md) · [07 Migration](07_DATABASE_MIGRATION_VERIFICATION.md) · [08 Accounts and subscriptions](08_AUTHENTICATION_AND_SUBSCRIPTION_TESTING.md) |
| Evaluation | [09 Decisions and independent math](09_DECISION_ENGINE_REGRESSION_REPORT.md) · [10 AI resilience](10_CLOUDFLARE_AI_RESILIENCE_REPORT.md) |
| Interface and regression | [11 Accessibility and screenshots](11_ACCESSIBILITY_AND_RESPONSIVE_TESTING.md) · [12 Full execution results](12_COMPLETE_REGRESSION_AND_BUILD_RESULTS.md) |
| Release | [13 Defect register](13_DEFECT_REGISTER_AND_CORRECTIONS.md) · [14 Assignment matrix](14_ASSIGNMENT_COMPLIANCE_MATRIX.md) · [15 Publication and rollback](15_PUBLICATION_AND_DEPLOYMENT_READINESS.md) · [16 Acceptance](16_FINAL_STAGE_03_ACCEPTANCE_MATRIX.md) |

No commit, push, merge, hosted database modification, deployment, Render change, real payment or Windows policy change occurred. Only local Stage 3 evidence was added to the workspace.

---

[Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
