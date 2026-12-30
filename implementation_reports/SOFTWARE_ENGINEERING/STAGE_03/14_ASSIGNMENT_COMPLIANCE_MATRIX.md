# 14 · University assignment compliance

**95.5/100 for the preserved local candidate.** Stage 1 gave 76. Stage 2 reported 95.5. Independent reassessment arrived at the same evidence score. Release acceptance is separate.

| # | Requirement | Classification | Points | Independent basis |
|---|---|---|---:|---|
| 1 | At least three functional pages | VERIFIED | 10/10 | [Projects, evaluation, reports and accounts](logs/browser.txt) |
| 2 | Responsive navigation | VERIFIED | 8/8 | [Navigation and seven widths](11_ACCESSIBILITY_AND_RESPONSIVE_TESTING.md). Tall mobile navigation remains operable. |
| 3 | Registration and login | VERIFIED | 12/12 | [Free signup round trip](logs/feedback.txt) and [restricted mode](logs/hosted.txt) |
| 4 | Working general feedback | VERIFIED | 12/12 | [Real storage, administrator review and restart](05_FEEDBACK_FUNCTIONAL_VERIFICATION.md) |
| 5 | Relevant media | VERIFIED | 5/5 | [Guide](screenshots/help-320.png), image decode and matching seeded captures |
| 6 | Planning and technical tasks | VERIFIED | 6/6 | [Tasks](../../../docs/software-engineering/01-planning.md), [plan](02_INDEPENDENT_TEST_PLAN.md) |
| 7 | System design | VERIFIED | 7/7 | [Architecture](../../../docs/software-engineering/02-design.md), [database](07_DATABASE_MIGRATION_VERIFICATION.md) |
| 8 | Implementation | VERIFIED | 8/8 | [Manifest](integrity/candidate.sha256), [implementation](../../../docs/software-engineering/03-implementation.md) |
| 9 | Software testing | VERIFIED | 10/10 | [Regression results including failures](12_COMPLETE_REGRESSION_AND_BUILD_RESULTS.md) |
| 10 | Functional deployed website | IMPLEMENTED BUT NOT VERIFIED | 7.5/10 | [Earlier public release responds](15_PUBLICATION_AND_DEPLOYMENT_READINESS.md). No protected hosted workflow or hosted Stage 2 confirmation. |
| 11 | Comprehensive technical documentation | VERIFIED | 8/8 | [Five engineering phases](../../../docs/software-engineering/README.md), reports and release limitations |
| 12 | Accessible GitHub source | PARTIALLY IMPLEMENTED | 2/4 | [Public main](https://github.com/MaxiTechnology/SDSS) accessible at ed927f0. Candidate remains local. |

[Original method, section 12](../../../audit_reports/STAGE_1_FINAL_SOFTWARE_ENGINEERING_AUDIT_2026-12-31.md). Multiply each row by 1 for VERIFIED, 0.75 for IMPLEMENTED BUT NOT VERIFIED, 0.50 for PARTIALLY IMPLEMENTED or zero for MISSING. Exclude NOT APPLICABLE rows and normalize only if necessary. All twelve apply. The verified subtotal is 86, plus 7.5 and 2. Innovation remains embedded in design and implementation with no bonus.

The score measures evidence of functionality and engineering work. The navigation credit concerns navigability. It does not imply perfect matrix readability or accessibility. Testing credit reflects independently reproducible evidence, including failures. The old public release does not inherit local feedback or help credit. Hosted registration is intentionally restricted.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
