# Hisaab status — 2026-10-31

2026-11-02 P2: Conservative visual polish: consistent solid empty-state surface,
quieter onboarding border, readable eyebrow labels and coherent employer-row
hover. Landing example now labels its employer as fictional and uses “Show
confirmed state” to distinguish the illustration from a real ledger save.
Frontend/PWA build and 28 desktop/phone-sized landing/English browser cases pass.
Updated mock preview runs localhost-only on 8029, budget zero; no paid calls.
Changes are cosmetic/copy only; no financial or API behavior changed.

2026-11-02: Prepared the Thursday local interview demo handoff in
docs/THURSDAY_LOCAL_DEMO_HANDOFF.md. Two isolated localhost Docker Compose
setups provide mock rehearsal and capped live speech. Owner authorized 20
additional Gnani HTTP attempts including retries, on top of 6 already used:
cumulative cap 26. Live service mounts the existing usage.db and uses a new
fictional ledger. No provider calls made during preparation. Preflight verifies
the usage counter, secret presence and safety configuration without showing the
secret. Actual Thursday live, device/audio and provider behavior remain human
checks; no deployment required for laptop screen share. Focused backend tests
31 passed; practice Docker image built, localhost health returned mock=true and
budget=0, and the container was stopped. Live provider flow was not started.

2026-11-02: Created docs/HISAAB_MASTER_HANDOFF.md as the durable product, source,
workflow, operations, evidence and limitations map. Local private handoff copies
and source/history backup package are under ignored data/handoff-20261102/.
Runtime ledgers, media, tokens and secrets require a separate private backup;
source packaging does not capture them. No application behavior changed.

2026-11-02: Added Prepare-Deployment.cmd and scripts/prepare_deployment.py for
one-command local tests/lint/offline smoke/frontend build. Human steps condensed
in docs/DEPLOYMENT_QUICKSTART.md. No cloud resources or live calls created;
billing, media publication rights, cloud persistence and phone checks remain.

2026-11-02: Private-repo release audit: verified Gitleaks scan of 47 commits found no leaks; wider 535-blob scan classified earlier test-key hits as test assignments. OSV Python audit: 62 distributions, zero known vulnerabilities. npm: 10 PWA build-chain findings, zero production findings; PR #5 does not fix them. All eight Dependabot PRs reviewed, none merged. Dependabot alerts enabled (3 build-chain alerts); private-plan secret scanning unavailable. Media rights and public-release controls remain gates. See PUBLIC_RELEASE_REVIEW.md.

2026-10-31: Owner delegated license choice. Added MIT for project code and
project-authored documentation using the configured GitHub account name;
landing image/video are excluded pending their own reuse terms. Public-release
security gates still apply. Repository visibility is unchanged.

2026-10-31: Public-repository cleanup prepared locally; raw agent uploads untracked
with local copies retained, ignore rules/security policy/Dependabot and read-only
CI permissions added. Publication NOT cleared: dependency alerts, Python audit
network failure and historical-secret classification remain. See PUBLIC_RELEASE_REVIEW.md.

2026-10-31: Investigated failed GitHub run 41195060806 for pushed f1fa6af: frontend
passed; backend had one timing-sensitive test failure (752 passed). Complete ledger
response equality compared freshly signed audio URLs across a second boundary.
Fixed by freezing only that test's media clock; full equality retained, no app
change. Local full backend now 747 passed/six skips/one warning; Ruff, offline
smoke and diff checks pass. Focused 31 tests also pass with workspace --basetemp.
Fix is local pending user follow-up commit/push; remote CI is not yet rerun.
See docs/changes/github-ci-clock-fix.md. No paid calls or history rewrite.

2026-10-31: Pre-commit backend run reproduced Windows Temp permission failure
(pytest-of-ayush, WinError 5), not HTTP 404. Earlier suggested Git-check command
omitted the already documented workspace --basetemp workaround. Full rerun with
a fresh ignored data/pytest-backend-precommit-20261031b directory: 747 passed,
six skipped, one Starlette deprecation warning, no errors (49.66s). No application
fix or system permission change required. Use README's explicit workspace temp
flag for subsequent pytest checks, including focused deployment checks.

2026-10-31: Cleanup audit confirms all three phone-named containers exited with
restart=no; no listeners on 8443/8041/8026. Retired only ca.key/server.key in the
checked local phone-test directory. No data volumes removed; no Windows trust or
firewall changes existed. iPhone profile removal is still human-only if installed.
Owner has no other speakers: prepared eight-case solo collection plan, pending
recordings/consent/reference review. No live calls or accuracy claims. Single-
speaker validation will not be reported as the independent worker study. See
docs/SOLO_SPEECH_ACCEPTANCE.md.

2026-10-31: Owner deferred physical-phone testing until normal HTTPS deployment,
choosing to avoid local CA trust. Both hotspot HTTPS/certificate containers stopped;
phone profile removal remains a human check if installed. Local practice rehearsal
passed on a fresh synthetic profile: zero entries before final/rejected draft,
two after explicit save, INR 300 remaining and real native PDF downloaded. Three
screenshots/result JSON/PDF captured under ignored data/demo-rehearsal-20261031/.
No paid calls, public deployment, film or submission. Demo rehearsal/filming gates:
docs/DEMO_REHEARSAL.md. Broader consented speech and real-user acceptance remain.

2026-10-31: Human switched to personal hotspot and authorized safe phone setup.
Temporary HTTPS mock service prepared at 172.20.10.3:8443, new synthetic volume;
public CA certificate only served on 8041. Bound specifically to hotspot IP, no
firewall/profile/global-trust changes, no public tunnel or paid calls. CA/private
files stay ignored; CA key never mounted into app or certificate download server.
External TLS chain/IP verification, app and zero-budget health pass locally.
Manual iPhone certificate trust/reachability and all physical-phone acceptance
remain pending. Stop services and remove phone test profile after testing.
Instructions/cleanup: docs/PHONE_HOTSPOT_REVIEW.md.

