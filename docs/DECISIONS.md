# Decisions

| Date | Decision | Reason |
|---|---|---|
| 2026-10-28 | Reserve profile-wide daily application retries in existing audit metadata, default 20 per IST day | Bound retries across recordings and restarts atomically with the per-recording counter; full-profile purge removes reservation records |
| 2026-10-28 | Request a corrected complete Part 2 package before integration | Review found incomplete acknowledgement-source binding, Settings coercion, mixed-employer policy and missing adversarial tests; preserve current retry limits |
| 2026-10-28 | Persist and reserve per-recording application retries before speech, default two | Bound repeated failed recordings across restarts; retain separate transport retries and global HTTP-attempt cap |
| 2026-10-26 | Keep the supplied React/Vite/FastAPI/SQLite architecture | Matches P0, preserves a single-container deployment |
| 2026-10-26 | Offline mock defaults and zero live-attempt cap | Credentials and credit units have not been verified |
| 2026-10-26 | Mock STT needs a known SHA or explicit fixture filename; mock TTS is a labelled beep | Unknown audio must not appear successfully transcribed; mock success must not imply real speech |
| 2026-10-26 | WAV default; Shivani provisional; no inline audio tags yet | MP3 and voice quality require live checks/listeners |
| 2026-10-26 | Strict Decimal number parsing; integer ledger amounts, half days only | Avoid monetary rounding ambiguity; fail closed on unsupported fractions |
| 2026-10-26 | Serialize per-profile turns and SQLite writes; one server worker | Prevent double confirmation and competing chains; distributed locking is future work |
| 2026-10-26 | Button void requests prepare a confirmation rather than writing immediately | The product's explicit-confirmation principle also applies to undo |
| 2026-10-26 | Different utterances invalidate earlier pending confirmations | Avoid invisible stale batches committing after an ambiguous new utterance |
| 2026-10-26 | Fail configuration early for dual pass and LLM fallback | Cross-pass gates and the fallback provider are not implemented; no silent ignored flags |
| 2026-10-26 | Keep TTS cache inside each profile, sign media for five minutes | Full-profile purge can remove all private generated artifacts |
| 2026-10-26 | System Devanagari font initially | Avoid CDN traffic; self-hosted Noto subset remains on the device-validation backlog |
| 2026-10-26 | Approved unsandboxed shell commands for this session | Windows sandbox provisioning fails before process launch; no global security config was changed |
| 2026-10-26 | Reject amount ranges before extraction in every numeric clarification; flag negated statements | Prevent dropping range tokens or interpreting denied payments as received money; clause-level negation stays pending |
| 2026-10-26 | Sweep original/converted recordings on startup and hourly using utterance creation time | Enforce configured retention without rewriting ledger evidence; generated TTS caches remain a separate follow-up |
| 2026-10-27 | Strict immutable operations validated at prepare and again inside confirm | Prevent numeric coercion and invalid stored payloads reaching the ledger; retain existing canonical/hash fields |
| 2026-10-27 | Validate work dates against the IST date at each boundary | Backfill is about the entry date, not duration; a proposal can age out across midnight and remains dismissible |
| 2026-10-27 | Retain COMMITTED status when post-save speech rendering/cache fails | A successful write must not be reported as a failed save; captions and numeric snapshots remain available |
| 2026-10-27 | Persist missing-employer balance intent and clear it after answering | Employer-only replies complete the query without creating financial records; the next turn starts cleanly |
| 2026-10-27 | Exact worker-owned names precede unique honorific aliases in query clarification | Preserve distinctions such as राम versus राम जी; never create or fuzzy-guess an employer while answering a query |
| 2026-10-27 | Store ordered recording links separately from canonical financial entries | Preserve historical hashes while retaining statement, accepted clarifications and spoken confirmation; secondary links are outside the original integrity chain |
| 2026-10-27 | Backfill only actual legacy utterance references with matching owner/hash | Historical clarification sources cannot be reconstructed reliably; never guess evidence |
| 2026-10-27 | Reject retries of recordings superseded by a later upload | Prevent an older failed turn from replacing current confirmation or clarification state; use SQLite insertion order even when timestamps match |
| 2026-10-27 | Serve landing and worker as real HTML entries at `/` and `/app/` | Support direct links/reloads through the current static server while keeping the illustrative landing separate from real ledger actions |
| 2026-10-27 | Register the PWA only from `/app/` and retire the former root-scoped Hisaab worker | Keep landing navigation separate and preserve static-only caching without storing authenticated API/media responses |
| 2026-10-27 | Cancel media and requests on deletion/session changes; ignore stale responses | Release the microphone and prevent a previous profile's reply or 401 from changing a new profile's UI/token |
| 2026-10-27 | Reconstruct speech-backed financial values from owned stored transcripts at prepare and confirm | Mutable parse/proof dictionaries cannot establish grounding; ordered clarification replay binds numbers to their field and original IST date context |
| 2026-10-27 | Preserve internal seed operations while marking pending input mode explicitly | No public raw-operation API exists; speech evidence cannot simply disappear from a normal pending envelope, and old unmarked proposals require repetition |
| 2026-10-27 | Give external Agent 1 employer resolution first, then staged plausibility/duplicate safeguards | These are substantial remaining safety areas; Part 2 must consume refreshed accepted Part 1 code, with acknowledgement clips separate from numeric replay |
| 2026-10-28 | Apply AUDIO_RETENTION_DAYS to generated speech using generation mtime, with five minutes reserved on cache reuse | Prevent indefinite private cache storage and preserve fresh signed playback links; startup/hourly cleanup shares the synthesis lock |
| 2026-10-28 | Reference-count profile lock holders/waiters and recheck profile existence after acquisition | Bound inactive lock memory, preserve cancellation-safe serialization and reject pre-authenticated requests resumed after purge; balance speech shares the deletion lock |
| 2026-10-28 | Keep Part 2 pending accepted/tested Part 1; update its interface and source requirements now | Initial response review found multi-source ordering and consent-binding blockers; generated uploads retain their original snapshot until integration is accepted |
| 2026-10-28 | Collect every missing field before employer identity, then rotate to a separate final read-back | Avoid changing the identity consent scope during later numeric clarification; authoritative audit binding replaces the response's supplied acknowledgement dictionary |
| 2026-10-28 | Accept corrected Part 1 after 369 backend tests and five focused browser checks; refresh Part 2 from actual code | Preserve strict transcript grounding, distinct acknowledgement evidence, final-stage enforcement and current privacy lifecycle; independent final review was unavailable due to usage limits |
| 2026-10-28 | Use external Agent 1 for substantial sequential packets and this workspace for review/integration | User requested one integration stream and reduced internal subagent use to conserve their budget |
| 2026-10-29 | Integrate corrected Part 2 pure policy before confirmation-stage adapters | Response contains two versions; isolate financial calculations and test boundaries before accepting audit/source transitions |
| 2026-10-29 | Keep Evon optional and disabled pending a separate evaluated integration | Current product uses Prisma/Timbre; Evon text-language support alone does not establish Odia speech support |
| 2026-10-29 | Validate warning policy at Settings startup before integrating stage adapters | Reject boolean/float integer coercion and inconsistent thresholds; configuration acceptance alone does not establish worker-facing gate enforcement |
| 2026-10-29 | Accept corrected G3/G6 after 516 backend tests and four desktop/phone browser checks | Each risk acknowledgement binds exact sources and rotates the batch; final yes alone writes financial rows; refresh statement Part A from accepted source |
| 2026-10-29 | Reap conversion subprocesses through repeated cancellation and discard invalid partial WAV output | Prevent abandoned ffmpeg work after cancelled requests while preserving original recording evidence and the existing statement packet contract |
| 2026-10-29 | Accept statement backend with bounded snapshots and one render slot retained through cancellation | 543 backend tests pass and native Docker rendering succeeds; visual Hindi review remains Part B; no persistent PDF artifacts |
| 2026-10-29 | Supply truncated Part B input as smaller complete-file supplements from its original snapshot | Preserve authoritative source rather than mixing revisions; evaluate Prisma v3.0 before changing the STT default |
| 2026-10-29 | Version evaluation caches and record allowlisted run metadata | Prevent filename-dependent mock transcript collisions and preserve reproducible report inputs without exposing credentials |
| 2026-10-29 | Integrate Part B with current-session checks and immediate PDF invalidation after writes | 22 desktop/phone browser checks and 19 statement tests pass; sharing is user-triggered; native font/page matrix recorded with visual approval still pending |
| 2026-10-29 | Validate the complete labelled corpus before provider work and delegate explicit-model evaluation in sequential packets | Catch invalid financial/audio inputs before spending; retain v2.5 default until measured comparisons justify a switch |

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


2026-10-30: Numeric keypad fallback is complete, including backend Part A and
worker UI. Typed values retain separate audited provenance and still require all
applicable warnings plus final confirmation. Full backend: **657 passed, 5 skipped**;
**40 desktop/phone browser checks passed**, production build, Ruff and whitespace
checks passed. Phone screenshot inspected; physical Android/Hindi review remains.
See docs/changes/keypad-fallback.md. No further keypad agent response is needed.
No live provider calls, spending or deployment occurred.

Typed clarification uses durable issuance and acceptance audit bindings, ordered
mixed speech/keypad replay and additive evidence/link tables. No fabricated audio
or changes to financial hash canonicalization. The coordinator completed the
interrupted proposal, fixed legacy clarification indexing, hardened malformed
containers and added rollback/restart/export/purge/upgrade tests. Frontend drafts
reject invalid edits without sanitization; requests are scoped to session/revision
with double-submit and stale-result guards. Earlier incomplete-handoff notes are
historical and superseded by this completion. Existing TestClient deprecation
warning and Windows symlink skips remain; these are not live speech measurements.
