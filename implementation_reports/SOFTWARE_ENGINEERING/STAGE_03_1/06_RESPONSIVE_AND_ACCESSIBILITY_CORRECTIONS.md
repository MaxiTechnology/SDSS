# 06 · Responsive layout and accessibility

## Q3-04 · Reading monetary values

Stage 3 reproduced partially covered leading digits after horizontal scrolling. `frontend/src/matrix.tsx` and `frontend/src/style.css` retain the supplier column, narrow it on phones and align scrolling to complete criterion columns. The container's available width governs how many fit. Headers wrap. Keyboard focus can move the input fully beside the label. Longer text gets an additional wrapped full-value display. No amount is rounded or shortened in storage.

[Production preview tests](logs/finalux.txt) used Chromium at seven CSS widths. Open the paired captures for the large decimal and the settled horizontal position. The [test](../../../frontend/tests/requalification.spec.ts) checks the value, label boundary, focused control, scrollable region, extended text and document overflow.

|Width|Amount|After arrow navigation|
|---:|---|---|
|320|[Price](screenshots/price-320.png)|[Matrix](screenshots/matrix-320.png)|
|375|[Price](screenshots/price-375.png)|[Matrix](screenshots/matrix-375.png)|
|390|[Price](screenshots/price-390.png)|[Matrix](screenshots/matrix-390.png)|
|768|[Price](screenshots/price-768.png)|[Matrix](screenshots/matrix-768.png)|
|1024|[Price](screenshots/price-1024.png)|[Matrix](screenshots/matrix-1024.png)|
|1440|[Price](screenshots/price-1440.png)|[Matrix](screenshots/matrix-1440.png)|
|1920|[Price](screenshots/price-1920.png)|[Matrix](screenshots/matrix-1920.png)|

Tests assess the settled state. While dragging between columns partial cells can pass the edge of the viewport. The Stage 2 guide remains the historical illustration. The current matrix differs visually from that capture. The ranking recapture matched. See [capture comparison](logs/identity.txt).

## Q3-05 · Measured contrast

Chromium computed colors on the earlier and final production previews were evaluated using relative luminance. Thresholds used were 4.5 for ordinary text and 3 for qualifying large text and essential control boundaries. [Original readings](logs/oldcontrast.txt) and [final readings](logs/finalux.txt) give RGB values. Ratios below are relative to 1.

|Sample|Before|After|Result|
|---|---:|---:|---|
|Muted subtitle on #F4F6F9|4.396|5.579|#64748B changed to #53647B|
|Input edge on white|1.233|6.040|Darker boundary|
|Rating control edge on white|1.659|6.040|Darker boundary|
|Keyboard outline on white|1.365|5.169|Solid blue|
|Primary and selected rating|5.169|5.169|Pass|
|Primary hover|6.702|6.702|Pass|
|Error|7.597|7.597|Pass|
|Success|6.812|6.812|Pass|
|Information|13.442|13.442|Pass|

`style.css` and `support.css` retain the existing font and palette. An interim [failure](logs/ux31.txt) exposed a more specific overriding rule. Measurements above use the corrected cascade.

## Q3-06 · Review dialog

`frontend/src/support.tsx` tracks the initiating control, focuses the dialog title on opening, cycles enabled controls with Tab and Shift+Tab, includes scrollable content when relevant and provides an in-dialog focus target while updating. Escape and Close restore focus to the retained opener. If filtering removes the record, search receives focus. The keyboard regression exercises a failed save, recovery and row removal. [Dialog](screenshots/dialog.png) · [narrow management](screenshots/feedback-management-320.png) · [zoom simulation](screenshots/zoom.png) · [help](screenshots/help-320.png).

All three corrections passed the scoped checks. Viewport and CSS zoom simulation cannot establish native browser zoom, screen reader behavior, all operating systems or full WCAG 2.2 AA conformance.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