2026-10-31: Local phone HTTPS preparation paused before exposure after human
identified university Wi-Fi. Inspection only: no LAN listener, firewall change,
certificate installation or public tunnel created. Keep existing review app
localhost-only. Continue device setup on a personal hotspot/trusted home network
after the human switches; do not mark university Wi-Fi Private to bypass controls.

2026-10-31: Human reports "all works" after the requested laptop visual acceptance
checklist. Record laptop visual review as human-reported pass; no individual
screenshots or per-check observations supplied. This does not establish physical
phone, screen-reader, broader speech or real-user acceptance. Next: actual iPhone
Safari testing; deployment remains deferred and no new paid calls authorized.

2026-10-31: Owner chose acceptance first; RAG deferred. P1 Settings keyboard
review corrected after a failing regression: focus Cancel on open, describe the
warning, Escape/Cancel restore opener focus and navigation clears stale review.
Submitted purge remains uncancellable. Build/PWA and 40 desktop/phone-sized browser
cases pass; local 8025 service updated with existing volume/code. Human phone,
screen-reader/zoom, broader speech and usability checks remain pending. No paid
calls/deployment. Details: docs/changes/settings-keyboard-acceptance.md.

2026-10-31: P1 practice onboarding follow-up after human reported generic failure
at port 8025. Exact documented code already accepted in fresh Chrome; original
human failure cause remains unconfirmed. Trim pasted outer whitespace and show a
fixed bilingual rejection message for profile HTTP 403; other errors remain
generic and server authentication is unchanged. Clear previous error on retry.
22 desktop/phone browser regressions pass, build/PWA pass. Rebuilt review image,
retained the same data volume and verified real 403 -> 201 -> Home in fresh desktop
and phone-sized Chrome. Old container stopped for rollback; no paid calls.

2026-10-31: Owner deferred deployment until the end. P1 local recovery drill
passed on the isolated synthetic practice volume: full stopped-volume snapshot,
15 matching restored file hashes, both SQLite integrity checks OK, nonzero
artificial usage marker preserved, matching owned exports, same-profile access,
INR 300 balance, original WAV playback and native PDF after restore. Corrupted
archive and populated restore target rejected. No real accounting reset or paid
calls. Original practice server restored; temporary recovery server stopped.
Acceptance runbook now covers exact laptop steps, physical-phone evidence,
consented usability and speech gates. No human results invented. Details:
docs/changes/local-recovery-drill.md, docs/BACKUP_RECOVERY.md and
docs/ACCEPTANCE_RUNBOOK.md. Human device/speech/usability checks remain pending;
cloud deployment stays deferred, not blocked on deciding credits now.

2026-10-31: P1 Render practice preparation and local native PDF validation
completed. Blueprint and fail-closed launcher prepared; 31 focused tests and
Ruff pass. Fresh hisaab:phone-review image built successfully, with no source
bind mounts needed. Runs as UID 10001; mock=true, live allowance=0. Synthetic
IDENTITY then FINAL confirmations precede writes; actual Chrome PDF download
passes. The same profile retains INR 300 after a full container restart with a
named persistent volume. Three native specimens/five pages regenerated and
inspected. Human PDF approval and actual phone sharing remain pending.
Review app: http://127.0.0.1:8025/app/ (laptop only). No cloud resources, paid
speech calls, commits or pushes. Human does not have the Render promotional terms;
eligibility, expiry and overage remain unresolved before any paid deployment.
Details: docs/changes/render-and-native-pdf-readiness.md and
docs/RENDER_DEPLOYMENT.md.

2026-10-30: External Home UI review audited and integrated. FINAL names the full
save scope; acknowledgement stages remain separate. Numbered bilingual operation
previews emphasize amounts; pending panels neutral, practice balances labelled,
dates readable without changing storage, generated read-back labels explicit.
Practice examples disabled while a draft awaits confirmation. 76 distinct browser
cases pass; 16 relevant cases passed again after final copy/type refinements.
Build/PWA, bilingual 320/390/768/1440px layout checks and selected colour-pair checks
pass. No backend edits, paid calls or proposed Recent activity feature. Complete
H1–H15 disposition and remaining human gates:
docs/changes/external-ui-review-integration.md.

2026-10-30: P1 action-icon/export polish completed after announced scope. Original
SVGs unify download/share/playback/retry/PDF/image actions, with restrained hover,
keyboard and press feedback; reduced motion disables movement. PDF/PNG preparation
indicators now describe the actual requested format. Responsive export alignment
and keyboard focus visibility refined. Build/PWA and 62 browser cases pass;
keyboard/reduced-motion and 320/390/768/1440px checks pass. No bottom-space feature,
backend/landing changes or paid calls. Details: docs/changes/action-icon-polish.md.

2026-10-30: P1 employer-only screen implemented: no recording assistant/dock or
phrase details, centered single column. Removal review stays inline for the
requesting employer and still requires explicit confirmation. Entering releases
active/late-permission capture; automatic recording remains Home-only. Build/PWA
and 62 distinct desktop/phone cases pass; six final binding/cleanup cases also
passed on focused rerun. Details recorded in
docs/changes/employer-only-screen.md. No bottom-space feature added: awaiting
human choice after review. Current outstanding human tasks (supersedes older
pending lists): docs/REMAINING_HUMAN_TASKS.md.

2026-10-30: P1 actual-app UI coherence pass integrated at human request. Compact
notices, clearer balance hierarchy, entries before exports, grouped Settings and
original SVG icons with restrained, reduced-motion-safe interaction feedback.
Large negative balances and long employer names checked at narrow widths.
Build/PWA pass; 70 distinct desktop/phone cases verified across the final broad
run and focused corrected-selector rerun. English/Hindi 320/390/768/1440px layout
checks pass. No backend/landing changes or paid calls. Human phone/usability checks
remain. Details/references: docs/changes/worker-ui-coherence.md.

