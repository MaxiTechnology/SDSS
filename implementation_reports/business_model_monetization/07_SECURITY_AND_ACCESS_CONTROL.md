# Security and access control

## Boundary

The presentation is intended for trusted participants on a local machine with fictional input. Normal application startup never enables customer registration or simulated checkout. The separate launcher requires a local database named `ssdss_ui04_isolated`, an unprivileged PostgreSQL role, a dedicated randomly named schema with a presentation marker, active row policies and local origins. It refuses Render and HTTPS production configuration. The services bind to loopback. Keep them off public networks.

## Identity and authorization

- Registration validates the existing username format, display name and 15–128 character password. Argon2 hashes credentials. The sign-up endpoint checks exact origin and limits registration attempts by client address. No reusable demo secret is committed.
- The server resolves active sessions from the existing cookie. Mutations check origin and CSRF. Login throttling, forced initial password changes and logout remain in place.
- An owner is an officer with permission to confirm decisions in their own workspace and manage billing and members. Officers prepare evaluations. Approvers review and confirm. Customer workspaces cannot assign administrator roles. The administrator manages original-team accounts and sees aggregate simulated revenue, recent billing references and sales inquiries.
- There is one membership per account. The server derives the workspace from the authenticated account, sets transaction-local PostgreSQL context and resets it with the connection lease. A caller cannot select a tenant through a header, form field or URL.
- Forced row policies filter projects, templates and template applications. Search and workspace directories join through visible projects. Nested project endpoints also check project ownership before accessing child records. Child tables rely on these application checks and existing scoped queries. Database-level row policies do not cover every table.
- Subscription and payment queries use the authenticated workspace. Only the owner manages purchases, invoices and inquiries. A downgrade pauses member access without removing prior attribution.
- The server checks Business team entitlement and active membership after locking the workspace subscription. The owner can delegate team administration separately from evaluation roles. Managers may invite, edit and deactivate ordinary members. They cannot change their own access, other managers or the owner. Role changes and revocations invalidate the targeted sessions. The owner always occupies a seat. Pending invitations count toward the same cap.
- Subscription locks serialize quota checks and transitions. Payment and invoice uniqueness constraints prevent duplicate fulfillment. Plan and seat changes appear in the subscription history. Failed and cancelled payment attempts are retained as terminal events.
- Invoices are text attachments with server-generated filenames, owner-scoped lookups and no user-provided HTML. API responses use the existing no-store and nosniff middleware.

## Verification and residual risk

Automated tests covered anonymous and non-administrator denial, CSRF, registration disabled by default, foreign resource identifiers, directories, templates, searches, invoices, team limits, role restrictions, cancellation, delayed confirmation and parallel requests. The existing suites also verified evidence, profile and approval handling.

This is scoped verification for a trusted academic demo. Before multi-tenant production, review all resource paths independently, add database policies for additional private tables, introduce identity verification and account recovery, test proxy and cookie configuration, and address audit S01 before accepting untrusted PDF evidence. Avoid real payment data in any field. The simulation has no live merchant credentials or provider webhooks.
