# Monthly balance image — 2026-10-30

P1, selected from Super Doc F6 after keypad fallback and the PDF were implemented.
This delivers a compact PNG summary; the detailed row-by-row statement remains
the Hindi PDF. It does not claim to implement a full multipage PNG statement.

Open an employer ledger, choose a month, then Prepare image summary. The preview
and downloadable 1200 × 1400 PNG contain the employer, month, opening balance,
earned, received (including advances), days worked, closing balance and generation
time in IST. Labels follow the interface language at preparation time. Explicit
Share image appears only when the browser supports sharing the actual PNG file;
download remains available. The UI explains the name/amount disclosure before
sharing. Nothing is automatically sent to an employer or another service.

`GET /api/statement-summary` requires the existing bearer identity and reuses
`Ledger.statement_snapshot`, including ownership, void exclusion, reconciliation,
month validation and the existing 500-period-row/10,000-history limits. Returns
only summary fields, with private/no-store headers. No audio, private IDs, chain
head or raw rows. This read path never creates a proposal or financial write.

Browser canvas renders fixed dictionary text and server amounts, without external
fonts, images, HTML rendering libraries, paid speech or native PDF dependencies.
Unsafe/non-integer amounts and oversized labels fail instead of silently rounding
or truncating financial content. The prepared image shares the PDF's abort,
sequence, session, employer/month matching and object-URL cleanup safeguards.
Changing month, leaving the ledger, deleting a profile or saving a new entry
invalidates the prepared file. Files already downloaded are outside app control.

Validation:

- New backend regression failed before endpoint implementation; then 21 statement
  tests passed. Full backend suite: 739 passed, six Windows skips, existing
  Starlette/httpx deprecation warning.
- Production TypeScript/Vite/PWA build and Python Ruff passed.
- 48 distinct browser cases across desktop and phone emulation passed across two
  runs: English/session safety (32), PNG summary (6), existing PDF flows (10).
  Four PNG cases were repeated between the runs. Sharing uses a browser API double.
- Downloaded actual English/Hindi synthetic PNGs and inspected their content and
  phone layout. Private artifacts: `data/summary-preview/`. No paid calls.

Limits: physical iPhone/Android native-share checks remain unrun. System-font
shaping is browser-dependent; inspected Windows Chrome Hindi output is readable.
Images are personal supporting records, not official or independently verified
proof. This does not resolve the host's missing native WeasyPrint runtime,
deployment, broader real speech acceptance or physical-phone acceptance gates.
