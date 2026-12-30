# 12 · Regression, production build and execution record

**Date** 31 December 2026 in Yekaterinburg. [Commands, working directories, initial PGTZ, exits and wall times in milliseconds](logs/runs.tsv). [Environment](logs/versions.txt) and [lock comparison](logs/integrity.txt). Tests overlapped, so elapsed times must not be added as total duration.

| Scope | Final result | Wall time | Exit |
|---|---|---:|---:|
| [TypeScript](logs/check.txt) | Pass | 0.858 s | 0 |
| [Production](logs/build.txt), [repeat](logs/build2.txt), [Dockerfile inputs](logs/docker-input.txt) | Three builds succeeded | 1.234 / 1.128 / 1.250 s | 0 each |
| [Pytest UTC](logs/suite.txt) | 149 backend + 18 deployment = 167 passed, zero skipped, one deprecation warning | 191.614 s | 0 |
| [Frontend fixtures](logs/frontend.txt) | 186 passed, zero skipped | 280.888 s | 0 |
| [Real DSS browser](logs/browser.txt) | 5 passed, fixture AI | 55.729 s | 0 |
| [Feedback](logs/feedback.txt) and [billing](logs/billing.txt) | Separate browser runners passed with process restarts | 14.477 / 63.243 s | 0 each |
| [Academic HTTPS](logs/hosted.txt) and [selected runtime files](logs/package.txt) | Two TLS runs on separate new databases | 13.052 / 10.002 s | 0 each |
| [Additional API and transport probes](logs/extra.txt) | 2 passed. External pytest root reported three unknown-marker warnings and the existing TestClient warning | 8.417 s | 0 |
| [Responsive extension](logs/ux2.txt) and [focus diagnostic](logs/focus.txt) | 15 passed + 1 observation. Product defects recorded | 16.927 / 5.926 s | 0 each |
| [Math](calculations/math.txt) and [DST](logs/dst.txt) | Assertions executed and defects reproduced | 1.996 / 1.304 s | 0 each |
| [Two-tree time matrix](04_TIMEZONE_REGRESSION_INVESTIGATION.md) | 2 UTC passes, 6 regional failures | See individual ledger rows | 0 / 1 |
| [Upgrade and recovery](07_DATABASE_MIGRATION_VERIFICATION.md) | Corrected rehearsal passed | 4.645 s | 0 |

**Counting.** The complete repository suites cover 353 passing tests. Five live-local DSS cases, two independent API cases, viewport extensions, repeated timezone cases and separate acceptance scripts are reported separately because they overlap or have different purposes. The first upgrade harness exited 1 and the first viewport harness exited 1 with 10 failures. Neither is silently replaced. Browser and API fixtures are distinct from storage-backed flows. No live provider request, fresh package installation, production database operation, signed-in public test or Docker image build was counted.

## Reproduction on disposable storage

- Ubuntu WSL2 Linux 6.18.58.1, Python 3.14.4, PostgreSQL 18.7, Node 24.24.0, npm 11.21.3, Playwright 1.65.1 and Chrome 159.0.8154.112. Reused the existing locked Python environment and copied existing Linux node_modules. Offline npm mode. No dependency or security policy changes.
- `$T` is the private Ubuntu checkpoint directory from [03](03_CANDIDATE_BASELINE_AND_INTEGRITY.md). `src` is the verified extraction, `base` the Git archive and `tests` the private probes. Follow [academic test setup](../../../docs/software-engineering/04-testing.md). Only use a fresh, isolated cluster. This run used 127.0.0.1 port 56743 with restricted role qa3 and local TLS certificate. Set DATABASE_URL and SDSS_PROFILE_TEST_DATABASE_URL privately to ssdss_ui04_isolated. Supply separate verified TLS URLs via SDSS_ACADEMIC_TEST_DATABASE_URL for rc_hosted and rc_hosted_123456789a. Enable SDSS_RUN_DATABASE_TESTS and SDSS_RUN_BROWSER_DATABASE_TESTS, set CHROME_BIN and temporary SDSS_TEST_CERT and SDSS_TEST_KEY paths. Remove external provider settings. The native academic runner supplies throwaway synthetic values for configuration validation.
- Run the commands in the ledger with the indicated directories and zones. For Python probes from backend use `PYTHONPATH=.`. Probe files here have a final .txt suffix to prevent accidental execution or pytest collection. Copy into private storage and remove only that suffix there. The first migration harness is included for failure analysis. Use its seed mode on the base, backup and restore, then run rehearsal.py on the candidate. Never point a probe at existing storage. The standalone aggregate verification requires local cluster-operator access over a private Unix socket.
- The production UI extension uses [config](probes/independent.config.ts.txt) and copied [UX](probes/ux.spec.ts.txt), [workflow](probes/wide.spec.ts.txt) and [focus](probes/focus.spec.ts.txt) cases in a separate frontend/independent directory with tests/fixtures.ts and tests/report-fixture.json. Run focus separately. The production preview used 5193. Regular suites used 5173, 5174/8001, 5176/8002 and 8553 for local TLS. A pause separated shared ports.
- All installed npm package versions matched the lock (27 of 78 entries present, others optional). The Python lock comparison emitted no version mismatches. Built JS 441.33 kB and CSS 90.06 kB. Dockerfile-selected frontend files with existing modules and ordinary frontend produced identical SHA-256 aggregates across 97 files. Rehearsed the runtime file subset without demo/test launchers on WSL with the compiled assets. This does not prove a clean npm ci, OS package availability, image permissions or Docker build reproducibility. `docker version --format '{{.Server.Version}}'` and image inventory could not reach Docker Desktop's Linux engine, exit 1. No daemon startup, image pull or install.
- Logs are sanitized extracts. Private paths, credentials, synthetic UUIDs and process noise were excluded where appropriate. Silent utilities have exit evidence in the ledger. The cluster was stopped after testing.
- The private pytest log contains 167 PASSED entries. The shareable extract retains 166 individual entries and the original 167-pass summary. One parameterized deploy/tests/test_configuration.py::test_rejects_unsafe_or_ambiguous_origins line matched the redaction filter. Its parameters are omitted. The raw browser logs contained 186 and 15 success marks for the regular and expanded runs respectively.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