2026-10-30: P1 Super Doc F6 compact monthly PNG summary implemented (full detail
remains PDF). Owned server-calculated monthly figures, English/Hindi labels,
preview/download and explicit browser file sharing; existing session/month race
guards reused. Full backend 739 passed/six Windows skips; 48 distinct desktop/phone
browser cases passed across two runs; build/PWA/Ruff pass. Actual synthetic Hindi
and English PNGs inspected. No paid calls. Physical-phone share, native production
PDF runtime, broader speech/user acceptance and deployment remain. Details and
scope limits: docs/changes/monthly-summary-image.md.

2026-10-30: P1 measured microphone halo and bilingual voice example implemented.
Halo uses existing RMS analyser readings, resets on recording stop/cancel and
stays static for reduced motion. Added expandable original Hindi phrase with
English meaning; Settings remains isolated. Build/PWA pass; 32 desktop/phone
browser cases pass, plus focused rerun with actual rendered scale assertions.
Synthetic microphone doubles only; no paid calls or physical-device claim.
Both integrated 8018 and historical 5184 preview updated. Details:
docs/changes/microphone-feedback.md.

2026-10-30: Settings follow-up: synchronized stale 5184 prototype from current
worker source; verified both 8018/app/ and 5184/ show no recording panel/dock in
Settings and still export valid JSON. Label now explicitly names JSON export and
points readers to employer PDF statements. No financial/export-format changes.
Sound-reactive microphone feedback assessed as useful; not yet implemented.

2026-10-30: P1 Settings isolation fixed at human request. Recording/review panel,
examples and dock no longer render on Settings; centered single-column layout.
Entering Settings releases microphone/stops playback; late replies stay silent
and pending reviews survive return. Build passes, 18 focused desktop/phone browser
cases pass across two runs. Phone screenshot inspected. No paid calls or backend
changes. Details: docs/changes/settings-only.md.

2026-10-30: P0 actual live laptop flow completed with human-authorized four
additional attempts. Usage 2 -> 6, cap exhausted without reset. One 8.94-second
recording committed 1 day at INR 500 plus INR 200 received, remaining INR 300.
Human reports clear replies and correct details. New cost and client latency
unreported; broader speech/physical-phone acceptance remain. Live server at 8021
has a 15-minute lifetime and no automatic voice confirmation; mock 8018 remains
separate. Evidence in docs/api-findings.md and private laptop-flow-review JSON.
Evon assessment prepared in docs/EVON_ASSESSMENT.md; model remains disabled.
Current official challenge page confirms engagement shortlist plus individual
interview/skills/role-fit offers, not project quality alone.

2026-10-30: P0 laptop conversion runtime prepared. Local bundled FFmpeg available
through scripts/run_local_mock.py, which forces mock=1/live budget=0. Actual
production converter passes browser-generated WebM/MP4 and saved OGG checks;
sources preserved. Ten converter/launcher tests, Ruff and frontend build pass.
Mock explanation now explicitly says beep audio replaces spoken replies. Server
refreshed at localhost:8018. No real speech calls or new allowance. Human laptop
microphone/listening checks and capped live session remain. Evidence/runtime
instructions: docs/changes/local-audio-runtime.md.

2026-10-30: P0 statement visual review and laptop acceptance preparation complete.
Rendered/inspected all five historical synthetic PDF pages; found rounded half-day
earnings in the multipage fixture. Corrected fixture only, added a failing-first
exact arithmetic regression; 20 statement tests pass. Fresh corrected Chromium
review PDFs generated separately. Production WeasyPrint regeneration remains
pending because host/native Docker runtime is unavailable. Human has iPhone;
Android target check remains unrun. Laptop can test full flows; guide:
docs/LAPTOP_ACCEPTANCE.md. No live calls or new human passes. Full evidence/limits:
docs/changes/statement-visual-review.md.

2026-10-30: P1 worker redesign and bilingual interface integrated into /app/.
English default, remembered Hindi option; fixed English clarifications, warning
reasons and exact removal review. Additive response metadata preserves all
financial confirmation gates. Backend: 735 passed, six Windows skips. Browser:
64 cases pass plus two clarification-coverage cases pass. Build/PWA/Ruff pass.
Integrated mock app refreshed at localhost:8018; landing now opens the new ledger.
Physical phone/PDF/live-speech acceptance remain. No live calls or .env changes.
Details and credits: docs/changes/worker-bilingual-integration.md. Earlier preview
limitations on current warnings/voids are resolved; unknown future messages retain
an explicit untranslated fallback. Speech and downloaded statements remain Hindi.

2026-10-30: Human requested English as the initial interface language. Updated
isolated worker preview to default to English without a saved choice, while an
explicit Hindi preference remains remembered. Fresh-visitor/reload checks pass.

2026-10-30: P1 Hindi/English switch implemented in the isolated worker redesign
at localhost:5184. Complete typed UI dictionary, persistent selection, shared
keypad labels and English structured review/balance summaries. Original Hindi
available; speech/PDF remain Hindi. Build passes; 21 language/state/layout browser
assertions and three focused amount assertions pass. Unmapped messages and full
structured void translation remain explicit limits. Production /app/ unchanged.
Details: docs/design/WORKER_ENGLISH_PREVIEW.md. No live speech calls.

2026-10-30: P1 worker interface redesign prepared in an isolated review preview
after human reported the /app/ interface needs a substantial visual improvement.
Warm ivory/charcoal/terracotta workspace, balance breakdowns, redesigned screen
presentation, phone recording dock and review scroll. View localhost:5184.
Build passes; 10 initial and 13 subsequent browser assertions pass. Screenshots
cover seven screen types. Production worker and landing source unchanged during
this preview task. Human visual review needed before replacement; no live calls.
Details and limits: docs/design/WORKER_INTERFACE_PREVIEW.md.

