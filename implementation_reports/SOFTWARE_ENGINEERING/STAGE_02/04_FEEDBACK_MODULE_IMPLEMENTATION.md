# 04 · Feedback module implementation

**Customer journey.** Sign in, open Feedback & Support and choose Suggestion, Bug Report, Question, Feature Request or General Feedback. Supply a subject of 3–120 characters and a message of 10–4,000. Select a satisfaction score of 1–5 or leave it blank. Clear rating removes an optional selection. No contact or financial information is required.

[FeedbackForm](../../../frontend/src/support.tsx) trims input, reports errors in a live alert, disables the controls while sending and keeps the draft on an unsuccessful submission. A request UUID ties a retry with unchanged fields to the original database record. Editing the payload starts a new request. Success displays the actual PostgreSQL-generated UUID and offers a fresh form. The draft stays in component memory. Reloading, leaving the page or losing the session can discard it.

**Administrator journey.** The separate Feedback Management page loads ten rows at a time, newest first. Search matches username, reference, subject or message. Apply category and status filters or reset the view. Open a subject for plain-text content, timestamps, workspace, satisfaction and latest reviewer. Save New, Under Review, Resolved or Closed. A stale edit asks the operator to reopen the submission.

**Boundaries.** No customer inbox, public lookup by reference, attachments, automatic email, AI triage or implied response time is provided. A receipt proves stored submission. The Enterprise form still writes to enterprise_inquiries and appears in Revenue & Subscriptions.

[Submitted form](screenshots/form-desktop.png) · [Receipt](screenshots/receipt.png) · [Administrator review](screenshots/review.png) · [Saved status](screenshots/management.png)
