# 06 · UI, accessibility and media

The existing [hash router](../../../frontend/src/main.tsx) adds Help & Getting Started, Feedback & Support and the administrator queue. The desktop sidebar retains collapse, keyboard focus labels and active state. On phones the menu wraps. The added links make the phone menu taller, a trade-off for preserving the established navigation. [Scoped styles](../../../frontend/src/support.css) reuse Inter, navy, blue, card spacing and breakpoint conventions. Filters stack, metrics wrap and native dialogs scroll on short screens.

Labels, required indicators, character guidance, selectable radio buttons, keyboard focus, alerts and status announcements accompany the form. The native review dialog traps focus and supports Escape when idle. Tests cover screen widths 320, 375, 768 and 1440 in Chrome. Screen-reader certification, physical devices and other engines remain independent checks.

## Embedded guide

The two images are real table captures from the seeded office-chair project in the isolated browser journey. Only the table elements were captured. [Matrix](../../../frontend/public/assets/help-matrix.png) is 16,313 bytes and [ranking](../../../frontend/public/assets/help-ranking.png) is 12,589 bytes. Both offer alt text and full-size links. The guide explains the five steps, direction of each criterion, 100% approval, eligibility, AI consent, sensitivity and human responsibility. The two tables demonstrate why Cedar Works outranks the cheapest option.

## Viewport evidence

| Page | Desktop | Tablet | Phone |
|---|---|---|---|
| Feedback | [1440](screenshots/form-1440.png) | [768](screenshots/form-768.png) | [375](screenshots/form-375.png) |
| Administrator queue | [1440](screenshots/queue-1440.png) | [768](screenshots/queue-768.png) | [375](screenshots/queue-375.png) |
| Help | [1440](screenshots/guide-1440.png) | [768](screenshots/guide-768.png) | [375](screenshots/guide-375.png) |

These viewport captures use API fixtures. The [real workflow captures](04_FEEDBACK_MODULE_IMPLEMENTATION.md) use the built UI and isolated PostgreSQL. All identities and suppliers shown are synthetic.