2026-10-30: P1 reviewed notebook landing integrated into production frontend.
Existing /app/ worker logic and PWA boundaries retained; obsolete landing modules
removed and media copies included. Build passes. 56 distinct desktop/phone browser
cases pass (54 initially; two corrected test-label cases pass on focused rerun).
Integrated screenshot/navigation checks pass; mock local app at localhost:8018.
No paid/live speech calls, .env changes or deployment. Video watermark/corner
deformation and physical-device validation remain. Details and restart commands:
docs/changes/landing-integration.md.

2026-10-30: P1 isolated landing preview design polish complete. Researched visual
hierarchy, concise content, motion and poster performance; corrected font fallback,
headline composition, redundant money labels, example status and sharing copy.
Optimized poster to 12,390-byte WebP while preserving supplied originals. Build
and TypeScript pass; 30 new browser assertions pass at six widths; desktop/phone
screenshots inspected. Research, judgments and remaining limits:
docs/design/motionsites/05_PREVIEW_DESIGN_AUDIT.md. Preview localhost:5183;
production landing and worker remain unchanged pending visual review.

2026-10-30: P1 Agent 1 landing responses reviewed and assembled as an isolated
preview under data/landing-reference/preview-agent1/. Fixed narrow-screen motion,
header/artwork sizing, seek watchdog, offscreen pause and skip target. TypeScript
and Vite build pass with existing frontend dependencies; 36 local browser
assertions pass. Desktop/phone screenshots inspected. View localhost:5183.
Human visual review remains before production integration. Worker and existing
landing source unchanged. Review, attribution and limits:
docs/changes/landing-preview-review.md. No live API calls or billing changes.

2026-10-30: P1 landing preview handoff ready. Human accepted moving on with
gemini_generated_video_933a914b.mp4 after review: 1280x720, 10.005 s,
1,675,225 bytes, visible watermark and corner deformation. Accepted for preview,
not claimed as polished final animation. Refreshed 03_BUILD_PROMPT.md with exact
asset mapping, terracotta notebook identity, charcoal hero/ivory lower sections
and worker-route isolation. Next human step: generate AI Studio preview and return
source ZIP under data/landing-reference/exports/. No frontend source changes.

2026-10-30: P1 landing asset preparation: reviewed human-supplied
data/landing-reference/assets/hisaab-hero-v2.png and generated a matching turned
notebook view using built-in image_gen, saved as hisaab-hero-side-v1.png beside it.
Original preserved; prompt saved alongside. Visual inspection only; animation
continuity, output framing and mobile poster presentation remain to be checked.
No worker UI changes, provider speech calls or deployment in this asset task.

2026-10-30: Speech Acceptance Part B completed and integrated locally from the
interrupted Agent 1 response; no follow-up required. Offline report CLI binds human
reviews to report/audio hashes and separates pending, failed, physical-device,
identity and cost evidence. Coordinator corrected false-pass cases and completed
missing tests/docs. Part B: 38 passed. Combined A/B: 65 passed, 1 Windows symlink
skip. Full backend: 734 passed, 6 Windows symlink skips; existing Starlette
warning remains. Ruff, formatting, CLI help and whitespace checks pass. No live
provider requests, additional spending, worker-flow changes or fabricated reviews.
Usage/checklist: docs/speech-human-review.md. Credits/limits:
docs/changes/speech-acceptance-part-b.md. Remaining human work: broader consented
speech collection, physical Android app flow, Hindi PDF review and TTS cost.
Earlier queued/packet notes below describe historical handoffs, now superseded.

2026-10-30: Prepared refreshed Agent 1 Speech Acceptance B web packet: three
SPEECH_B_*.md files in Agent1/SpeechAcceptance/PartB (11 exact source files).
Send all three together; Part B implementation is not yet received or integrated.
Scope: offline hash-bound human-review manifests/reports, physical Android checklist
and collection matrix; no live calls or private recordings supplied. Response target:
Responses_Agent1/SPEECH_ACCEPTANCE_PART_B_RESPONSE.txt.
Researched frontend character alternatives; recommendation is original pocket wage
notebook (subtle character or faceless object), with sculptural slip as alternative.
This is design judgment awaiting user concept review, not a measured usability
result. Research and sources: docs/design/motionsites/04_CHARACTER_RESEARCH.md.
No assets generated, prompts overwritten, app changes or speech calls in this task.

2026-10-30: Speech Acceptance Part A corrected and integrated. New bounded
scripts/check_live_speech.py defaults offline, requires explicit per-run/total live
caps, restricts provider origin, claims run folders exclusively, preserves originals,
and diagnoses WAV sentinels vs truncation. Added cancellation/failure/collision
regressions. Focused: 27 passed, 1 Windows symlink skip. Full backend: 696 passed,
6 Windows symlink skips; Ruff, formatting and whitespace checks pass. Offline CLI
plans and saved real WAV inspection pass (7680 ms), with .env and real usage.db
unchanged. No paid provider calls or new live allowance. Human TTS clarity feedback
is recorded; TTS cost, broader speech corpus and physical-phone app checks remain.
Agent 1 credited in docs/changes/speech-acceptance-part-a.md. Part B needs a refreshed
source packet before being sent; old snapshot is no longer authoritative.

2026-10-30: Reviewed SPEECH_ACCEPTANCE_PART_A_RESPONSE.txt. Proposal includes
complete script/test blocks but script fails static parsing (live_root_ base typo).
Endpoint allowlist, WAV truncation classification, path/collision protection and
failure reporting require corrections. Not integrated or executed. Review:
docs/agents/SPEECH_ACCEPTANCE_PART_A_REVIEW.md. Keep Part B queued for refreshed
integrated source. No provider requests during review.

2026-10-30: Human listened to first generated Hindi balance response and reports
it was good and clear. This records one listener's feedback, not broad pronunciation
acceptance or physical Android playback. TTS charge is still unreported.
Landing redesign remains design preparation: MotionSites Mainframe public prompt
chosen as working reference, with original proposed paper-ledger companion.
Workflow, asset prompts and adapted builder prompt: docs/design/motionsites/.
No frontend replacement, generated assets, external account actions or deployment.
Next human steps: review subject, generate front image then matching side image,
create video in own tool account and return assets/preview export for local review.

