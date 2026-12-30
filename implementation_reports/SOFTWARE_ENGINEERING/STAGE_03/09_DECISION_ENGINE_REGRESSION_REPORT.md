# 09 · Decision engine regression

**Arithmetic passed. Workflow freshness failed across time zones.** [Independent calculation code](probes/mathqa.py.txt) · [Raw results](calculations/math.txt) · [Five integrated journeys](logs/browser.txt).

## Independent reference calculations

For reciprocal 3 × 3 matrices, normalize the cube roots of row products. Use the resulting eigenvector to compute λ from the first component of Aw divided by w. CR is (λ − 3) / (2 × 0.58). This avoids reproducing the iterative solver in [ahp.py](../../../backend/ahp.py).

| Pair values AB, AC, BC | Reference | Application |
|---|---|---|
| 2, 6, 3 | 60%, 30%, 10%. CR 0 | Exact, accepted |
| 9, 1/9, 9 | Equal priorities. CR 6.1302682 | Rounded 33.34%, 33.33%, 33.33%. Rejected |

For TOPSIS, independently measure distances from raw values to each column's best and worst extremes, scaling each difference by its weight divided by the column's Euclidean norm. Cost favors the minimum and quality favors the maximum. Divide distance from worst by the sum of both distances. The independent binary floating-point calculation agreed with the [Decimal implementation](../../../backend/topsis.py) within 10⁻¹², including rank.

| Scenario | A | B | C | Outcome |
|---|---:|---:|---:|---|
| Quotes (110,95), (130,85), (105,80), equal weights | .849587 | .190115 | .556299 | A, C, B |
| Cost becomes 95% | .800220 | .013794 | .959712 | C, A, B |
| Equal weights, A quality falls to 75 | .567186 | .365796 | .783026 | C, A, B |
| (1,0), (1,0), (2,0), quality weight 0 | 1 | 1 | 0 | Ranks 1, 1, 3 |

Invalid totals 99.99% and 100.01% and a negative weight were rejected. Missing quality, changed matrix revision, supplier timestamp and weight revision all correctly triggered review in the fixture. The same guard misfires for an equivalent timestamp in another zone. See [investigation](04_TIMEZONE_REGRESSION_INVESTIGATION.md).

## Application journeys

- [Browser scenarios](../../../frontend/tests-live/manual-journey.spec.ts) covered a saved project, three suppliers, criteria, evidence upload, mandatory price checks below, at and above the threshold, manual weighting, matrix, ranking, sensitivity, scenario, decision and PDF download.
- Inconsistent AHP was blocked. Approved AHP produced version 2 and preserved the manual report. A simulated provider outage and human-adjusted suggestion produced version 3 and preserved old evidence. The test read downloaded PDF contents.
- Account roles, decision attribution, supplier copies, templates and report preservation also passed. [Suite](logs/suite.txt) and [browser fixtures](logs/frontend.txt) cover dashboard, project editing, sensitivity, stale inputs, recommendation validation and report UI. The five integrated flows do not independently exercise every screen permutation.
- TOPSIS calculates scores. The [explanation layer](../../../backend/recommendation.py) selects precomputed comparisons with anonymous supplier references. Neither the simulation nor real earlier inference was allowed to select a winner or approve weights.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
