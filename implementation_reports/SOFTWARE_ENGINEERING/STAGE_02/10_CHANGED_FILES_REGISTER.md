# 10 · Changed files register

Paths are relative to the repository. Base ed927f0, local branch feature/assignment-stage-02. Files remain local for review. The [file inventory](logs/files.txt) lists individual paths. The implementation and evidence remain uncommitted.

| Area | Files | Change |
|---|---|---|
| Submission and management | backend/feedback.py, backend/migrations/019_feedback.sql | New router, validation, transaction-local actor, queue, review, row policies and ledger entry. |
| Integration | backend/app.py, backend/auth.py, backend/database.py, backend/hosted.py | Register router, sanitize validation errors, add permissions, run 019 and update hosted startup gates. |
| Backend tests | backend/test_feedback.py, backend/test_user_profile.py | New coverage. Update latest version expectation and ensure the profile subprocess imports from backend when launched at repository root. |
| Browser and HTTPS journeys | backend/run_feedback_journey.py, backend/run_hosted_journey.py, frontend/feedback-journey.mjs | New two-process feedback test and local HTTPS assertions for review and persistence. |
| UI | frontend/src/main.tsx, frontend/src/support.tsx, frontend/src/support.css | Extend shell, add form, review queue, dialog and guide. |
| Guide images | frontend/public/assets/help-matrix.png, frontend/public/assets/help-ranking.png | Actual browser captures from isolated synthetic data. |
| Frontend tests | frontend/tests/support.spec.ts, frontend/playwright.config.ts, frontend/playwright.live.config.ts | Add seven tests and support an explicit Chrome executable, keeping the existing default. |
| Existing guides | README.md, deploy/README.md, deploy/ACADEMIC.md | Current entry point, migration level, verification and operational boundaries. |
| Academic material | docs/software-engineering/ | Assessor index and five engineering phases. |
| Review bundle | implementation_reports/SOFTWARE_ENGINEERING/STAGE_02/ | Thirteen reports, synthetic screenshots and sanitized text evidence. |

The historical MVP, Stage 1, monetization and Cloudflare reports are unchanged. No edits to render.yaml, Dockerfile, dependency manifests, lockfiles, decision algorithms, payment providers or Cloudflare transport. Temporary WSL test files and private recovery material are outside the submission.