2026-10-30: First TTS compatibility check succeeded in one HTTP attempt using the
production client and fixed synthetic balance template. Requested v3.0/Shivani;
response is audio, model identity not independently verified. Local WAV header
normalization produced a 7.68 s listening copy; original preserved. Human Hindi
pronunciation/playback review and TTS cost remain pending. Total provider attempts
2 (one STT, one TTS), no retries. Agent 1 web packet prepared for reusable bounded
speech acceptance tooling, Part A now / offline human-review report Part B queued.

2026-10-30 P0 live-query fix complete: human reference and saved provider wording
now resolve to QUERY_BALANCE for the correct owned employer. Bounded query cues
support singular/plural money wording; employer-free queries still clarify.
Twelve new regressions include API balances, cross-profile isolation and no ledger
writes. Full backend: 669 passed, 5 Windows symlink skips; Ruff and whitespace
checks pass. Original live checkpoint retained; post-fix replay was offline.
Human reports INR 0.04 cost for the first request. No further API attempts or TTS.
Next: independently authorized TTS pronunciation check, then broader human speech
and physical Android validation. This milestone does not establish general accuracy.


2026-10-30: First real phone STT check completed under an explicit one-attempt
allowance. One HTTP attempt succeeded; Prisma v2.5 response identity verified,
887 ms client STT latency on 4.473 s audio. Speech preserved the balance-query
meaning, but the parser returns UNKNOWN for the human and provider phrasings.
Next P0 fix: balance-query wording coverage with offline regressions. No ledger
writes or TTS calls. Credit deduction and physical-phone app flow remain human
checks. Evidence and limits: docs/api-findings.md; private artifacts data/live-check/.
Earlier no-live-call notes below describe historical milestones.


2026-10-30: Numeric keypad fallback is complete, including backend Part A and
worker UI. Typed values retain separate audited provenance and still require all
applicable warnings plus final confirmation. Full backend: **657 passed, 5 skipped**;
**40 desktop/phone browser checks passed**, production build, Ruff and whitespace
checks passed. Phone screenshot inspected; physical Android/Hindi review remains.
See docs/changes/keypad-fallback.md. No further keypad agent response is needed.
No live provider calls, spending or deployment occurred.

2026-10-29: received the Part 2 correction response. It contains two implementation
versions. Integrated the later policy and stage adapters with coordinator fixes,
strict settings and additional regressions. G3 plausibility and G6 duplicates
now require separate acknowledgements before the final full-entry confirmation.
See `docs/changes/staged-warnings.md` for scope and verification.
Live speech/Evon readiness and human prerequisites are recorded in
`docs/gnani-live-readiness.md`. No live calls or Evon deployment occurred.

Warning-policy settings now validate before numeric coercion and construct the
pure GatePolicy; 58 new settings cases pass. The ledger/API adapters consume this
policy. Statement Parts A and B are integrated; physical-device and PDF visual
checks remain. See `docs/changes/statements-part-b.md` and `docs/changes/gate-settings.md` for the
earlier configuration-only milestone.

**Current milestone: runnable offline vertical slice with integrated animated landing page and separate worker app. The complete challenge submission and all P0 acceptance criteria are not yet done.**

2026-10-29: P0 conversion lifecycle now kills/reaps ffmpeg on cancellation as
well as timeout, removes failed partial outputs and rejects in-place conversion.
Eight focused process-double tests pass. See `docs/changes/conversion-lifecycle.md`.
Agent 1 statement Part A and its continuation have been reviewed and integrated
with coordinator fixes. See `docs/changes/statements-part-a.md`. Hindi visual
layout inspection remains pending; native PDF generation succeeds in Docker.

## Implemented

- P0.1: Python/React scaffolds, environment example, Git ignores, working agreement, offline checks in CI, Docker/Compose with persistent data, ffmpeg and PDF system libraries.
- P0.2: Gnani REST clients, 15-second request timeout, at most two retries, persistent HTTP-attempt budget, circuit breaker, strict mocks, per-profile TTS cache. Live values remain unverified.
- P0.3: Browser recording, 25-second limit, silence auto-stop, WAV conversion/validation, saved originals and SHA256. Host ffmpeg is missing; Docker supplies it.
- P0.4/5: Hindi normalization, strict 0–99 lookup and compound/fraction number parser, Hindi number rendering, conservative intent/field parsing, missing-field and ambiguity handling, read-back templates. Full Hinglish/English-number coverage and all safety gates are not complete.
- Employer resolution: complete token-bounded names, exact/unique honorific aliases and conservative fuzzy thresholds; all missing fields precede distinct new/candidate employer acknowledgement, then a fresh full read-back/final yes. Authoritative worker/proposal-bound acceptance is rechecked before writes. See `docs/changes/employer-resolution.md`.
- G1: Source-backed additions replay owned transcripts and accepted clarifications at prepare and confirm, checking ordered numeric fields/date against the original IST context. Malformed numeral fragments and repeated explicit durations fail closed. Internal seed operations stay separate; no entry/hash schema change. See `docs/changes/number-grounding.md`.
- P0.6: SQLite WAL, hashed profile tokens, atomic multi-entry confirmation, five-minute pending expiry, append-only voids, balances and per-worker integrity chain. Different turns invalidate stale confirmation buttons.
- P0.7: Profile, utterance, confirm, retry, employers, ledger, balance, void confirmation, health, integrity, JSON export, deletion and signed media.
- P0.8: Public landing with CSS 3D wage slip at `/`; Hindi worker app at `/app/` with onboarding, employer ledger, confirmation, captions, playback/retry, export/delete and labelled mock examples. Direct links/reloads work. PWA registration is scoped to `/app/`, with legacy root-worker cleanup and static-only caching. Session changes cancel capture/media/requests and clear private UI.
- P0.10: Initial bounded isolated-utterance eval/cache/report harness and whole-clip RMS noise mixer. No real corpus evaluation performed.
- P0.11: Separate synthetic demo seed profile script.
- Supporting work: twelve-item live API checklist, 60 bilingual situation cards, user-test template, decisions and Windows troubleshooting.

