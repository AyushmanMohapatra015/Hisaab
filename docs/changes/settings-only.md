# Settings screen isolation — 2026-10-30

P1 human-requested fix: Settings now contains only its privacy, export, integrity
and deletion controls, plus shared header navigation/language selection. The
recording/review aside, keypad, examples, recording dock and speech-mode notices
are not rendered there. Settings uses a centered single-column layout without
mobile recording-dock padding. Home and employer ledger retain their controls.

Entering Settings stops active recording/playback and invalidates pending capture
permission resolution through the existing cancellation helper. In-progress
recordings are discarded without upload. New replies arriving in Settings are
retained but not played. Recording is guarded against starting while Settings is
active. Pending confirmation is not accepted, deleted or written by navigation;
it remains available when returning, subject to existing backend expiry.

Verification: TypeScript/production build/PWA generation pass. 16 focused
desktop/phone browser cases pass for Settings-only display, pending review return,
microphone release, session privacy and fixed clarification coverage. Two further
cases pass for a delayed reply arriving in Settings: no autoplay, retained review
on return. Actual mock app screenshots captured at 393/1440px; phone inspected.
No new live speech calls, changes to backend/financial logic, .env edits or commits.

Current integrated mock app: http://127.0.0.1:8018/app/. Refresh to load new assets.

Follow-up: human described the old panel again without confirming the address.
Found the historical 5184 preview still had stale copied source; synchronized its
worker files from the integrated frontend. Fresh browser checks at both 8018/app/
and 5184/ confirm zero assistant/dock nodes in Settings and a valid JSON export.
Already-loaded browser documents require refresh to load current code.

Settings export now explicitly names JSON in both languages and directs readable
PDF requests to the employer statement controls. Data/filename remain unchanged;
this is a structured record export, not a claim of an implemented import/restore
feature or an archive containing all audio files.

Human also asked about a sound-reactive microphone animation. Recommendation is
a restrained actual-volume halo/bars during recording only, with reduced-motion
support and complete lifecycle cleanup. Existing recording code already computes
RMS from AnalyserNode. This follow-up did not implement that proposed animation.
Sources: https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode/getByteTimeDomainData
and https://www.nngroup.com/articles/animation-purpose-ux/ .
