# Agent 1, round 2, part 2: staged financial plausibility and duplicate protection

You are the external web AI implementation adviser for Hisaab. Deliver a coherent
backend implementation package for configurable G3 plausibility and G6 duplicate
acknowledgements, integrated with the accepted employer conversation and G5 final
read-back. This is Part 2 of a major safety assignment, not a generic review.

## Source refresh and execution limits

### Coordinator checkpoint — 2026-10-28

Part 1 has been corrected, integrated and verified in the supplied source:
369 backend tests and five focused browser checks pass. Read
`docs/changes/employer-resolution.md` for the accepted contract and limits.
The original response's UNRUN code is superseded by the actual attached files.
Use the newly generated `PART2_UPLOAD.md`; the old preview is obsolete.

Actual accepted interfaces: `Ledger.prepare` returns a batch ID with pending
`stage="IDENTITY"|"FINAL"`, canonical `ops` and `identity_decision`.
`Ledger.confirm` consumes identity yes atomically, writes authoritative
`IDENTITY_ACKNOWLEDGED` audit metadata referenced by `identity_ack_id`, and rotates
to a fresh FINAL batch without financial writes. There is no separate
`prepare_identity_check`/`acknowledge_identity` API. All missing fields are
collected before identity. `main.proposal_reply` renders the current question.
Financial stages go after resolved fields/identity and before final G5 read-back.

The coordinator fixed these original-response issues; keep those fixes:

- Source-order validation must handle the actual stored shape: the response
  appends `(role, row)` tuples but indexes the preceding tuple as a row mapping.
  Cover two or more source recordings, including spoken acknowledgements.
- Speech-backed first-employer proposals must require identity acknowledgement.
  The response's test-compatibility exemption when there are no known employers
  must not become a production bypass. Internal source-free seeds are separate.
- Button acknowledgements need authoritative server-side records bound to the
  worker, proposal generation and acknowledged identity. A returned dictionary
  with `method="button"` is not proof that the stage was accepted. Consume a
  stage once, atomically, before exposing its successor.
- If identity acknowledgement precedes remaining numeric clarifications, define
  how those later sources extend the proposal without discarding identity consent
  or silently reusing it for a changed employer. Do not assume an immutable digest
  of all numeric sources can remain equal after another clarification is added.
- Final addition writes must explicitly require the accepted `FINAL` stage;
  rejecting only `IDENTITY` would leave new `PLAUSIBILITY`/`DUPLICATE` stages able
  to fall through to the old write path. Reject unknown/malformed stages. Keep
  the separately validated VOID confirmation path intact.
- The response's `_proposal_digest` hashes numeric recording IDs/hashes only.
  It is not the full financial acknowledgement fingerprint required below; bind
  worker, generation, operations, employer, policy and authoritative risk inputs.

The accepted `_identity_binding` instead stores exact server-derived values,
including the FINAL batch ID and ordered source list, in an authoritative audit
row. Additional financial-stage batch rotations and acknowledgement clips change
those values. Design a validated stage chain or equivalent explicit rebinding;
do not blindly copy the old `identity_ack_id` to a new batch or weaken the exact
identity check. Extend role validation and template handling for each new stage.

Preserve the recording retry counter/migration and `UTTERANCE_RETRY_LIMIT`
enforcement; see the attached `docs/changes/retry-limits.md` and tests.
Also preserve the coordinator's 2026-10-28 lifecycle integration in `main.py`:
`ProfileLocks`, profile-existence recheck after acquisition, balance/delete
serialization, startup/hourly TTS cleanup and its synthesis lock. Preserve cache
generation TTL and the five-minute playback margin in `gnani/tts.py`. Include
these modules and their regression tests in the refreshed snapshot. Extend the
current implementation with narrow changes rather than restoring old adapters.

- You have only the attached single-file snapshot and its inventory/SHA256
  hashes. You cannot access/edit the repository, run commands/tests, create
  commits, deploy or call providers. Proposed tests/commands are **UNRUN**.