## Verification

- Statement Part B: **22 desktop/phone browser checks pass**, production build
  passes and 19 focused statement backend tests pass. Phone UI screenshot was
  inspected. Browser PDFs/share are mocked. Native Docker resolves Noto Sans
  Devanagari and produces three fixtures of 1/3/1 pages; verification JSON includes
  hashes and balances. Actual PDF visual review and physical Android remain.

- **543 backend tests pass**, five Windows symlink skips, after statement backend
  integration. Native offline Docker rendered two synthetic specimens. Hindi
  layout visual review and worker PDF flows remain Part B. See
  `docs/changes/statements-part-a.md`; earlier pending Part A notes are superseded.

- **524 backend tests pass**, five Windows symlink cases skipped, after audio
  conversion lifecycle cleanup. Eight new focused cases use process doubles;
  no actual ffmpeg codec, browser or live speech checks were performed in this
  task. Ruff passes; existing TestClient warning remains.

- **516 backend tests pass**, five Windows symlink cases skipped, after complete
  staged warning integration. Four focused browser checks pass on desktop and
  phone emulation, including duplicate warning plus separate final confirmation.
  No live speech calls or physical-device claims. See `docs/changes/staged-warnings.md`.

- **451 backend tests pass**, five Windows symlink cases skipped, after strict
  gate-settings validation (58 added cases). Ruff and whitespace checks pass.
  Existing TestClient deprecation warning remains. No browser or live speech
  checks were needed for this configuration-only integration.

- **2026-10-29: 393 backend tests pass**, five Windows symlink cases skipped;
  Ruff and whitespace checks pass. This includes 20 new pure gate-policy cases.
  The first broad run could not access Windows' default pytest temp directory;
  rerunning with a fresh workspace-local `--basetemp` passed. No browser rerun,
  live provider calls or staged G3/G6 acceptance is claimed.

- **373 backend tests pass**, five Windows symlink cases skipped, after the profile-wide daily retry allowance. The new regression verifies cross-recording limits, profile isolation, restart, exact IST midnight reset, no provider processing on rejection and reservation-data purge. Ruff passes; no new browser checks or live calls.

- **372 backend tests pass**, five Windows symlink cases skipped, after recording retry limits: default two persistent application retries per failed recording, configurable 0–10, with an additive counter migration. See `docs/changes/retry-limits.md`. Provider transport retries and HTTP-attempt budgets remain separate. No new browser checks or live calls in this task.

- **Part 1 integration: 369 backend tests pass**, five Windows symlink cases skipped. Five focused actual-backend browser checks pass (desktop/phone worker flows plus three confirmation captures); the 393px final read-back was inspected. Ruff passes. The coordinator completed integration/review; the final independent-review attempt hit a usage limit without returning review findings. No live calls or new physical-device claims.

- **2026-10-28: 308 backend tests pass**, with five real symlink tests skipped because this host denies symlink creation; five portable Windows reparse-point checks pass. Generated speech retention and cancellation-safe profile-lock cleanup are implemented, including stale-profile checks and balance/delete serialization. Startup/hourly integration and signed-link TTL boundaries are covered. Ruff passes; no frontend changes or live speech calls. See `docs/changes/privacy-lifecycle.md`.

- **278 backend tests pass** offline, including 40 new G1 grounding cases in addition to prior parser/API/retention/strict-ledger, query clarification and multi-recording provenance coverage. Upgrade tests preserve historical entry fields and chain hashes. See `docs/changes/number-grounding.md` and earlier change reports.
- **37 browser checks pass**: 30 functional cases across desktop Chrome and Pixel 5-sized emulation, plus 7 screenshot capture cases. Includes ledger/void/export/delete, landing isolation/confirmation, pause/resume, reduced motion, direct routes, PWA scope/legacy migration, offline API cache exclusion, microphone cancellation and stale-session responses. Fresh desktop/320px landing and worker confirmation screenshots were inspected. This is not a physical Android/4G test or an automatic visual-diff approval. See `docs/changes/frontend-integration.md`.
- After G1, the two actual-backend desktop/phone worker flows were rerun and pass. The broader 37-check frontend result above is from the preceding frontend integration task; no frontend implementation changed in this task.
- Production TypeScript/Vite/PWA build passes. Initial JavaScript: landing **73.00 KB gzip**, worker **78.94 KB gzip** including Workbox registration; CSS **3.70/1.81 KB gzip**, respectively.
- Ruff passes for backend, scripts and evaluation code. `pip check` reports no broken dependencies. Runtime npm audit reports zero vulnerabilities; build-tool dependencies were not included in that runtime-only result.
- Mock speech smoke and synthetic seed run successfully. Seed credentials stay in ignored `data/demo-profile.json`.
- The Docker image/Compose config and packaged offline smoke passed at the earlier milestone. The integrated frontend/backend source has been verified locally; a new Docker image was not built in this task.
- Local preview runs at `http://localhost:8000`; Docker health is healthy and `/api/health` confirms mock mode, zero allowed live attempts and an unmeasured provider balance. Data persists in the Compose volume. `docker compose stop` stops the preview without deleting data.
- Latest integrated landing/worker preview runs locally at `http://127.0.0.1:8002/` and `/app/`, using separate ignored `data/integration-preview` storage, mock mode and zero live attempts. The Docker preview on 8000 remains older until rebuilt.
- The 2026-10-28 lifecycle changes are verified from source/tests; existing preview processes need a restart to load them.
- Starlette emits a deprecation warning about its current httpx-based TestClient. Tests work; dependency locking/upgrading this test adapter remains maintenance work.

## Next implementation work

Next external major assignment: `docs/agents/AGENT1_SPEECH_PART_A.md`, packaged
in three small `Agent1/Speech/PART_A_*.md` attachments. Part B comparison and
conversation replay assignment is queued until A integration. New local corpus
preflight runs before provider work; eight focused validation/evaluation checks
pass. See `docs/changes/corpus-preflight.md`. Prisma v2.5 remains default.

