# Keypad follow-up: complete the backend and correct the proposal

You are the SAME web agent continuing KEYPAD_RESPONS.txt. All seven original
UPLOAD_01.md through UPLOAD_07.md attachments remain authoritative for application
source; coordinator has integrated NONE of your proposed keypad code. Do not
repeat inventory, pure module, UI, or prior tests unless correcting a specific file.
Return complete new modules and executable narrow diffs, not pseudo-hunks with
ellipsis or prose inside a code patch. All tests remain UNRUN. No terminal access
is expected. Human saves response as Agent_Keypad/KEYPAD_FOLLOWUP_RESPONSE.txt.

Coordinator review accepts the GENERAL additive typed-provenance design C1-C5.
The user already authorized this feature. Complete implementation now; no further
approval gate for these routine contracts is required. This approval does not
permit bypassing grounding, live calls or changing financial hash payloads.

## Backend completion

Implement models.py, service.py, grounding.py and main.py changes, typed links,
source replay, purge/export/lifecycle behavior and meaningful backend API tests.
The UI/validator-only submission is not a working feature. _prepare_in is a narrow
transaction-sharing refactor; preserve public prepare behavior and avoid a second
SQLite transaction inside submit_keypad. Validate strict input before mutation,
then recheck owned state/revision/expiry under the existing profile lock and one
transaction. Any failure rolls back typed rows and state together. Endpoint must
not consume or acknowledge a final or warning batch.

C1-C5 need these refinements:
1. Carry typed_inputs through EVERY continuation and replacement path, including
   voice after keypad, keypad after voice, failed clarification, multiple missing
   fields, identity/G3/G6 acknowledgement, final yes/No, expiry and restart. Dropping
   it from handle() while adding the next audio source breaks mixed replay.
2. Define step unambiguously as chronological position across ALL non-stage
   clarifications, including spoken employer/days, not just numeric ones. Rebuild
   known audio order and place validated typed steps exactly once, no gaps or
   duplicates. Do not reorder by timestamp where sequence is available. Current
   source type/ownership checks remain in force.
3. Bind submitted value to actual replayed missing field and original statement
   date context. Validate canonical positive integer <=999999999 at EVERY entry
   point, including apply_typed_value called directly, and on stored-row replay.
   Reject bool, float, oversized integers and unsupported operation kinds. Preserve
   understood values: do not overwrite already populated rate/amount fields when
   only another operation is missing that field. If production fill_field differs,
   keep keypad behavior explicit; do not silently rewrite voice semantics.
4. Treat a plain SHA256 record_digest as an integrity binding, not authentication
   or proof against database compromise. Replay must still verify owner, source,
   original issued revision, field, step, status and stage lineage. Explain how the
   original revision can be checked later after the current state revision changes.
   Merely comparing a value to its self-recomputed hash is insufficient provenance.
5. Update typed-row statuses only for active provenance carried by a valid next
   state; superseded/expired/No must reject them, final commit marks+links them
   atomically. Purge link rows before parents and include typed provenance in owned
   export without adding fake audio URLs. Ensure primary speech remains retained
   according to existing policies; expired evidence cannot authorize confirmation.
6. Test old database startup and legacy voice-only pending/stage payloads. Creating
   additive tables must not rehash old entries. New typed payload fields must be
   bound at every stage and rejected if changed after acknowledgement.
7. Fix keypad_offer: offer only for unflagged eligible ADD_ENTRIES with valid owned
   pending sources and actual first missing field. Preserve voice retry count and
   five-minute expiry rules deliberately; reject stale revision at submit.
8. HTTP validation: implement the error handler with actual imports, do not echo
   malformed submitted digits; preserve other routes' handlers. Do not classify
   all server ValueErrors as stale input or expose internal exception strings.

## Corrections to already delivered files (return narrow corrected diffs)

- Keypad.tsx clean() silently transforms pasted money: 5.5 -> 55, -5 -> 5,
  1e3 -> 13, and truncates oversized values. REJECT invalid edits/pastes with a
  deterministic Hindi validation message. Do not strip punctuation/signs or
  silently truncate a number. Clear/backspace may produce the empty draft. Preview
  must represent exactly what will be submitted. Avoid duplicating digit parsing
  rules inconsistently between keyboard and digit buttons.
- App.tsx submitKeypad catch mutates state on request_409 without first checking
  current(context). Guard ALL success/error/finally updates by current session and
  originating revision/request identity. An old request's finally must not release
  a new session's in-flight ref. Invalidate digits/offers on navigation away as
  well as session/new-turn changes; don't rely on profileToken+revision key alone.
- Replace the Turn type pseudo-diff containing '...' with a real context-matching
  change. Include full compilable endpoint/helper changes instead of annotated
  sketch hunks. Imported names and return values must match attached code.
- Mocked UI tests do not establish backend grounding. Add real API path tests for
  both rate and amount, mixed voice/keypad replay, cancellation, expiry, restart,
  cross-profile replay, typed record/payload tampering, identity/G3/G6 before final,
  exact saved balances, no financial rows before yes and complete profile purge.
  Add invalid-paste cases and late old-session 409 browser coverage. Existing voice
  regressions must remain intact. Document root commands from actual pyproject and
  Playwright config rather than guessing cwd.

## Output boundaries

Deliver backend modules/diffs and backend tests FIRST. Complete each file before
limits, then checkpoint completed/remaining paths. Deliver frontend corrections
in the next continuation if necessary. Do not repeat your full earlier response.
If one factual dependency is missing, identify its exact symbol/path and continue
independent files. No live provider calls, eval/config/provider/landing/PDF edits.