- The preferred snapshot is generated **after the coordinator accepts and tests
  Part 1**. Read actual attached employer/state/G1/provenance code. A prior AI
  response is not proof that its code was applied. The attached source has
  priority over its Git base when local changes are explicitly recorded.
- If the snapshot states that Part 1 is unaccepted, do not invent its integrated
  API/state. You may finish independently applicable pure G3/G6 policy modules
  and tests against the actual current baseline, and provide a clearly marked
  adapter contract to refresh later. Do not claim the combined stages are done.
- Read root AGENTS.md, STATUS/DECISIONS, build brief section 6.5 and supplied
  source. Name missing/truncated context precisely. Keep newer recording
  retention, transactional validation, G1 replay, query clarification, source
  metadata and worker-session frontend compatibility.
- **G5 is full read-back before final commit.** A plausibility, duplicate or
  employer-identity acknowledgement is not final-save consent.

### Current G1 contract to preserve

`Ledger.prepare` persists `input_mode="speech"|"internal"`. Speech validation
replays only ordered **STATEMENT + CLARIFICATION** rows, filling exactly the next
missing field. Its first utterance's creation time in IST anchors relative dates
and the set of employers existing at that time. Actual final voice yes is
appended as **CONFIRMATION only after numeric replay**. Preserve the supplied
implementation/signatures and never downgrade speech to `internal` to bypass it.

Identity/plausibility/duplicate acknowledgement clips need a distinct validated
acknowledgement contract, including explicit provenance role/schema-helper changes
if needed. They must never be treated as ordinary numeric CLARIFICATION. Return
the exact binding and replay-exclusion rules shared with accepted Part 1; a
claimed role or operations/evidence boolean is not trusted consent.

## Boundaries and implementation shape

Prefer pure policy functions in focused modules, for example
`backend/app/ledger/gates.py`, with narrow adapters in config, templates, service
and main. A policy function receives validated operations, explicit policy bounds,
worker-owned balance/history snapshots and an explicit clock; it returns ordered
structured reasons/questions and never creates employers/entries itself.

Return complete new modules and exact narrow integration changes. Do not replace
whole `main.py`/`service.py`, redesign authentication, change the frontend,
canonical entry/hash input or existing historical rows, or refactor unrelated
code. Preserve integer rupees and existing half-up WORK amount rounding. No
providers/live calls, LLM fallback, Odia/Evon, PDFs, deployment, real recordings,
unmeasured accuracy claims or unrelated features. Mock mode/zero allowance stay.

## G3: exact configurable policy

Bounds belong in validated configuration with documented defaults, not scattered
magic constants. Make policy validation explicit: types, finite supported values,
ordered min/max bounds and positive window/amount limits. Do not coerce booleans
to monetary values. Existing strict operation validation always runs first.

Required default checks:

1. A WORK daily rate outside **100 through 3,000 inclusive** requires a separate
   plausibility acknowledgement. Valid unusual values remain possible after
   acknowledgement and the later final read-back; do not impose a hard 3,000 cap.
2. A WORK duration outside **0.5 through 31 days inclusive** requires it. Invalid
   zero/negative/nonfinite/non-half-day input remains invalid rather than
   becoming valid through a warning. Duration and work-date age are different:
   35 days of work triggers duration policy; a date more than 31 days old is
   rejected by the existing date rule and cannot be acknowledged into validity.
3. Received amount above **100,000 rupees** requires it. Apply the policy
   consistently to PAYMENT/ADVANCE and document any proposed distinction.
4. An overpayment requires it when proposed receipts exceed **opening outstanding
   balance plus this batch's validated earnings for the same employer**. Group
   receipts by resolved worker-owned employer; aggregate multiple receipts so
   splitting one payment cannot evade the check. Use rounded validated WORK
   amounts. Never offset one employer's receipt with another's earnings.
