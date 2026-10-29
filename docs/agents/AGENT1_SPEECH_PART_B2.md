# Agent 1 Speech Part B2: deterministic conversation replay

You are a WEB agent without terminal or repository access. Read ALL numbered
attachments. They contain authoritative current source with hashes. Return narrow
exact diffs and complete new modules in chat, with tests marked UNRUN. Do not claim
execution or request local paths. If a required symbol is absent, name it exactly
and continue independent work. Checkpoint at complete file boundaries when output
limits approach. Do not repeat completed B1 work or previous complete files.

## Current baseline and boundaries

B1 is integrated: paired Prisma comparisons, full request preflight, provenance
checks, isolated caches, bounded retries, checkpointing and reports. Offline suite
577 passed, 5 Windows symlink skips; final evaluator refinement passed 7 focused
tests. These are regression results, not live speech measurements. Prisma v2.5 is
the default, mock enabled, HTTP budget zero. Keypad implementation is NOT integrated
and is handled by another agent. No deployment, new pay types or language work.

This assignment is OFFLINE ONLY and primarily adds evaluation modules, fixtures,
tests and documentation. Allowed paths: new backend/app/evaluation/conversations.py
(and focused sibling modules if useful), eval/replay_conversations.py,
eval/conversations/*.json, backend/tests/test_conversation_replay.py,
eval/conversations/README.md. Existing evaluation/runtime.py can receive narrowly
justified additive utilities. Production main.py, ledger, NLU, provider clients,
settings, frontend and existing B1 CLI behavior are READ ONLY. Report production
bugs with exact reproductions rather than fixing or weakening their checks.

## Goal

Replay bounded synthetic multi-turn scenarios through create_app and real HTTP API
handlers in an isolated per-scenario temporary directory/database and mock manifest.
Exercise actual parser, conversation state, source grounding, employer resolution,
warning acknowledgements, final confirmation, persistence and voids. Do not implement
a parallel state machine or use Ledger.prepare/direct financial insertion as the
way to make acceptance scenarios pass. Missing prerequisites are failures, never
silently skipped or auto-acknowledged stages. Derive batch IDs from real responses.

No network-capable provider calls, CallBudget writes, live mode flag, API credentials,
real user data or real filesystem cleanup outside a generated temporary root. Mock
provider timings cannot become performance metrics. Mock tones are NOT speech.

## Deliverables

1. A strict declarative scenario schema with fixed reference IST time, synthetic
   actor names, action list and expected outcome/invariants. Validate ALL scenario
   files before starting any app: root path containment/no symlink escapes, bounded
   JSON sizes/counts/steps, unique ids, allowlisted actions and expected statuses,
   canonical dates, no arbitrary code/imports/HTTP URLs/SQL/eval expressions. Reject
   unknown fields and malformed boolean/numeric types. Default at most 30 scenarios,
   60 actions each, labels <=64KiB; a stricter documented limit is acceptable.
   Do not accept db_url/data_dir overrides from a scenario.
2. A reusable deterministic runner plus a small CLI that calls the real app. Use
   httpx ASGITransport and explicit lifespan management, or existing TestClient
   with a documented available dependency; no test-package import from runtime.
   Follow backend/pyproject.toml and installed versions, no new dependency unless
   unavoidable. Fix service.now and main.now through a test-only scoped adapter
   that restores them on every exit. Serial execution only if globals are patched.
   Avoid wall-clock sleeps. Preserve original recording date context across midnight.
3. Upload generated valid mono16k16bit tones using unique deterministic audio per
   turn and a per-scenario mock manifest keyed as production expects. Store synthetic
   transcript expectations in the manifest; let real STT mock integration persist
   transcripts and source hashes through /api/utterance. No invented utterance rows
   or direct transcript patches for normal paths. A genuinely missing fixture is a
   transcript-stage failure. Audio conversion must follow existing valid-WAV path.
   Keep TTS mock and budget zero; guard actual network execution with a failing
   transport/context, and verify no usage reservations occur. Production creates a
   usage DB at startup: distinguish its creation from any reserved HTTP attempts.
4. Actions: create named actor/profile, upload named turn, confirm latest or an
   explicitly saved batch yes/no, read owned ledger/balances/integrity, request void,
   restart app on same scenario storage, advance controlled time, and assert an
   owned result. Actor switching must exercise cross-profile isolation. References
   to absent earlier turns/batches fail validation or execution descriptively.
   Never embed tokens in scenarios/reports; use server-returned tokens internally.
5. Capture per-action API status, state/stage, template reply, exact owned numeric
   result and invariant outcome. After EVERY action inspect actual financial row
   counts/active balances and compare expected changes. No new employer or financial
   rows before FINAL yes (except existing baseline); warning yes is not final yes.
   An append-only VOID is itself a financial row and requires confirmation. Check
   prior rows/hash chain remain intact after VOID. Validate entry_sources roles,
   ordering and worker ownership via read-only inspection of the isolated DB.
6. Sanitized JSON+Markdown report: planned/scenarios run/pass/fail/incomplete; first
   failure at transcript/parser/stage/ledger/provenance/lifecycle/harness boundary,
   expected versus observed and scenario/action ids. Do not classify all failures
   as parser accuracy. Process later independent scenarios after one scenario fails,
   return nonzero exit if any fail, preserve completed diagnostic results on Ctrl-C
   while re-raising cancellation/KeyboardInterrupt. Reuse atomic outputs, never
   serialize auth headers/tokens/provider secrets/absolute personal paths or raw
   arbitrary exception strings. Report synthetic fixture provenance and source/
   fixture hashes. Do not print fabricated live accuracy or gate-success metrics.

## Minimum meaningful scenario coverage

- Complete work+payment entry, multi-op atomic save and exact earned/received/balance.
- Missing rate and missing amount answered by voice; employer/day clarifications
  in missing-field order; original date preserved when answered after midnight.
- New employer identity requires its own yes and fresh batch, zero financial writes.
- Plausibility and duplicate warnings each require separate yes before FINAL; one
  scenario forces IDENTITY -> PLAUSIBILITY -> DUPLICATE -> FINAL if reachable
  through real inputs; if not, document why and cover reachable combinations.
- No at identity, plausibility, duplicate and final leaves baseline entries intact.
- Replacement utterance invalidates old final batch; replayed consumed batch fails.
- Worker B cannot confirm Worker A's batch or access their ledger/provenance.
- Restart before final retains valid proposal and exact source ownership; expiry
  rejects final and leaves zero new financial writes. No real waiting.
- VOID preparation writes nothing; No preserves balance; final yes appends VOID,
  restores expected balance and integrity, and stale VOID batch cannot repeat.
- Owned original/clarification/identity/plausibility/duplicate/final voice source
  roles remain ordered. HTTP button yes must NOT fabricate a confirmation recording.
  Include a spoken confirmation path through /api/utterance when supported.

Prefer compact representative fixture files and parameterized variants over many
near-identical files. Include clear failures for intentionally corrupted scenarios
and runner guard tests; do not intentionally corrupt production records in normal
acceptance fixtures. Fault injection may exist only inside isolated tests and must
be explicitly labelled. A malformed manifest must fail, never silently use default
sample.wav text that happens to pass. Reuse exact stage/template contracts in source.

## Tests and handoff

Meaningful tests: full real-app scenario success, rejection/zero writes at every
stage, restart/expiry, cross-profile/stale replay, bad plan preflight before app
creation, deliberate fixture failure with nonzero report, provenance verification,
network guard and restored clocks/temp isolation after failure. Include desktop
independent commands from repository root with a unique --basetemp under data/.
Do not modify frontend or existing product tests to make replay pass.

Output order: attachment inventory; concise schema/adapter design; complete new
modules; fixtures; tests UNRUN; exact commands; acceptance matrix and limitations.
Stop/checkpoint between files if needed. Human saves the response as
Responses_Agent1/SPEECH_PART_B2_RESPONSE.txt. This is an implementation assignment;
no extra human approval gate for routine design choices in the stated scope.
