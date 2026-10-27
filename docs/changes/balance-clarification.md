# Complete balance-query clarification — 2026-10-27

P0.6/P0.7 conversation task completed. Agent 1's useful Package B ideas were
implemented as current-source edits, not applied as its malformed unified diff.
The reserved-token honorific rejection from that proposal was not copied.

## Worker-visible behaviour

With multiple employers, `कितना बाकी है` now persists QUERY_BALANCE and asks
`किसका हिसाब बताऊँ?`. A worker-owned employer name answers the original question
and explicitly returns persisted state to IDLE. No employer, wage entry or save
confirmation is created by answering a balance question.

Exact normalized names take priority. Optional terminal `जी` omission and simple
trailing postpositions are accepted only when they resolve uniquely. Thus distinct
employers `राम` and `राम जी` keep their exact-match priority; unknown names,
substrings and tied candidates ask again. Long exact known names are supported.
Only the worker's own employer list is supplied to this clarification resolver.

Two failed answers clear the pending state and payload. A valid answer after one
failure can still complete the query. Existing five-minute expiry remains in effect;
expired/idle yes cannot write. A query with no employers returns the empty-record
answer immediately instead of asking an unanswerable employer question.

A new query (including one still needing an employer), all-balances command, undo
request or complete new add instruction can replace an older clarification.
Recognized commands are not accepted as literal employer names. Previous final-save
tokens remain invalid when replaced by a query. ADD and undo replacements still
need their existing explicit confirmation before any ledger change.

Large balance totals outside the current spoken-number renderer's range retain an
ANSWERED response and numeric balance snapshot, with a Hindi screen-reading caption.
The same helper is used by utterance queries and GET /api/balance. Speech errors do
not leave a successfully answered query stuck in employer clarification.

## Verification

- **218 backend tests pass**, including 33 new focused clarification cases.
- Desktop and phone worker flows, production frontend build, Ruff and mock smoke
  pass. No new dependencies, routes, response state values or schema migration.
- Coverage includes exact `जी` names, honorific omission, suffix punctuation, long
  names, ambiguous/foreign names, unchanged ledger counts, persisted IDLE, the next
  turn, command replacement, failure/reset, expiry, stale save tokens and large totals.
- Independent read-only review found no blocking regression in the scoped flow;
  its suggested exact-name and resolved-question API checks were added.

Strict ledger validation, authoritative undo, recording retention and expired-audio
retry are preserved. Agent 2's frontend worktree was not changed. No live Gnani
calls, physical-phone measurements or public deployment were made.

## Remaining limitations

The **initial-utterance** `_employer()` parser still has its previously documented
substring/fuzzy resolution limitations; this change tightens the clarification
answer resolver, not every employer extraction path. Full fuzzy matching, durable
multi-recording evidence and staged financial gates remain separate tasks.

The Docker preview must be rebuilt to load these source changes:
`docker compose up -d --build`. External Agent 1 snapshots also predate this work;
do not reapply older query/ledger replacements over it.