5. **Do not exempt zero or negative opening/available balances.** Do not clamp the
   available balance to zero or apply `abs()`. Examples requiring a question:
   opening 0 + earnings 0, receipt 1; opening -200 + earnings 0, receipt 100;
   opening -200 + earnings 500, receipt 400 (available 300). Opening 300 + earnings
   500, receipts 800 is equal and does not exceed; receipts 801 exceeds.
6. Advances may legitimately create a negative balance. A warning must permit
   a legitimate acknowledged advance; never silently exempt it or forbid it.
   Explicitly state its treatment in the aggregate balance check.

Order and combine reasons deterministically so the worker hears one clear
question at a time. Use Hindi templates and Hindi number rendering, not generated
prose or raw digits in TTS. Remove/replace the old inline SAFETY warning only
where the new staged policy supersedes it; do not show an acknowledged warning
again as though it were final-save consent.

## G6: duplicate detection

- Look at the current worker's confirmed history using resolved employer ID,
  work date and amount, within a configurable **10-minute** default window.
  Define and test the exact boundary; use `0 <= age <= 600 seconds` unless a
  justified documented alternative is required. Use the explicit IST-aware
  server clock, not client time, work-date midnight or audio duration.
- Follow the brief's match key. If adding `kind` changes cross-kind warning
  behaviour, identify that policy deviation explicitly rather than hiding it.
  A WORK and PAYMENT of equal amounts in one new batch must not compare against
  each other as if the first had already been historical data.
- Ignore VOID rows and their voided targets when deciding whether an active
  financial entry would be duplicated. Compare against one authoritative
  pre-append snapshot. Handle repeated identical proposed operations explicitly
  (question or reject ambiguity); do not silently merge/drop them.
- Do not use equal audio hashes as the duplicate definition: different uploads
  can have identical bytes, and identical legitimate work can be spoken twice.
- Ask before a duplicate is added. A legitimate repeat can be acknowledged and
  later saved once after final read-back. Two requests repeating the same batch
  or acknowledgement are replay attempts, not a legitimate repeat.
- Preserve ownership filtering and entry ordering. Tests must cover different
  employers, dates, amounts, workers, voided records and the window boundary.

## Stages, binding and transaction recheck

Provide an explicit transition table from parsed proposal through missing fields,
employer identity (accepted Part 1), G3/G6 questions and final G5 read-back.
Define ordering, no/unknown behaviour and a bounded expiry policy.

1. Each stage has a fresh server-generated generation/batch ID. A yes resolves
   only the currently displayed question; it cannot acknowledge all warnings or
   write in the same action. A final full read-back and a separate current yes
   always precede entries/employer creation. Duplicate delivery of an old yes
   cannot advance the next stage.
2. Preserve the current frontend contract: public `AWAITING_CONFIRM`, `batch_id`,
   template `reply_text`/audio and existing `/api/confirm` yes/no input. Internal
   stage metadata can be explicit, but new mandatory frontend fields/endpoints
   or unknown public states are not an integration-ready solution.
3. Bind acknowledgements to the current worker, proposal generation, validated
   ordered operations, resolved employer identity, recording IDs/hashes, policy
   bounds and the server-computed risk snapshot/reasons. Specify the canonical
   fingerprint input and storage. A caller/stored dictionary's bare `acked=true`
   is not proof; rederive required reasons and compare the binding inside the
   transaction before final writes.
4. On final confirmation, acquire the existing write transaction and recompute
   balances, active duplicate candidates, policy requirements and ownership from
   authoritative rows **before any employer/entry insertion**. If a concurrent
   balance/history/policy change alters required acknowledgement, fail closed or
   persist a fresh required stage; never silently carry an obsolete yes forward.
   Define handling when risk expires out of the duplicate window as well.
5. Bound rejection/expiry/replacement to the exact proposal. Clear abandoned
   acknowledgement state and reject its uncommitted recording sources. A new
   proposal, profile or candidate cannot inherit an old acknowledgement. Restart
   preserves valid stage state without trusting mutable client flags.