Independent evaluation work: fixed filename-dependent mock transcript cache
collisions and added allowlisted per-run provenance metadata/source hashes.
Synthetic cache-isolation and reuse regression passes; no live calls or real
accuracy measurements. See `docs/changes/eval-reproducibility.md`. Agent 1 Part B
remains assigned externally; statement/frontend source was not changed here.

Part B external agent reported input truncation. Local original packet is complete;
two smaller exact-snapshot supplements are ready in Agent1/Statements as
PART_B_REMAINDER_01.md and PART_B_REMAINDER_02.md. See
`docs/agents/AGENT1_PART_B_REMAINDER_HANDOFF.md`. Prisma v3.0 docs assessed;
retain v2.5 default until a bounded real-recording comparison, with no live calls.

Two follow-up tasks completed: amount ranges are rejected before extraction during clarification, and negated statements cannot propose positive entries; original/converted recordings now expire on startup/hourly sweeps under `AUDIO_RETENTION_DAYS`. Details and remaining limitations: `docs/changes/parser-safety.md` and `docs/changes/audio-retention.md`. The external Agent1 upload is an older snapshot; reconcile its advice against current code.

2026-10-27: strict ledger-boundary validation is committed through `7a2e7e5`
(Package A scope), preserving recording retention. Balance-query clarification
(Package B scope) is committed through `5bbad08`. Durable multi-recording
provenance storage/tests are committed in `10a97d1`, with API wiring in `f7592c9`.
The reviewed Agent 2 frontend is committed in `c342f28`. G1 grounding and the new
two-part external Agent 1 assignment are committed in `ab8832d`. The 2026-10-28
generated speech retention and profile-lock lifecycle tasks are committed in
`30b16ad`. Corrected Part 1 employer resolution/consent is integrated and verified
locally; Part 2's source packet is refreshed from that accepted implementation.
The Docker preview needs a rebuild for these newer source changes. Agent 1's
follow-up packet predates them; do not overwrite them with older replacements.

1. Broaden supported language/conversation coverage. G1 numeric replay, query clarification and multi-recording provenance are implemented. Secondary source metadata is outside the original financial integrity chain; grounding is not a speech-accuracy or database-compromise guarantee.
2. External Agent 1 Round 2 Part 1 is integrated with coordinator fixes and passing tests. See `docs/changes/employer-resolution.md`; preserve its actual source rather than the original proposed signatures.
3. Corrected Part 2 is integrated with coordinator fixes and verified: G3/G6 stages, exact acknowledgement-source binding and strict policy settings. Initial triage remains historical. G2 remains optional separate work and is rejected by configuration. Next external task: `Agent1/Statements/PART_A_UPLOAD.md`; Part B must be refreshed after A.
4. Per-recording application retries are persistently capped (default two), with a profile-wide IST daily retry allowance (default 20). A global time-window rate limit remains; the existing global HTTP-attempt cap still bounds spending. Generated TTS cache retention and process-lock lifecycle cleanup are implemented, alongside original/converted recording retention. Use one worker until shared locking exists. Tighten upload limits at the deployment proxy too.
5. Statement endpoint and worker month/download/share controls are integrated.
   Remaining: native PDF visual approval and physical Android share/download.
   Complaint draft requires human authority review.
6. Self-host a Devanagari font subset, final PWA install icons/Android install check, spoken onboarding/voice selection, replay/autoplay and voice-confirm checks on real devices. Unsupported-browser/mic error text exists; numeric fallback is pending.
7. Expand evaluation to telephone-band/speakerphone variants and configuration comparisons; collect real metrics and build the full acceptance matrix. Initial harness evaluates independent utterances, not multi-turn conversations.
8. HTTPS hosting, access-code protection and physical-phone/4G validation. No external service has been deployed or published.

## Blocked on HUMAN

- Registration, eligibility, programme credits and solo/team decision.
- Gnani API credential supplied through the server environment; measured dashboard credit balance. Do not put the key in Git or the browser.
- Ten initial consented/scripted synthetic wage recordings, both clean and noisy; Hindi transcript reviewer.
- Three voice samples reviewed by two listeners and twenty spoken amounts reviewed for pronunciation.
- Corpus recordings: at least three speakers, including one woman, and two phones; ambient noise with consent/licence.
- Budget Android phone and 4G testing; hosting/account choice for HTTPS deployment.
- Correct labour-authority wording before complaint drafts; consenting workers for user tests.
- Demo filming, posting, engagement and challenge submission.

## Risks and credits

No live Gnani calls were made in this session. Provider credits remaining: **unknown/unmeasured**, not assumed to be 5,000. Default outbound-attempt allowance is zero. G0 amount-accuracy decision is pending recordings; it has not passed or failed. No performance claims are based on mock timing.

Normal Windows sandbox process creation is broken with `helper_unknown_error`. Approved shell commands work. This session did not repair Codex or change global machine security settings. Git ownership and Python temp-folder issues were worked around locally; see `windows-development.md`.

Main is committed through `30b16ad`, including the lifecycle changes; corrected
Part 1 employer integration and refreshed Part 2 instructions are local changes.
External Agent 2 completed `agent2/frontend-experience` through `dd061de` in
`data/worktrees/agent2`. Its frontend was integrated into the coordinator checkout
without merging its older backend. Original PLAN/HANDOFF reports and the
coordinator's corrections/verification are retained; see the integration review.
Agent 1's response has been triaged in `docs/agents/AGENT1_RESPONSE_TRIAGE.md`;
its proposed replacements have not been applied wholesale. No public deployment,
post or challenge submission has been made.

2026-10-29: Speech Part A integrated with coordinator fixes: corrected proposal syntax, aligned topic/previous-text limits with official REST documentation, retained Prisma v2.5 default and explicit v3.0 opt-in. Added response-model provenance and mismatch rejection, model/context-isolated evaluation caches and run accounting. 31 focused offline tests pass. No live calls; real speech quality remains unmeasured. Part B source packet must be refreshed before handoff.


