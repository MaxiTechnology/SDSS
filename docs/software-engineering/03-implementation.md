# Implementation

| Browser route | Responsibilities | Access |
|---|---|---|
| `#/help` | GettingStarted renders the five-step workflow and two enlargeable PNGs. | Signed-in users |
| `#/feedback` | FeedbackForm collects plain text, validation, optional rating, retry and receipt. | Signed-in users on every plan |
| `#/feedback-management` | FeedbackManagement and ReviewDialog display totals, search, filters, pages, details and status changes. | System administrators |
| `#/pricing` | Request Enterprise Plan keeps its own business contact and requirements form. | Eligible workspace owners |

[Support components](../../frontend/src/support.tsx) use existing navigation, [CSS tokens](../../frontend/src/support.css) and the [API helper](../../frontend/src/api.ts). The [feedback router](../../backend/feedback.py) uses parameterized values and server-derived identity. [Migration 019](../../backend/migrations/019_feedback.sql) introduces the storage boundary. No new runtime package or external service is required.

## Worked example

![Synthetic chair quotes with prices and quality](../../frontend/public/assets/help-matrix.png)

Cedar Works costs $110 and scores 95 for quality. Elm Design costs $105 and scores 80. The example uses equal importance for cost and quality. The lower price alone does not determine the winner.

![TOPSIS ordering of the same three synthetic offers](../../frontend/public/assets/help-ranking.png)

Cedar Works ranks first at 0.849587. The score is a relative measure for this set of alternatives. Revisit the ranking after changing inputs. These examples come from a synthetic database created by the test runner.
