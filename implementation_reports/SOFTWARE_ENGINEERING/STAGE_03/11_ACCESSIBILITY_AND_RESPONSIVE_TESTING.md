# 11 · Accessibility and responsiveness

**Functional layouts passed with accessibility and readability defects.** Desktop Chrome emulation used built assets, controlled session/API fixtures and a 900 CSS-pixel viewport height for the new pages. The [wider workflow checks](probes/wide.spec.ts.txt) used 850 px. [Measurements](logs/ux2.txt) · [DOM probe](probes/ux.spec.ts.txt) · [Keyboard reproduction](logs/focus.txt).

| Width | Feedback, Help, Management | Navigation height | Matrix capture |
|---:|---|---:|---|
| 320 | [Form](screenshots/feedback-320.png), [guide](screenshots/help-320.png), [queue](screenshots/feedback-management-320.png) | 334 px | [320](screenshots/matrix-320.png) |
| 375 | All fit | 322 px | [375](screenshots/matrix-375.png) |
| 390 | All fit | 310 px | [390](screenshots/matrix-390.png) |
| 768 | [Form](screenshots/feedback-768.png), [guide](screenshots/help-768.png), [queue](screenshots/feedback-management-768.png) | 562 px sidebar | [768](screenshots/matrix-768.png) |
| 1024 | All fit | 566 px sidebar | [1024](screenshots/matrix-1024.png) |
| 1440 | [Form](screenshots/feedback-1440.png), [guide](screenshots/help-1440.png), [queue](screenshots/feedback-management-1440.png) | 566 px sidebar | [1440](screenshots/matrix-1440.png) |
| 1920 | All fit | 566 px sidebar | [1920](screenshots/matrix-1920.png) |

All 21 new-page observations had one h1, zero document overflow and zero missing label associations in the sampled controls. Both guide images decoded at all widths, with relevant alternative descriptions and enlargement links. The real browser journey regenerated both PNGs byte-identically. The phone sidebar becomes a large wrapping menu. At 320 px, the entire navy area occupies about 410 px before the account header. This is a usability trade-off. The tablet header wraps but remains usable.

## Keyboard and visual checks

- Category → Tab moved to the Subject input with a 3 px translucent outline. Invalid submission announced an alert in markup but left focus on the submit button. No live screen-reader announcement was verified. The [dialog](screenshots/dialog.png) rendered markup literally. Keyboard traversal encountered the document body, select and button. No unrelated page control gained focus while open. After Escape or Close, focus was lost to BODY instead of returning to the invoking row. Confirmed at 320 and 1440 after 300 ms with a 4,000-character message. No modal horizontal overflow.
- Manual screenshot inspection at 375 after one right-arrow scroll shows the sticky supplier column partly covering the Price header and leading digits of 100 and 110. Correct underlying input values had been asserted. This can mislead comparison even when horizontal scrolling and page-fit checks pass.
- A [200% CSS zoom simulation](screenshots/zoom.png) on the 1440 form had no document overflow. This is a limited proxy for zoom. Browser chrome, native zoom, physical devices, OS font scaling, screen readers and other engines remain outside the evidence.
- A computed-style scan for opaque foreground and background colors found muted #64748B on page #F4F6F9 at approximately **4.40:1**, including normal-size subtitle and current breadcrumb text across all three pages. This misses the [WCAG 2.2 criterion 1.4.3](https://www.w3.org/TR/WCAG22/#contrast-minimum) 4.5:1 threshold. The probe skips translucent combinations, disabled text and several non-text states. No axe package was found in the installed frontend tree. This is not a full WCAG certification.

## Harness notes

The [initial run](logs/ux.txt) had 5 passes and 10 failures. Six cases assumed every Tab would leave focus on a dialog descendant, three required scroll movement even when the table fit, and one timed out navigating away after simulated zoom. The rerun recorded focus targets, rejected background controls, tested scrolling only where needed and reset the zoom experiment with a reload. All 15 checks executed successfully. The initial navigation timeout was not isolated to a product cause. The separate focus diagnostic passed as an observation and confirmed a defect. See [register](13_DEFECT_REGISTER_AND_CORRECTIONS.md).

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