2026-10-29: Speech integration regression review: **566 backend tests passed,
5 Windows symlink cases skipped**. Existing Starlette TestClient deprecation
warning remains. Current commit at review: a15604e. No live provider calls.
Part B split into B1 (evaluation correctness and paired comparison) and B2
(conversation replay, queued). B1 packet refreshed from integrated source. Review
identified cache-only live-source selection, whole-plan context validation, failure
checkpoints and retry-aware per-run budgets as B1 requirements, not completed
capabilities. See docs/changes/speech-review-and-handoff.md.

2026-10-29: Prepared a focused keypad clarification proposal assignment in docs/agents/KEYPAD_PACKET.md (copy: Agent_Keypad/TASK.md). Scope is missing rate/amount only; typed provenance must extend G1 honestly and retain final confirmation. No keypad application code has been integrated. Agent 1 speech evaluation remains independent.

2026-10-29: Corrected keypad handoff for an external web agent. Agent_Keypad/UPLOAD_01.md through UPLOAD_07.md embed 32 complete source files and instructions; original-byte hashes and contents verified. Builder: scripts/prepare_keypad_packet.py. Return proposals in chat; coordinator saves Responses_Keypad/KEYPAD_RESPONSE.md and reviews before integration. No terminal or repository access is assumed.

2026-10-29: Reviewed Agent_Keypad/KEYPAD_RESPONS.txt. Useful partial proposal; backend typed provenance is plan-only and UI has silent numeric sanitization/session-race issues. No application code integrated. Prepared backend-first continuation in docs/agents/KEYPAD_FOLLOWUP.md and Agent_Keypad/FOLLOWUP.md; see docs/changes/keypad-review.md.

2026-10-29: Speech Part B1 integrated with coordinator context/URL fixes and resume fingerprint hardening. Full offline backend suite: 577 passed, 5 skipped; Ruff/whitespace pass. Paired CLI and collection guide ready; no live calls or accuracy claims. See docs/changes/speech-part-b1.md. Conversation replay B2 remains queued.

2026-10-29: Prepared Speech B2 conversation replay assignment after B1 integration. docs/agents/AGENT1_SPEECH_PART_B2.md and scripts/prepare_agent1_speech_b2.py produce seven attachments under Agent1/Speech/B2 with 39 complete source files. Scope is offline real-API replay, zero-write checks until final confirmation, stage/provenance verification, restart/expiry/stale/void coverage. No B2 implementation integrated; keypad agent remains separate.

2026-10-29: Received interrupted B2 response (63,352 bytes), stopping mid-run_single_scenario in conversations.py. Runtime helpers and partial replay module only; CLI/fixtures/tests absent. No B2 code integrated. Exact non-repeating splice/continuation instructions: docs/agents/AGENT1_SPEECH_PART_B2_CONTINUE.md (copy Agent1/Speech/B2/CONTINUE_B2.md). Save continuation as Responses_Agent1/SPEECH_PART_B2_CONTINUATION.txt.

2026-10-29: B2 continuation reviewed and rejected before integration: exact splice fails syntax; tail references incompatible dataclasses/undefined symbols and fixtures use a different schema. See docs/changes/speech-part-b2-review.md. Repair instructions in Agent1/Speech/B2/REPAIR_B2.md request one consistent complete new module, then matching fixtures/tests in later replies. No B2 code integrated or live calls made.

2026-10-29: B2 completed directly by coordinator; external broken continuation not applied. Fifteen real-API offline conversation scenarios pass; nine harness checks pass. Full backend suite 586 passed, 5 skipped; Ruff/whitespace pass. See docs/changes/speech-part-b2.md and eval/conversations/README.md. Earlier B2 repair request superseded; no further external B2 response needed. No live speech calls, physical-device verification or deployment.

2026-10-30: User moved keypad work to external web Agent 1. Fresh backend-first assignment docs/agents/AGENT1_KEYPAD_PART_A.md; builder scripts/prepare_agent1_keypad.py produces current complete-source uploads under Agent1/Keypad/PartA. No previous keypad code integrated. Frontend Part B source waits for accepted backend contracts. B2 remains complete; no speech repair needed.

2026-10-30: Reviewed Responses_Agent1/KEYPAD_PART_A_RESPONSE.txt (28,259 bytes). Clean complete-response checkpoint: six proposed schema/model/migration/provenance/parser/grounding diffs; service/API integration and tests remain undelivered. No keypad code applied. Continue same assignment with locked revision/field/value request and keypad offer contracts. Mixed-step replay must validate each step type before calling .get; malformed containers should raise controlled validation errors. Save continuation as Responses_Agent1/KEYPAD_PART_A_CONTINUATION_01.txt.

2026-10-30: Received KEYPAD_PART_A_CONTINUATION_01_incomplete.txt (91,304 bytes; 2,099 lines): corrected grounding diff, service/API diffs and partial tests delivered. Truncated inside test_failed_prepare_during_keypad_submit_rolls_back_keypad_row_and_keeps_revision_usable, at `with ledger.engine.connect() as conn`. No keypad application code applied. Exact replacement-test tail request saved as docs/agents/AGENT1_KEYPAD_CONTINUE_02.md (copy Agent1/Keypad/PartA/CONTINUE_02.md). Save next response as Responses_Agent1/KEYPAD_PART_A_CONTINUATION_02.txt.

2026-10-30: Prepared first real-speech workflow in docs/first-live-check.md and scripts/check_live_readiness.py. Offline check: config valid, no key configured, mock=True, attempt budget=0, recording missing. Network/provider calls=0. HUMAN: dashboard balance/access, privately configured key, one reviewed synthetic-content Hindi recording and explicit one-STT-attempt allowance. Recording instructions created under ignored data/live-check/RECORD_FIRST.txt. No live defaults changed.
