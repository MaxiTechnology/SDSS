# 02 · Remediation plan and baseline

The release unit is the working tree on `feature/assignment-stage-02`, based on `ed927f059dafc078bc49371ec4d0ffb30a7d8330`. The base alone lacks Stage 2. The [initial Git inventory](integrity/changes.txt) included 12 modified and 148 untracked paths. All were retained. No reset, staging, branch switch or commit was necessary.

## Order of work

1. Validate the existing [Stage 3 archive](../STAGE_03/03_CANDIDATE_BASELINE_AND_INTEGRITY.md) in a separate directory. All 305 original hashes matched both extraction and pre-edit files. Include 90 Stage 3 files and the Stage 1 audit in a new 396-file checkpoint. Exercise recovery before editing.
2. Keep the Git baseline, preserved candidate, trial tree and release copy distinct. Reproduce the old failures, generate legacy records with original code and test read compatibility before allowing a changed save in a disposable clone.
3. Correct Q3-01 through Q3-03 in the shared workflow and consumers. Exercise offset, transition, revision and historical controls. Repair Q3-04 through Q3-06 in existing components. Count upstream fixture invocations across processes for Q3-07.
4. Qualify against isolated PostgreSQL, Chromium, HTTPS, production assets and the local Docker image. Compare the release copy against the final working files. Reconcile results with Stage 3 and keep the release decision separate from academic scoring.

## Recovery identifiers

|Artifact under Ubuntu home|SHA-256|
|---|---|
|`ssdss-q3-1231/candidate.tar`|`5f614274612e6260ca74242d645c2d84633f8563717b2464e48b84fc32cff989`|
|`ssdss-q31-1231/before.tar`|`cf0028970fc5989e3a997129c6143a190c4faa6bf604e35e83a9872058ffbd83`|
|`ssdss-q31-1231/rc.tar`|`bc0eab62ae551c8bc7788b5cc08ad170efd67d58d7e7f759140162eb17f806ab`|

Compare the [before](integrity/before.sha256) and [after](integrity/rc.sha256) manifests. The [release comparison](logs/identity.txt) covers 400 files, 13 edits and four additions before the new evidence directory. All 207 application and test files in scope matched their verification copy. Stage 2 and 3 reports remained byte-identical. The intentional scope excludes Git internals, local secrets, generated dependency/build trees and the self-referential Stage 3.1 evidence. Archive addresses are local to this machine.

The schema ceiling remained `backend/migrations/019` by sequence. No migration was added. The database control is the local schema and restored synthetic data. Production database contents were neither sampled nor changed. See [recovery instructions](11_SECURITY_AND_RECOVERY_VERIFICATION.md).

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