6. Keep acknowledgement audio distinct from numeric clarification input so G1
   replay never parses a safety yes as an amount/name. Inspect Part 1's accepted
   adapter and the actual provenance validator. Complete any new source-role
   handling: allowed roles/order, worker/hash checks, replay exclusions, statuses,
   export, rejection/expiry cleanup and independent source-ID tests. Final voice
   confirmation remains identifiable as final consent.
7. A failed safety/grounding validation creates no partial employer/entry and no
   successful final-save audit event. It must yield a handled API/worker response,
   not HTTP 500. Preserve post-save TTS failure semantics: a committed transaction
   remains COMMITTED even if its reply audio cannot be generated.
8. Preserve VOID confirmation and all historical canonical/hash fields. Store
   policy fingerprints/stage data outside the financial chain unless the
   coordinator explicitly approves a versioned hash migration. Do not describe
   metadata outside that chain as cryptographically protected by it.

## Proposed tests and measurable acceptance

Return complete pytest files with imports, fixtures and frozen aware clocks.
Label them **UNRUN**. Include pure policy boundary tests and end-to-end API/ledger
state tests. Explain intentional added-stage updates to existing happy paths;
never bypass the policy for fixture names to keep old tests green.

Required cases include:

- Rate 99/100/3000/3001; days 0.5/31/31.5/35 and strict rejection of 0/0.25/NaN;
  received amount 100000/100001; all zero/negative/equal/exceeding balance examples
  above; combined WORK+PAYMENT/ADVANCE; split receipts; different employers;
  malformed configuration and changed bounds.
- Duplicate just inside, exactly at and just outside the window, with explicit
  timestamps; same amount with differing employer/date/worker; active versus
  voided target; no self-comparison while committing a multi-operation batch;
  repeat allowed only after acknowledgement plus final G5 yes.
- Every yes/no stage; two required questions; identity + plausibility + duplicate
  in one conversation; missing-field order; button/voice parity; `गलत` context;
  unknown replacement; restart/expiry; next unrelated turn after success.
- Independent IDs for original/clarification/acknowledgement/final recordings;
  identical audio bytes do not collapse uploads; no acknowledgement becomes
  numeric replay input; retention and full-profile purge preserve/remove the
  appropriate metadata without breaking the chain.
- Forged/missing/stale acknowledgement binding; modified operations, employer,
  source hash, balance snapshot or matched duplicate IDs; cross-worker source;
  double-delivered yes; final-confirm replay; malformed persisted state.
- State change after acknowledgement: seed another valid transaction/balance
  change, then attempt final save and prove the old acknowledgement cannot bypass
  the recomputed risk. No half-written employer/entry/audit on failure. Record
  authoritative before/after counts and chain head rather than checking one
  response flag twice.

Acceptance: all specified boundaries have exact expected outcomes; a warning is
separate from final consent; no stale acknowledgement/replay permits a write;
every financial write remains atomic and profile-scoped. Do not fabricate
execution, coverage, latency, speech quality or user-impact results.

## Return in this exact order

1. **Snapshot acknowledgement:** actual base/hashes used, Part 1 acceptance status,
   missing context, exact new/changed file list and policy assumptions.
2. **Small interface/state contract:** pure policy inputs/results, configuration,
   ordered questions, public API mapping, expiry, fingerprints, replay and
   authoritative recheck rules.
3. **Implementation:** complete new modules and required imports; complete small
   replacement functions or valid narrow diffs against supplied content. No
   pseudocode, placeholders, ellipses or full large-file replacements.
4. **Proposed regression tests — UNRUN:** complete tests and exact expected
   transitions/counts, including changes needed in existing tests.
5. **Integration checklist and limitations:** dependencies/schema requirements,
   source/grounding adapters, policy deviations, pending human decisions and
   commands for the coordinator, all execution commands labelled UNRUN.
