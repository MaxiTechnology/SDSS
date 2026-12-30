# 01 · SSDSS independent qualification

**31 December 2026 · NO-GO for Stage 4. Stage 3 acceptance remains incomplete.**

A previously saved matrix and decision can appear outdated without any input changing. On the same database, switching between UTC and three regional time zones made the application reject a revised decision with HTTP 409. During the repeated hour at the end of daylight saving, another check treated two supplier timestamps an hour apart as identical. These are high-severity issues. The first is reproduced on both releases and the second affects shared evaluation code. No historical records were rewritten.

| What the owner can rely on | What still needs work |
|---|---|
| A recoverable, verified local candidate. Full UTC suites passed. | Approve a compatibility strategy, correct the timestamp comparisons and repeat qualification. |
| Real PostgreSQL feedback, isolated roles, administrator review, migration and restoration. | Fix clipped matrix prices, low contrast and lost dialog focus. Control simultaneous AI requests. |
| Matching local production assets and TLS startup rehearsals. | Build the actual image, verify an environment-specific backup and complete protected hosted acceptance after approval. |

**Academic evidence estimate 95.5/100.** Ten requirements verified, one implemented pending verification and one partial. This score measures assignment evidence. It cannot override the release blockers.

[Owner decision and risks](04_TIMEZONE_REGRESSION_INVESTIGATION.md) · [Defects](13_DEFECT_REGISTER_AND_CORRECTIONS.md) · [Acceptance gates](16_FINAL_STAGE_03_ACCEPTANCE_MATRIX.md) · [Full report](17_FINAL_STAGE_03_REPORT.md)

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
