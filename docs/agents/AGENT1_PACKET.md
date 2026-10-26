# Agent 1 implementation packet: trustworthy transaction and conversation core

## Assignment

You are Agent 1, implementing Hisaab's Hindi/Hinglish transaction-safety core. Deliver working code, regression tests and a reviewable handoff. Do not stop after an architecture proposal. Follow the repository's `AGENTS.md` and the supplied build brief.

The measurable outcome: an utterance can reach the ledger only when its amounts, dates and employer have a traceable interpretation, every required safety question has been answered, and the exact current preview has been explicitly confirmed. Clarifications, retries, concurrent requests and stale buttons must not defeat that rule.

This is a major implementation assignment spanning parsing, persisted conversation state and the ledger boundary. Work in milestones so the coordinator can review intermediate results. Correctness and a coherent design matter more than lines of code, test count or adding speculative features.

## Read before editing

1. `AGENTS.md`.
2. `Hisaab Build Plan and Agent Brief.md`, especially sections 3, 6, 7, 8, 10 and 14, plus Appendix B.
3. `docs/STATUS.md`, `docs/DECISIONS.md`, `docs/api-findings.md`.
4. `backend/app/nlu/`, `backend/app/ledger/`, `backend/app/main.py`, `backend/app/api/schemas.py` and `backend/app/config.py`.
5. Existing tests under `backend/tests/` and the frontend's API consumer in `frontend/src/main.tsx` (read only).
6. `docs/agents/COORDINATION.md` and `docs/agents/ODIA_FEASIBILITY.md`.

Do not assume this packet's baseline counts are permanent: inspect and rerun the current checkout first. At packet creation, the last recorded baseline was 66 offline backend tests, two browser checks, a successful build and a healthy local Docker mock preview. No real Gnani accuracy, pronunciation, latency or credit measurement has happened.

## Isolation and boundaries

- Start from the coordinator's reviewed baseline commit in your assigned branch/worktree. The original repository currently has no commits; do not assume worktrees can be created before that baseline exists. Do not stage inherited untracked files as your own work.
- Use your own virtual environment, test database, temporary files and ports. An editable install in another worktree's virtual environment points at that other worktree's source; do not reuse it.
- You own `backend/app/nlu/**`, `backend/app/ledger/**`, the conversation portions of `backend/app/main.py`, `backend/app/api/schemas.py`, safety settings in `backend/app/config.py`, and focused backend tests. You may create `backend/app/conversation/` to separate orchestration from HTTP routing.
- `main.py`, `config.py`, `api/schemas.py` and ledger schema/service are reserved to you during this assignment. Publish interface decisions before others integrate with them.
- Leave `frontend/**`, `backend/app/gnani/**`, `backend/app/audio/**`, `eval/**`, deployment files and PDF implementation to their assigned owners. Read them; propose contract changes in your handoff rather than making uncoordinated edits.
- Put your detailed notes in `docs/agents/agent1/`. The coordinator owns merging summary changes into shared STATUS/DECISIONS/README files.
- You may use helper agents for bounded reviews or disjoint modules. Name their scopes and prevent overlapping writers. Do not delegate the same mutable files to multiple agents or let helpers recursively launch an unbounded team.

## Fixed constraints

- Keep Hindi/Hinglish as the implemented language. Do not add Odia, switch speech models, download Evon weights or enable an LLM fallback.
- Default `GNANI_MOCK=1`, `CREDIT_CALL_BUDGET=0`; perform no live calls. New tests must work offline. Do not change defaults to make a test pass.
- Preserve current public routes and response state meanings. Add optional response metadata if necessary, with tests and a documented contract. Do not introduce a new state that requires a frontend rewrite without coordinator agreement.
- Keep explicit yes/no buttons functional. No worker typing is required for the main voice flow.
- Money is integer rupees. Day counts are exact supported half-day increments, not arbitrary floating-point values. Retain the documented half-up rounding convention for an odd rupee rate times half a day.
- Ledger corrections append VOID rows. No UPDATE/DELETE of entries except a full-profile purge. Preserve atomic WORK+PAYMENT batches and the existing hash-chain guarantee; do not overstate it as independent proof.
- Numbers may come from the current transcript or explicitly preserved earlier clarification evidence. A small documented set of defaults may be derived from context, such as today from a frozen server clock or one day from an explicit today-work cue. Defaults must be distinguishable from spoken values.
- New or corrected amounts must never silently inherit a previous rate, employer or payment.
- Worker-facing replies use Hindi templates. Never interpolate provider error bodies, debug data or generated free-form advice into a reply.
- Read relevant official provider docs before any provider-facing design. Do not guess fields. A mock transcript proves application behaviour, not speech support.

