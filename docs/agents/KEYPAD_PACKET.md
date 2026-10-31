# Keypad fallback: focused agent assignment

You are helping the Hisaab coordinator. This is a smaller assignment than Agent 1's
speech evaluation. Read this packet and listed source before proposing changes.
You are a WEB agent with no repository or terminal access. All authoritative source
is embedded in the numbered upload attachments. Return a narrow implementation
proposal with exact diffs in your response; the coordinator reviews, tests and
applies it. Do not claim commands or tests were executed. Do not ask to access
local paths. If a required source is absent, name it precisely and continue work
that does not depend on it. The human will save your response as
Responses_Keypad/KEYPAD_RESPONSE.md. Existing frontend ownership rules describe
repository editing; you are returning proposals only, so do not create worktrees.

## Product and current state

Hisaab is a Hindi daily-wage ledger: voice -> parser -> missing-field clarification
-> employer identity -> plausibility -> duplicate warning -> full readback -> final
yes -> atomic ledger write. Stages appear only when required. Work, payments and
advances use whole rupees. Every worker sentence uses a deterministic template.
SQLite has append-only financial entries, void corrections and an integrity chain.
Owned original recordings and ordered clarification/acknowledgement sources are
revalidated before preparing and confirming a batch. Mock default is enabled and
outgoing HTTP-attempt budget is zero. Existing offline suite: 566 passed, 5 skipped.
Statement PDFs and sharing already exist; do not rebuild them. Real speech quality,
physical Android and deployment remain unverified. Agent 1 owns evaluation work.

## Read in this order

1. AGENTS.md, docs/STATUS.md and frontend/AGENTS.md. The product scope and
   visual constraints relevant to this task are summarized above and below.
   Preserve the existing worker style; no landing or branding redesign.
2. backend/app/main.py (utterance, clarification, confirmation and reply paths),
   backend/app/api/schemas.py, backend/app/api/locks.py.
3. backend/app/nlu/parse.py, backend/app/nlu/grounding.py,
   backend/app/nlu/templates_hi.py and backend/app/nlu/numbers_hi.py.
4. backend/app/ledger/service.py: read its state, source replay, prepare and
   confirm methods;
   backend/app/ledger/models.py, provenance.py and validation.py.
5. frontend/src/worker/App.tsx, frontend/src/api.ts,
   frontend/src/strings.hi.ts, frontend/src/worker/style.css.
6. backend/tests/test_grounding_api.py, test_grounding.py, test_provenance.py,
   test_api.py, test_employer_api.py and frontend/e2e/session-safety.spec.ts
   if present. Locate session privacy tests with rg if the name differs.
   Read frontend/package.json and frontend/playwright.config.ts for exact commands.

## Narrow scope

Allow a worker to TYPE the single currently requested missing daily rate or
payment/advance amount for an existing incomplete ADD_ENTRIES turn. Offer a
manual keypad button during these eligible clarifications; automatic display after
failures is optional and must not reset the existing clarification retry rules.
Whole positive rupees only; no decimals, days, dates, employers, new entry form,
editing a complete proposal, piece-rate, salary, pay-type routing or generic chat.

Return a short design first, then complete small new modules and narrow diffs.
Identify the actual pending field names from source. Never infer them from prose.
If honest typed provenance needs more than a small additive extension, stop after
an exact implementation plan and explain the minimal contracts to approve. Do not
make the feature appear implemented by weakening grounding.

## Integration requirements

- Authenticated endpoint accepts only current pending clarification identity,
  expected field and digit string. Server validates ASCII digits, length, positive
  value, existing financial bounds, profile ownership, stage and expiry BEFORE
  changing state. Reject booleans, floats, exponent/sign/whitespace syntax and
  unknown fields. No HTTP endpoint may write financial entries here.
- Bind input to an opaque server-issued clarification revision; stale tabs, delayed
  requests, other profiles, replacement utterances and replays must fail closed.
  Reuse profile locks and recheck current state after acquiring the lock. Preserve
  original recording date context rather than using the typed submission date.
- Existing G1 replay expects owned audio transcripts. Typed input therefore needs
  an explicit durable provenance record with origin KEYPAD, field, canonical
  value, worker and proposal binding. It must never invent audio/transcripts,
  skip source checks, use an ungrounded seed-operation path or treat client fields
  as authoritative. Revalidate numeric field/order at prepare AND final confirm.
  Additive provenance schema only if justified; no financial hash canonicalization
  change, rehashing or destructive migration. Existing audio playback stays real.
- Preserve missing-field order and all employer/plausibility/duplicate stages.
  Typed submit creates a fresh proposal/readback, never a financial write. Final
  yes is still required. No means discard. A typed correction cannot acknowledge
  a warning or serve as final yes. Never recycle an old batch ID.
- Frontend uses a labelled, large digit input/pad, clear/backspace/cancel, rupee
  preview, focus handling and disabled submit during request. All Hindi copy lives
  in strings.hi.ts; all spoken readback stays in templates_hi.py. Reuse the current
  visual style, reduced motion and 56px touch targets. No landing-page changes.
- Bind UI and requests to profile/clarification revision. Session loss, navigation,
  new turn, cancellation or state change clears digits and invalidates responses.
  Do not leak amounts into URLs, logs, analytics or service-worker caches. No
  secrets, new global dependencies, direct ledger browser writes or fake success.

## Verification proposal (mark UNRUN)

Provide focused tests for: valid rate and amount clarification produce zero entries
until final yes; exact saved money; unsupported fields; malformed numeric types;
foreign/expired/stale/replayed clarification; typed-provenance tampering rejected
at final confirm; replacement turn invalidation; No cancellation; restart persists
valid provenance; keypad cannot bypass identity/G3/G6; old voice-only cases intact.
Frontend coverage should include amount entry/readback/final confirm, cancel,
double-submit and profile change while request is in flight. Reuse existing tests
and deterministic mocks. List exact offline commands without claiming execution.

## Change boundaries and response

Do not touch provider clients, config, eval/, scripts/prepare_agent1_speech.py,
Agent1/, landing page, PDF renderer or unrelated agent responses. Keep new code
small and isolated. Prefer existing services with narrowly factored adapters over
copying the entire conversation handler or generalizing the whole app.

Return: files read; current contract findings; design and migration rationale;
complete new files plus narrow diffs against current source; focused tests UNRUN;
exact commands; acceptance checklist; limitations. If response limits approach,
finish a file and checkpoint completed/remaining paths. No repeated whole files.
