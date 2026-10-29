# Monthly statements — 2026-10-29

P1 Part A backend is integrated with coordinator corrections. The continuation
changed methods/errors/helper names and was not applied verbatim.

Authenticated GET `/api/statement.pdf?employer_id=&month=YYYY-MM` returns a PDF
with private/no-store, nosniff, no-referrer and safe attachment filename. Bearer
authentication is required. A consistent SQLite read snapshot binds ownership,
active VOID semantics and worker chain head. Calendar work dates determine
opening/period/closing amounts. Persisted integer amounts and negative balances
are preserved; later voids affect regenerated past months.

Coordinator limits: 10000 worker history rows, 500 period rows, 512 KiB HTML,
4 MiB PDF. Limits fail explicitly without truncated totals. One render thread
runs per process. Cancelled/timed-out requests retain that slot until native
work finishes; the 20-second request timeout does not kill the thread. Further
renders return busy meanwhile. PDFs remain in memory and never recreate purged
files. All URL fetching is blocked; names escaped; HTML packaged with the app.

API detail codes: invalid_statement_month/invalid_employer_id (400),
employer_not_found (404), statement_row_limit_exceeded,
statement_history_limit_exceeded, statement_size_limit_exceeded (413),
pdf_renderer_unavailable, pdf_renderer_busy, pdf_renderer_timeout (503).
Authentication retains profile_required (401).

543 backend tests pass, five Windows symlink skips; 19 new statement cases cover
arithmetic, snapshot consistency, escaping, limits, ownership, headers, failure
and cancellation/purge. Native offline Docker rendered both synthetic specimens
under `data/statement-specimens`. Windows has no native PDF preview libraries;
visual Hindi shaping/layout inspection remains Part B. No browser/live speech
checks in this task. Existing TestClient warning remains.

Use `scripts/render_statement_specimens.py --out ...` in the PDF-enabled Docker
runtime with current backend source. Part B owns worker controls, download/share,
visual inspection and physical-phone checks.
