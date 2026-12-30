# 02 · Independent test plan and scope

The unit under review is the preserved working tree on feature/assignment-stage-02. The control is the Git export of ed927f0. Compare independent observations with the [Stage 1 audit](../../../audit_reports/STAGE_1_FINAL_SOFTWARE_ENGINEERING_AUDIT_2026-12-31.md) (local, ignored), [Stage 2 report index](../STAGE_02/13_FINAL_STAGE_02_REPORT.md), its 13 reports and the [academic guide](../../../docs/software-engineering/README.md). Historical context includes [monetization testing](../../business_model_monetization/08_TEST_RESULTS_AND_REGRESSION_REPORT.md) and [earlier AI evidence](../../cloudflare_ai/VERIFICATION.md). Earlier pass counts receive no credit in current execution totals.

| Phase | Independent method and acceptance rule | Evidence |
|---|---|---|
| A | Inventory Git, restore outside checkout, compare every file before and after. | [Integrity](03_CANDIDATE_BASELINE_AND_INTEGRITY.md) |
| B | Identical read test in each tree and zone. Change only session zone on populated storage. Compare eligibility, freshness, history and PDF. | [Time](04_TIMEZONE_REGRESSION_INVESTIGATION.md) |
| C–D | Browser against built assets and API, separate TestClient cases, competing writers, denied roles and SQL reads. Expect a single receipt and conflict on stale review. | [Function](05_FEEDBACK_FUNCTIONAL_VERIFICATION.md), [access](06_SECURITY_AND_ACCESS_CONTROL_REPORT.md) |
| E | Fresh, seeded upgrade, transaction faults, replay and restore. Every old record must compare equal. | [Database](07_DATABASE_MIGRATION_VERIFICATION.md) |
| F–G | Verify sessions, paid gates, team limits, scenarios, decisions and exports. Cross-check calculations independently. | [Accounts](08_AUTHENTICATION_AND_SUBSCRIPTION_TESTING.md), [DSS](09_DECISION_ENGINE_REGRESSION_REPORT.md) |
| H | Simulate transport errors and contention. Preserve approvals and count outbound fixture invocations. No real inference. | [AI](10_CLOUDFLARE_AI_RESILIENCE_REPORT.md) |
| I | Seven widths, keyboard checks, image decode, DOM measurements and visual review. | [UI](11_ACCESSIBILITY_AND_RESPONSIVE_TESTING.md) |
| J | Execute complete source suites and compare production artifacts with Dockerfile inputs. | [Execution](12_COMPLETE_REGRESSION_AND_BUILD_RESULTS.md) |
| K–L | Rescore using the original multipliers, inspect the public release anonymously and assess rollback. | [Assignment](14_ASSIGNMENT_COMPLIANCE_MATRIX.md), [release](15_PUBLICATION_AND_DEPLOYMENT_READINESS.md) |

Use a private WSL cluster, synthetic identities and databases, no hosted writes, no dependency changes. Report initial failures even when a test assumption is corrected. Severity reflects effect on users, data and recovery. No P0 or P1 can remain open at acceptance. A successful diagnostic can expose a failure in the product. No application patch was authorized for historical compatibility. See [gate decisions](16_FINAL_STAGE_03_ACCEPTANCE_MATRIX.md).

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
