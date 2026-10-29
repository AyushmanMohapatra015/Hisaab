# Statement worker flow — 2026-10-29

Reviewed and integrated `Agent1/Statements/Response_Agent1_partB_2splits.txt`.
Employer ledger now offers a month selector, authenticated PDF preparation,
download and supported file sharing. Empty-month guidance and bounded backend
error templates are deterministic Hindi strings. Share uses a separate user tap;
cancel is silent and unsupported sharing retains Download.

Requests bind profile, employer, month and sequence. Month/navigation/session
changes abort requests, invalidate results and revoke object URLs. Saved financial
changes invalidate prepared statements. Coordinator corrections invalidate before
awaiting refresh/audio, reject stale share errors and duplicate Share taps, and
check current session before sharing/downloading. PDF type is matched exactly;
signature and 4 MiB limit are checked before creating a Blob URL. No recipient is
selected automatically and no API/media cache route was added.

Initial browser run found an inconsistency between proposed error mapping and its
HTML-rejection assertion. Fixed invalid PDF errors to use the generic generation
failure template. Final TypeScript/Vite/PWA build passes; 22 actual-app browser
checks pass on desktop and Pixel 5 emulation, including ten statement checks,
existing session/privacy cases and ledger/void/export/delete. Statement response
bodies and Web Share are mocked in these browser tests: they establish frontend
behavior, not native browser PDF quality or physical Android sharing. The phone
statement-ready screenshot was inspected; no horizontal overflow.

All 19 focused backend statement tests pass; earlier full backend baseline is
543 passing with five Windows symlink skips. The full backend suite was not
rerun for this frontend/specimen change. Native offline Docker renders all three
synthetic specimens. Added independent deployment verification output in
`data/statement-specimens/verification.json`: WeasyPrint 69.0, resolved font
Noto Sans Devanagari, 1/3/1 pages for negative/multipage/empty-month fixtures,
respectively, plus byte counts, artifact hashes and expected closing balances.
These observations do not certify glyph shaping or visual PDF layout. Visual PDF
review and physical Android share/download remain human checks. No live speech
calls, spending or public deployment occurred.
