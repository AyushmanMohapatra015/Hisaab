# Synthetic statement visual review — 2026-10-30

P0 acceptance support: coordinator rendered actual saved PDFs rather than
inspecting only HTML or page counts. Used pypdfium2 5.14.0 and Pillow 13.0.0,
installed under ignored data/pdf-review-tools/ only; application dependencies and
lockfiles unchanged. No source PDFs or historical verification records overwritten.

## Original PDF inspection

Checked original hashes against data/statement-specimens/verification.json and
rendered all five pages: conjunct_negative 1, multipage 3, empty_month 1.
Evidence: data/statement-specimens/visual-review/render-evidence.json and PNGs.
Observed legible Devanagari, conjunct/nukta names, rupee/negative signs, wrapped
long metadata, repeated table headers, page numbers and no visibly clipped rows.
This is coordinator visual inspection, not a worker language study or phone check.

Found an arithmetic defect in the synthetic multipage fixture: half-day rows at
INR 525 were represented by rounded INR 263/788. Changed only specimen generation
to even rate 526 and exact INR 263/789. Production ledger arithmetic was not
changed. Added a regression verifying every specimen WORK row satisfies exact
days-times-rate earnings and the multipage closing balance is 16894.
The new test failed before the fix and passes afterwards; all 20 statement tests
pass. Ruff passes; existing Starlette TestClient warning remains.

## Corrected artifacts and remaining gate

Corrected source: 44 days, earned 23144, received 7350, opening 1100, closing 16894.
Generated fresh HTML and PDF files under
data/statement-specimens/corrected-20261030/. These PDFs are explicitly rendered
with local Chromium, offline, not with production WeasyPrint. All three files
have 1/3/1 pages; exact renderer/version and hashes are in renderer.json and
pdf-evidence.json. Inspected corrected multipage first/last pages: expected totals,
headers/footers and intact final table rows.

Production WeasyPrint/Pango regeneration of the corrected fixture remains pending:
host renderer and Docker executable currently unavailable. Earlier WeasyPrint
visual evidence applies to historical PDFs, including the now-invalid rounded
fixture, so it must not be reported as a fully passed corrected release matrix.
Do not switch the production PDF engine to Chromium implicitly.

## Laptop and phone readiness

Created docs/LAPTOP_ACCEPTANCE.md with exact English UI steps. Human has an iPhone,
not an Android available. Laptop can test the complete app; real live recording
still needs runtime readiness and an explicit capped provider allowance. iPhone
Safari and target Android Chrome acceptance remain separate and unrun. No tunnel,
cloud account, paid speech call, .env modification, commit or deployment occurred.

Offline checker confirms key presence, mock=true, budget=0 and a valid existing
4.473-second WAV. Key value was not printed. No new listening/cost/accuracy result
was invented and prior private evidence remains unchanged.