## Milestone 1 — characterize failures and publish the contract

Write focused failing tests for the actual gaps you identify before changing the relevant behaviour. Preserve all existing tests; improve assertions where needed without weakening the intended guarantee.

**Confirmed starting regression:** `fill_field(parse("आज शर्मा जी के यहाँ काम किया"), "rate", "दो-तीन सौ")` currently produces rate 100 with no missing fields and no flags. The clarification path drops the unrecognized range token and retains सौ. This was reproduced offline while preparing this packet; make it a failing regression before fixing it. Check the same bypass for employer, day and payment clarification, not just the initial utterance parser.

**Second reproduced regression from independent review:** `parse("आज शर्मा जी से पाँच सौ नहीं मिले")` currently proposes a positive PAYMENT of 500 without a flag. Negated/non-received payment language must never become an unflagged positive receipt. Preserve the full meaning or ask for clarification.

Deliver `docs/agents/agent1/contract.md` early, covering:

- typed parse operations and queries;
- numeric/date/employer evidence and provenance;
- persisted conversation states and transition table;
- clarification response shape;
- how safety questions differ from final save confirmation;
- stale/expired/replayed confirmation responses;
- the boundary the speech/evaluation agent can use for independently transcribed passes;
- compatibility with the existing frontend and `/api/confirm` body.

Keep this a short implementation contract, then proceed to implement it. Avoid designing a general workflow framework. Use existing conventions where they suffice.

## Milestone 2 — typed, grounded parsing and dates (P0.4/P0.5, G1/G4/G7)

Replace unconstrained dictionaries at critical boundaries with validated, discriminated operation models or equivalently strict validation. Validation must occur again before persistence, not only during parsing.

Track enough evidence to explain each rate, payment, day count and relative date: utterance ID, raw span or unambiguous normalized span mapping, parsed value and whether it is spoken, clarified or a permitted contextual default. Preserve raw transcripts; normalization must not make evidence unverifiable. Do not put transcripts into ordinary logs.

Requirements:

1. Retain every Appendix B number and the 0–99,999 round-trip property. Preserve spelling variants and fractional multiplier semantics exactly as specified.
2. Use complete token/span matching: partial substring matches must not turn an unrelated employer/cue into an amount or person.
3. Assign values to days/rate/payment by an unambiguous rule. When two assignments are plausible, ask instead of guessing. Detect extra or conflicting numeric mentions rather than dropping them silently.
4. Reject or clarify ranges, uncertain amounts, unsupported rupee fractions, negative amounts, non-finite values, booleans masquerading as integers and unbounded values.
5. Support payment-only and advance-only turns without inventing WORK operations. Negated payment phrases such as nothing received must not create a positive payment.
6. Freeze Asia/Kolkata reference time in tests. Correctly resolve today/yesterday/two days ago and recent weekdays. Reject future work and unsupported or older-than-31-day backfill. Do not mistake an explicit date's numbers for wage amounts.
7. Bound supported Hindi/Hinglish variation with fixtures. English-number/transliterated forms must have explicit tests and evidence-preserving normalization; unsupported forms should clarify. Do not claim general Hinglish ASR accuracy from generated fixtures.
8. Hours-based work, two employers, silence-like text, low content and unrelated chatter lead to a clear template response with no batch that could be accidentally saved.

## Milestone 3 — persisted conversation engine and source provenance (P0.6/P0.7)

Extract a cohesive conversation service if it makes the code easier to reason about; keep HTTP routes thin. Do not perform a broad cosmetic rewrite.

Implement and test the transitions for IDLE, field clarification, employer choice, safety question, final confirmation and undo confirmation. Internal state names may expand, but the UI must remain operable using the existing response states, captions and yes/no controls.

Requirements:

