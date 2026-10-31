# Agent 1 Keypad Part A: backend typed clarification

You are a WEB agent with no terminal/repository access. Read ALL numbered uploads.
Use their current complete-file snapshots, not earlier Speech or keypad attachments.
Return code proposals in chat; coordinator integrates and tests them. Tests and
commands MUST be marked UNRUN. No provider calls, deployment, dependencies or
terminal access assumed. User already authorized this feature and additive typed
provenance; do not stop for routine contract approval.

## Assignment and current baseline

Complete the backend for entering a missing DAILY rate or PAYMENT/ADVANCE amount
as whole positive rupees. This is Keypad Part A. Frontend Part B will be packaged
AFTER backend integration, using actual accepted endpoint contracts. Do not deliver
frontend code now. Speech B1 and B2 are complete: 586 backend tests passed, 5
skipped; 15 real-API offline replay scenarios passed. This is not live accuracy.

NO keypad application code from the earlier agent was integrated. Its useful
analysis was reviewed, but it left backend provenance as a plan and supplied unsafe
numeric sanitization. You must deliver COMPLETE new modules and exact applicable
narrow diffs, plus real backend tests. No sketches, ellipses, invented symbols,
undefined classes or changed original context. Do not repeat the earlier approval
request. Coordinator will handle frontend integration after this part.

## Product flow and scope

Voice -> parse -> missing fields in order -> employer identity -> plausibility ->
duplicate -> FINAL full-entry readback -> explicit yes -> atomic ledger write.
Stages appear as needed. Typed submit must never acknowledge a warning or final
confirmation, create an employer or write financial entries. Preserve original
speech/source date context. WORK/PAYMENT/ADVANCE/VOID only. No pay types, paise,
days/date/name keypad, generic entry form, editing completed proposals or new parser.

Owned audio transcripts and ordered sources are replayed at prepare and confirm.
entry_sources currently references utterances; its source dictionaries have exact
shape. Typed input MUST NOT invent audio/utterance/STT rows, reuse an ungrounded
seed-operation path or disable G1. Financial hash canonicalization stays unchanged.

## Required contracts

1. Strict API request: opaque current clarification revision, actual pending field
   (rate/amount), digit STRING. Whole positive ASCII integers 1..999999999. Reject
   bool/numbers/floats/null, signs, spaces, decimals, exponents, leading zero and
   oversized strings; no silent stripping, truncation or coercion. A pure validator
   also enforces this bound when called directly. Only fill the first actual missing
   field in unflagged ADD_ENTRIES. Preserve already populated values and reject
   unsupported operation kinds. No immutable original amount may be overwritten.
2. Server-issued clarification revision and durable typed evidence. Prefer additive
   keypad_inputs plus entry-to-keypad links outside financial hashes. Bind input to
   worker, original statement, exact issued clarification/field, canonical value,
   ordered clarification step and lifecycle status. Record issuance/acceptance in
   authoritative storage so replay does not just trust client payload or a
   self-recomputed digest. Plain SHA256 is an integrity binding, not authentication
   against DB compromise. Explain the trust boundary accurately.
3. POST /api/clarification/keypad uses existing profile lock, then rechecks owned
   pending state/revision/expiry inside ONE BEGIN IMMEDIATE transaction. Consuming
   revision, saving typed evidence and creating next state/proposal are atomic. A
   stale/replayed/foreign/wrong-field request fails closed without persisted rows.
   Narrowly factor prepare into a connection-sharing helper if needed; public
   voice/seed contracts stay compatible. Do not nest SQLite write transactions.
4. Clarification replies expose keypad:{field,revision} only when actually eligible.
   If more fields remain, issue a fresh revision; otherwise produce a fresh batch
   and the normal stage reply. Preserve clarification retry counts deliberately.
   Unknown/malformed request fields return sanitized errors without echoing digits;
   old routes retain their validation handler behavior. Do not collapse arbitrary
   internal errors into a misleading stale response or leak exception text.
5. Replay interleaves speech and typed clarifications in their exact chronology.
   Count ALL non-stage clarifications, including spoken employer/days. No gaps,
   duplicates or reordering. Reconstruct missing-field sequence and original IST
   date; check authoritative issued field/revision/lineage and exact typed value.
   Validate at prepare AND every stage/final confirmation. Carry typed provenance
   through all voice continuations, further keypad steps, warnings and restart.
6. Include typed evidence in stage acknowledgement binding and chain checks.
   Changing typed ids, fields, order or value after an acknowledgement must reject
   final confirm. Legacy voice-only payloads default to empty typed evidence and
   continue to work. Never rehash historical entries or require schema rewriting.
7. Replacement, No, expiry and obsolete proposals reject their typed rows; final
   commit marks and links them atomically. Purge removes links before parent rows.
   Owned export includes honest typed evidence; audio playback remains only actual
   recordings. Keep foreign profile isolation. Missing/expired evidence cannot
   authorize a write. Review all _state/state/prepare/confirm/export/purge paths.

## Evidence and references

Read AGENTS.md, current STATUS and keypad-review.md first, then main.py, schemas,
locks, service.py, models/provenance/migrations/hashchain/validation/gates, grounding,
parse/fill_field/missing_fields, templates and existing API/grounding/provenance
regressions. All are supplied. Backend/pyproject and ruff.toml show commands/style.
Runtime B2 is read-only and not required to implement this endpoint. Do not redo
speech model selection, providers, configuration, eval CLI, landing, PDF or frontend.
No .env secrets or real data are included. Mock defaults and zero budget remain.

## Tests to deliver (UNRUN)

Meaningful real-API tests must show: rate/amount typed submit writes zero entries
until FINAL yes; exact amounts/balances; source date across midnight; mixed
voice->keypad and keypad->voice (multiple missing fields); preserved populated fields;
identity/G3/G6 still happen; button No rejects evidence; foreign/stale/replayed/
expired/wrong-field requests; record/payload tampering rejected at final; restart;
rollback on failed prepare; no partial typed rows; complete export/purge; startup
with old database and unchanged voice-only tests. Include malformed numeric schema
and direct-validator cases, 422 body redaction and unknown fields. Do not weaken
existing tests. Synthetic fixtures only. Explain migrations and rollback behavior.

## Output / interruption discipline

Begin with a short exact public-contract summary. Then complete new small modules
and exact diffs in real fenced code blocks with paths OUTSIDE blocks. All imported
symbols must exist. Audit types, constructor kwargs, return shapes and async usage
against the supplied source before answering. Do not guess prior context or return
annotated pseudo-hunks. Keep implementation focused; no generalized framework.

Deliver in bounded replies: validator/schema/models/replay changes, then ledger/API
and tests, stopping ONLY at complete-file/diff boundaries. At each stop list exact
completed paths, remaining paths and public contracts already chosen. Wait for
'continue' rather than truncating a file. Subsequent responses MUST reuse those
interfaces; no alternate implementation with mismatched symbols/schema.

Human saves first response as Responses_Agent1/KEYPAD_PART_A_RESPONSE.txt.
Continuations: Responses_Agent1/KEYPAD_PART_A_CONTINUATION_01.txt, etc.
Part B frontend must wait for coordinator's accepted backend packet.
