# Hisaab status — 2026-10-30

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