- Ask one missing field at a time, in the brief's order. An answer fills only that field. A new full instruction is recognized as a replacement or conservatively rejected; it must not become an employer name or a rate by accident.
- A balance query with an omitted employer must retain QUERY_BALANCE intent. Naming the employer next answers the query and never creates a transaction.
- Count consecutive failed clarification attempts correctly; two failures return to IDLE. Define/reset that count explicitly when progressing to the next field.
- Persist the complete pending interpretation and evidence across requests and restarts. A two-turn entry must preserve both original and clarification utterance/audio references. The ledger must not link an entire wage statement only to the final short rate clip.
- Keep five-minute expiry. An expired yes, an idle yes/no or replay of an old button must not revive a proposal.
- Preserve the existing decision that a different turn invalidates an earlier confirmation. Explain replacement in the worker's response. Never leave an invisible pending batch behind an unrelated error or query.
- Apply yes/no/गलत according to the pending state. A yes to a safety or employer question is not final permission to save; a yes to undo cannot confirm a pending new entry.
- A TTS failure can leave a readable confirmation caption, but must not commit anything or make the UI claim a voice read-back occurred.
- Retry of stored audio must not overwrite newer state, resurrect an obsolete batch or duplicate entries. Define the expected result when retrying after another successful turn.
- Keep utterance statuses, rejection/supersession/expiry and audit events consistent with the actual state transitions. Persist source filename metadata independently of parse output so retries do not lose it.

## Milestone 4 — safe employer resolution (P1)

Implement worker-scoped employer resolution with normalized names and aliases. Honor the brief's thresholds: clear matches at or above 90, confirmation candidates from 75 to below 90, otherwise a proposed new employer. Do not treat the first candidate in a tie as certain. Use exact normalized matches before fuzzy ranking.

Test Hindi honorifics, common spacing/nukta variations, similar names and short names. If exactly one active employer is a permitted default, read it back explicitly. With multiple employers and no clear name, ask.

New employers must not appear before the necessary confirmation. All lookup, alias and candidate queries are profile-scoped. A name belonging only to another worker must neither leak nor resolve across profiles.

If schema support is needed, deliver an explicit, idempotent migration for existing SQLite files and tests against both a fresh database and the previous schema. `metadata.create_all()` alone does not migrate existing tables. Do not break/rewrite historical entry hashes when adding metadata.

## Milestone 5 — plausibility and duplicates (P1, G3/G6)

Move the brief's bounds into typed configuration. Distinguish malformed values (reject/clarify) from unusual but possible values (additional explicit safety question).

- Daily rate outside 100–3,000; days outside 0.5–31; payment above 100,000; and overpayment beyond outstanding balance plus proposed earnings require the documented check.
- Define overpayment arithmetic using current active ledger totals, advances and proposed batch work, all as integer rupees.
- Detect the same employer/date/economic amounts within ten minutes. Include a combined WORK+PAYMENT batch, payment-only turns and half-day work in the policy. Define how VOID affects duplicate detection.
- Ask a distinct safety/duplicate question before the normal full read-back. A yes acknowledges the warning and advances to final confirmation; it does not write entries. A no discards safely.
- Advancing from a safety/employer question to final confirmation must invalidate the previous stage's button token. Issue a new batch/stage version through the compatible contract, so double-clicking an earlier yes cannot acknowledge a warning and immediately save the entry. The current request has only `batch_id` and `answer`; rotating the batch token is one compatible implementation option.
- If relevant ledger state changes while a batch is pending, re-evaluate or reject its stale safety acknowledgement rather than applying an obsolete decision.
- Publish a pure comparison/validation boundary for G2. Test that contradictory independently parsed passes cannot be approved by ordinary final confirmation. Keep main-app dual pass disabled until the speech owner's actual second-pass integration and complete gate are reviewed together; do not merely remove the startup guard.

## Milestone 6 — ledger-boundary validation and concurrency (P0.6/P0.7)

Treat the persistence layer as a last line of validation. A malformed stored payload, invalid operation kind, date, employer reference, day count or amount must not become a ledger entry even if upstream code is bypassed.

- Confirm the exact version and contents of the current pending batch, with profile ownership, expiry and gate acknowledgement checked transactionally.
- Two simultaneous confirmations must yield one commit. Confirm versus replace, confirm versus reject, and confirm versus void must each have a defined outcome without partial writes or competing chain heads.
- Do not rely exclusively on in-memory asyncio locks for transactional correctness. The supported deployment may remain one Uvicorn worker, but database-level invariants must survive competing Ledger instances against one SQLite file.
- Validate all operations before the batch is made final. A failure on a later operation rolls back the whole batch and any newly created employer.
- Prevent double VOID, VOID of a VOID, cross-worker VOID and stale undo references.
- Preserve hash verification for existing rows. If evidence references/schema evolve, version the canonical payload or store new metadata outside the old hash contract; never silently rehash user history.
- Preserve full-profile purge and signed-media invalidation behaviour. Avoid changing unrelated retention or media-service code.

