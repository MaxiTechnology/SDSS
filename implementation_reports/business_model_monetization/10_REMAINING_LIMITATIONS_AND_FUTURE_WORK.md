# Remaining limitations and future work

## Before production

1. Keep public sign-up confined to the isolated presentation. Commission an independent review of workspace isolation, request handling, file parsing, account abuse controls, audit retention and privacy. Address the December S01 evidence parser risk. The presentation only uses trusted synthetic inputs.
2. Resolve and recheck D02 outside UTC and Q02 for root-wide test discovery. Qualify deployment, backups, restore, monitoring, rate limits and connection-pool capacity in a production-like environment.
3. Select a supported payment processor and use hosted checkout, verified event signatures, reconciliation, refunds, taxes and compliant invoicing. Add a durable renewal and expiration worker, payment failure handling and notification policies. The current text invoices are demonstrations. No merchant is configured.
4. Version the commercial catalog before selling. Define grandfathering, currency and tax policies. Current MRR uses current plan prices. The demonstration uses fixed monthly USD terms, immediate changes and manual renewals. It has no proration, scheduled billing or trial clock.
5. Review the provider's data handling and usage budget before commercial use. Live inference uses synthetic demonstration data for [verification](../cloudflare_ai/VERIFICATION.md). The optional offline example cannot infer priorities. No new supplier recommendation model was added.
6. Define enterprise service levels, onboarding and contact handling. No private hosting, custom reporting, integrations or dedicated support are delivered through this module. The inquiry form only saves requests. Optional usage credits and one-time purchases remain disabled.
7. Validate demand and willingness to pay through customer trials. The academic figures are synthetic and provide no evidence of real conversion or commercial viability.

## Operational choices

An account belongs to a single workspace. Business seats include the owner. Revocation deactivates an account and retains its username for attribution. There is no invitation email or workspace transfer. All retained projects count because there is no archive state. Business has configurable guardrails of 1,000 projects and 500 suppliers per project. Load at those limits was not benchmarked. Search and project access are scoped, while global usernames and project reference numbering remain shared within an installation.

Every reset preserves the previous demonstration. Repeated rehearsals consume local schema and build-cache space. Review and retire obsolete disposable environments under an explicit retention policy. The launcher never deletes a prior customer workspace.
