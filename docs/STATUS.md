# Hisaab status — 2026-10-27

**Current milestone: runnable offline vertical slice. The complete challenge submission and all P0 acceptance criteria are not yet done.**

## Implemented

- P0.1: Python/React scaffolds, environment example, Git ignores, working agreement, offline checks in CI, Docker/Compose with persistent data, ffmpeg and PDF system libraries.
- P0.2: Gnani REST clients, 15-second request timeout, at most two retries, persistent HTTP-attempt budget, circuit breaker, strict mocks, per-profile TTS cache. Live values remain unverified.
- P0.3: Browser recording, 25-second limit, silence auto-stop, WAV conversion/validation, saved originals and SHA256. Host ffmpeg is missing; Docker supplies it.
- P0.4/5: Hindi normalization, strict 0–99 lookup and compound/fraction number parser, Hindi number rendering, conservative intent/field parsing, missing-field and ambiguity handling, read-back templates. Full Hinglish/English-number coverage and all safety gates are not complete.
- P0.6: SQLite WAL, hashed profile tokens, atomic multi-entry confirmation, five-minute pending expiry, append-only voids, balances and per-worker integrity chain. Different turns invalidate stale confirmation buttons.
- P0.7: Profile, utterance, confirm, retry, employers, ledger, balance, void confirmation, health, integrity, JSON export, deletion and signed media.
- P0.8: Hindi home/onboarding, employer ledger, listening controls, confirmation sheet, captions, playback/retry, settings/export/delete, labelled mock examples. Initial PWA manifest and static-only service-worker caching.
- P0.10: Initial bounded isolated-utterance eval/cache/report harness and whole-clip RMS noise mixer. No real corpus evaluation performed.
- P0.11: Separate synthetic demo seed profile script.
- Supporting work: twelve-item live API checklist, 60 bilingual situation cards, user-test template, decisions and Windows troubleshooting.

## Verification

- **238 backend tests pass** offline; includes prior parser/API/retention/strict-ledger coverage, 33 query-clarification cases and 20 multi-recording provenance cases. Upgrade tests preserve historical entry fields and chain hashes. See `docs/changes/ledger-validation.md`, `docs/changes/balance-clarification.md` and `docs/changes/multi-recording-provenance.md`.
- **2 browser tests pass**, one desktop and one Pixel 5-sized Chromium emulation, covering onboarding, mock add, explicit confirm, ledger, void confirm, export, integrity and delete. No horizontal overflow in the checked phone state. This is not a physical Android/4G test.
- Production TypeScript/Vite/PWA build passes; main JavaScript is **74.60 KB gzip**, CSS **1.81 KB gzip**.
- Ruff passes for backend, scripts and evaluation code. `pip check` reports no broken dependencies. Runtime npm audit reports zero vulnerabilities; build-tool dependencies were not included in that runtime-only result.
- Mock speech smoke and synthetic seed run successfully. Seed credentials stay in ignored `data/demo-profile.json`.
- Docker image builds; Compose config validates. Packaged smoke passes with container networking disabled.
- Local preview runs at `http://localhost:8000`; Docker health is healthy and `/api/health` confirms mock mode, zero allowed live attempts and an unmeasured provider balance. Data persists in the Compose volume. `docker compose stop` stops the preview without deleting data.
- Starlette emits a deprecation warning about its current httpx-based TestClient. Tests work; dependency locking/upgrading this test adapter remains maintenance work.

## Next implementation work

Two follow-up tasks completed: amount ranges are rejected before extraction during clarification, and negated statements cannot propose positive entries; original/converted recordings now expire on startup/hourly sweeps under `AUDIO_RETENTION_DAYS`. Details and remaining limitations: `docs/changes/parser-safety.md` and `docs/changes/audio-retention.md`. The external Agent1 upload is an older snapshot; reconcile its advice against current code.

2026-10-27: strict ledger-boundary validation is committed through `7a2e7e5`
(Package A scope), preserving recording retention. Balance-query clarification
(Package B scope) is committed through `5bbad08`. Durable multi-recording
provenance is implemented/tested locally and awaits its task commit.
The Docker preview needs a rebuild for these newer source changes. Agent 1's
follow-up packet predates them; do not overwrite them with older replacements.

1. Complete transcript-to-number grounding. Durable multi-recording provenance is implemented with an additive SQLite upgrade; secondary source metadata is outside the original financial integrity chain. Balance-query clarification, failure reset and next-turn handling are implemented; remaining field/intent combinations need broader conversation coverage.
2. Full employer extraction/fuzzy confirmation and Hinglish normalization; safe support for English number transcripts only after measured samples.
3. Complete G2 cross-pass comparison (currently configuration is rejected), G3 overpayment/plausibility questions and G6 duplicate guard. Current large-rate warning is included in the normal read-back, not a separate confirmation stage.
4. Generated TTS cache retention, stronger per-profile/global retry limits and process-lock lifecycle cleanup. Original/converted recording retention is implemented. Use one worker until shared locking exists. Tighten upload limits at the deployment proxy too.
5. Statement PDF plus Devanagari rendering check; complaint draft only after human authority review. No PDF endpoint is implemented yet.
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

The baseline, parser/retention, strict ledger and balance clarification changes are committed on main through `5bbad08`.
Agent 2's frontend checkout is prepared on `agent2/frontend-experience` in
`data/worktrees/agent2`; the external agent has not been launched here. Its task
is the landing page and safe frontend improvements, with backend files read-only.
Agent 1's response has been triaged in `docs/agents/AGENT1_RESPONSE_TRIAGE.md`;
its proposed replacements have not been applied wholesale. No public deployment,
post or challenge submission has been made.
