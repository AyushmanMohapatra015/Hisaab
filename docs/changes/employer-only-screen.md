# Employer-only screen — 2026-10-30

P1 fix requested by the human after Settings isolation exposed the same unwanted
recording panel on employer pages. Home alone renders the recording assistant,
phrase example and microphone dock. Employer pages use a centered single-column
layout with their balance, entries and monthly exports; no blank assistant column
or mobile microphone clearance remains.

Removal is still an explicit financial action. Only a pending VOID review from an
entry removal is shown inline, bound to the employer that requested it. Other
conversation details remain on Home. The same review element/handlers are reused;
no backend gates are bypassed. Opening the ledger cancels capture, late microphone
permission and playback. Automatic recording is guarded to Home only; hidden
general replies cannot play from employer pages. A requested removal read-back
can play for its matching employer.

The active microphone regression failed first (one live track remained), then
the fix was implemented. Browser regressions cover active/late permission cleanup,
employer-only content, inline exact removal confirmation, session safety and PDF/
PNG exports. Build/PWA passed; the initial integrated run passed 62 desktop/phone
cases. Six focused cases passed again after the final employer-binding safeguard
(repeated cases, not six additional distinct cases).

Actual synthetic desktop employer and phone removal-review screenshots were
inspected under ignored `data/ui-review/`. Native phone behavior remains untested.
No paid calls, backend changes, automatic commits or bottom-space additions.

Current human checklist and the unimplemented bottom-space review proposal are
in docs/REMAINING_HUMAN_TASKS.md.