## Milestone 7 — adversarial regression suite and handoff

At minimum, cover these scenarios with state, preview, ledger, evidence and audit assertions where applicable:

| Group | Required cases |
|---|---|
| Money | Every Appendix B example; day/rate/payment permutation; swapped cues; ungrounded injected operation; extra/conflicting amounts; fractional/negative/non-finite/boolean values |
| Dates | IST midnight boundary; yesterday/weekday; future date; >31-day backfill; explicit date numerals never becoming wage amounts |
| Clarification | Missing rate then amount answer; missing employer; balance query then employer; two failed answers; full new instruction mid-clarification |
| Provenance | Entry built from multiple recordings retains all sources; original raw transcript remains auditable; retry filename survives parse updates |
| Confirmation | Idle yes; stale/expired/replaced batch; repeated button; voice गलत while pending versus idle; mixed voice/button confirmation |
| Gates | 5,000/day; exactly 100 and 3,000 boundary rates; day limits; payment over balance; duplicate within/outside ten minutes; safety yes followed by final no |
| Employers | Exact/alias/fuzzy/tied/unknown name; one versus multiple active employers; second worker's similar name stays private |
| Ledger | Half-day odd-rate rounding; multi-operation rollback; advances and voids; double void; chain tampering and migration preservation |
| Concurrency | Double confirm from separate service instances; replacement racing confirm; reject racing confirm; separate workers remain independent |
| Failures | STT failure leaves ledger untouched; TTS failure shows a caption; retry after newer turn cannot resurrect old work |

Use property-based tests for meaningful invariants: active-earned minus active-received equals balance after sequences of work/payment/advance/void; no accepted write lacks the required current confirmation; one batch writes at most once. Include independent reference arithmetic rather than calling production balance helpers in expected results. Use reproducible seeds/clocks and bounded examples.

Run the existing full backend suite, new focused tests, Ruff, mock smoke, production frontend build and existing browser checks where the environment supports them. Report blocked commands and exact reasons; do not describe an unrun check as passing. Add contract-level tests for any new response metadata so the frontend owner can consume it safely.

## Commands and environment

From your worktree root, with dependencies installed in that worktree:

```powershell
New-Item -ItemType Directory -Path data -Force
.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=data/pytest-agent1
.venv/Scripts/python.exe -m ruff check backend scripts eval
.venv/Scripts/python.exe scripts/smoke_test.py
npm --prefix frontend run build
```

The temporary-test directory is disposable and must stay inside that worktree's ignored `data/`. Main browser tests use port 8001; coordinate or use an independent port/config override rather than killing someone else's process.

This Windows host has a known sandbox provisioning failure. Follow normal approval rules for failed commands; do not disable sandboxing or change machine security settings. `git -c safe.directory=<your-exact-worktree-path>` is a per-command workaround for an ownership mismatch. Do not use a wildcard global trust exception.

## Deliverables and definition of done

1. Implemented code with small, coherent commits after a reviewed baseline exists. Do not merge your own branch into the coordinator branch.
2. `docs/agents/agent1/contract.md` with final interfaces/state transitions and any frontend coordination required.
3. `docs/agents/agent1/verification.md` with commands, actual outcomes, scenario coverage and limitations; map tests to AT-1/3/4/5/6/7/8/9/10/11/12 where relevant. Explicitly distinguish offline coverage from the unperformed real-audio portions.
4. Any migration and compatibility notes, with verification that existing history/chain and profile data survive.
5. `docs/agents/agent1/HANDOFF.md`: branch/base/commit IDs, files changed, behaviour before/after, interfaces, risks, unfinished items, suggested follow-up and exact review order.
6. A short final message to the coordinator naming the deliverables and the tests that actually ran.

The assignment is done when the implemented scope passes its adversarial tests and the current UI still works through the supported contracts. If a genuine external blocker exists, finish independent pieces and document the narrow blocker. Do not stop merely because implementation is complex, and do not manufacture live-provider evidence to claim completeness.
