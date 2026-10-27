# Agent 1, round 2, part 1: safe employer identity and conversation resolution

You are the external web AI implementation adviser for Hisaab. This is a
substantial backend implementation assignment, not another general review. The
coordinator will apply and verify your returned code. Complete Part 1 in this
response; Part 2 has its own source refresh and assignment.

## Execution and source authority

- You can read only the attached single-file snapshot. You cannot inspect the
  repository, run commands/tests, change files, create commits or call providers.
  Label every proposed test and command **UNRUN**. Never report a pass count as
  your own result. The coordinator's recorded results are historical evidence.
- Read the assignment, snapshot inventory/SHA256 hashes, root AGENTS.md, current
  STATUS/DECISIONS, build brief, then supplied source. Actual attached content
  takes precedence over the recorded Git base when the snapshot includes local
  uncommitted work. Do not use an earlier response or packet as replacement code.
- The build brief's employer paragraph is currently in section 6.3; number
  grammar is in 6.2. **G4** is missing-field questioning; **G5** is read-back and
  explicit final consent. Employer-identity acknowledgement is an additional
  step, not a renamed G5 and not permission to save.
- G1 transcript-number replay is being completed by the coordinator before this
  snapshot is generated. Inspect its actual module/call sites. Preserve it and
  identify any exact adapter changes your employer work requires.
- If a needed file is absent/truncated or a hash/context differs, list that
  dependency precisely. Continue independent pure-module/test work; do not
  invent unseen function bodies or silently use old source.

### Current G1 contract to preserve

`Ledger.prepare` persists an explicit `input_mode` (`speech` or `internal`). Do
not downgrade a speech proposal to `internal` to get around validation. Speech
replay loads ordered **STATEMENT + CLARIFICATION** utterances and reconstructs
exactly the next missing field, anchored to the first recording's creation time
in IST and employers existing by that timestamp. Actual final voice yes is
appended as **CONFIRMATION only after replay**. Inspect the supplied code for
exact signatures rather than inventing parameters.

Identity acknowledgements need distinct validated metadata/roles bound to their
worker and current proposal; never append an administrative yes as ordinary
numeric CLARIFICATION. Return the explicit shared adapter contract and any
required provenance role/schema-helper changes, with complete validation/tests.
Neither operation/evidence booleans nor a claimed role alone proves an identity
decision was acknowledged.

## Scope and boundaries

Implement deterministic employer extraction/resolution, safe supported-language
normalization and the identity/new-employer acknowledgement conversation. Cover
initial statements, employer-only clarification, balance queries, replacement
turns, expiry and subsequent unrelated turns. Keep the changes cohesive.

Prefer a small pure module such as `backend/app/nlu/employers.py`, focused tests
and narrow adapters in the existing parser, templates, conversation/ledger
service and main API. Pure resolution receives only the current worker's
candidate IDs/names and returns a structured decision; it neither queries the
database nor writes an employer. If rapidfuzz is absent from the supplied package
manifest, propose its minimal dependency change and explain the chosen scorer.

Do not replace whole `main.py` or `service.py`, refactor unrelated code, change
canonical entry/hash fields, rewrite history, weaken existing tests or remove
provenance/migrations/retention/query clarification. Do not edit frontend,
provider clients, PDFs, deployment, infrastructure, secrets or evaluation metrics.
No new provider, live calls, Odia, Evon or LLM fallback. Keep mock mode and zero
live-call allowance. English-number support remains outside this assignment.

## Required resolution behaviour

1. Extract complete employer mentions using the supported Hindi/Hinglish
   patterns and token-aware boundaries. A known name `राम` must not match inside
   `आराम`, `परशुराम` or a longer unrelated name. Hindi combining marks must not
   be split by an assumed ASCII word-boundary rule. Preserve useful multiword
   names instead of always taking the final word before a cue.
2. Exact complete normalized matches take priority over optional honorific
   aliases and fuzzy candidates. If `राम` and `राम जी` are distinct saved names,
   each exact name remains selectable. Remove only a recognized trailing
   honorific token for an alias comparison; never collapse distinct IDs or
   choose arbitrarily when an alias matches several candidates.
3. Follow the brief's fuzzy bands on normalized Devanagari: a **unique** score
   `>= 90` auto-matches; `75 <= score < 90` asks whether the candidate is meant;
   `< 75` proposes a new employer and asks for acknowledgement. Define scorer,
   deterministic ordering and ties. Equal best scores or duplicate normalized
   names require clarification, including at a high score. Do not use an
   unsafe arbitrary first candidate or partial/token-set match of a short name
   against a substantially different longer name.
4. A clearly spoken unknown employer must not silently become the worker's only
   known employer. The sole-employer fallback applies only when no employer was
   spoken, and the name must appear in the final read-back. Define "active" from
   fields that actually exist in the supplied model; do not invent archive flags.
5. Distinguish overlapping mentions of the same name from genuinely different
   employers. Two actual employers in one financial utterance must ask the worker
   to say them separately. Never split the money silently between them.
6. Balance queries resolve only worker-owned existing employers. They must not
   propose/create a new one or leave a financial identity acknowledgement pending.
   Preserve exact-first honorific handling and the already implemented query
   cleanup, two-failure reset and next-turn behaviour.
7. Support only an explicit, small vocabulary of normalization aliases for
   already-supported cues/spellings. Use token/phrase boundaries. A term such as
   `payment` or `advance` may normalize to its supported cue; arbitrary name
   translation, phonetic guesses, numeric invention and broad transliteration are
   forbidden. Preserve originals for display/provenance where appropriate.
   Document unsupported forms and request repetition instead of guessing.

## Conversation and final-consent contract

Return a small interface/state table before code. Include exact structures for
`exact`, `auto_match`, `candidate_question`, `new_name_question`, `missing` and
`ambiguous`, with candidate IDs, original/display text and a reason. State how
the adapter distinguishes an absent name from an unresolved spoken name.

- A yes to candidate identity or a new name acknowledges **only that identity**.
  It cannot create an employer or entry, emit a final-save audit, or also accept
  the final read-back. After identity/missing fields are resolved, present the
  complete financial read-back and require a separate yes under G5.
- A no must have a defined safe continuation: ask for the name again or discard
  the proposal. Never interpret it as approval for a different fuzzy candidate.
- Preserve G4: ask one missing-field question at a time, employer first, then
  amount, days, rate. Identity acknowledgement is not a numeric-field answer.
- Give each acknowledgement/read-back generation a fresh server-generated
  batch identifier. A repeated HTTP yes or an old button must not advance the
  next stage. Use worker-owned persisted state, expiry and transaction checks;
  caller-supplied `acknowledged=true` is never authoritative.
- Unknown/new utterances replace old proposals safely; `गलत` is no while any
  confirmation question is pending and undo only in the appropriate idle flow.
  Preserve all accepted source recordings and reject abandoned ones without
  downgrading an already COMMITTED source.
- Current frontend buttons appear for public `state="AWAITING_CONFIRM"` with a
  `batch_id`, and post only `answer="yes"|"no"`. Keep that contract. Internal
  stage/state metadata may be added, but do not require a new frontend endpoint,
  mandatory answer shape or unhandled public state to make a safety step usable.
- G1 replays numeric STATEMENT/CLARIFICATION turns. An identity yes/no must not
  be appended as an ordinary numeric clarification. Specify the smallest safe
  acknowledgement-source adapter against the actual supplied G1/provenance
  modules. Any role extension needs complete validator, replay, ownership,
  status, retention, export and regression handling; do not merely invent a role
  string. Validate identity acknowledgements against the exact current candidate
  and proposal, including their recording IDs/hashes when spoken.
- A pending proposal is not trusted solely because it contains an employer ID.
  Revalidate ownership and the bound identity decision before final writes.
  Never create an employer until every operation and all required stages pass in
  the final atomic transaction. Preserve append-only VOID confirmation.

## Required test code and measurable acceptance

Provide complete, deterministic pytest code with imports/fixtures and frozen IST
clocks. These are proposed tests, **UNRUN** by you. Existing baseline tests may
need intentional new-stage assertions; explain each such change rather than
deleting assertions or exempting existing fixture employers from the policy.

The returned package must cover at least:

- Complete-word vs substring names; multiword names; two real employer mentions;
  exact `राम` versus `राम जी`; unique alias and colliding aliases.
- Fuzzy boundary cases at 90, just below 90, 75, just below 75, tied high scores
  and deterministic candidate ordering. Stub scorer output for exact threshold
  tests and include realistic string cases separately.
- Unknown spoken name with one existing employer, versus no spoken name with
  zero/one/several known employers. Cross-worker candidates never resolve.
- Supported cue aliases, punctuation/Unicode normalization and unrelated text
  that must not be rewritten. Unsupported numbers remain rejected/missing.
- Yes/no identity paths: zero employers/entries before final G5 yes; no implicit
  save; independent identity and final-save IDs; stale/repeated yes rejected.
- Missing employer followed by numeric fields across multiple recordings, and
  identity acknowledgement that does not become numeric replay input.
- Replacement, expiry, restart, two invalid name answers, voice/button parity,
  forged candidate/owner/acknowledgement and rollback without partial employer
  creation. Check source IDs independently, not the same response twice.
- Successful balance clarification followed by an unrelated add/query; no new
  employer, stale pending state or inherited acknowledgement.

Acceptance: each listed branch has an explicit expected result; final writes
remain atomic and require the current full read-back's yes; all source/hash,
grounding, profile isolation and historical-integrity guarantees are preserved.
Do not fabricate speech accuracy, benchmark or executed-test outcomes.

## Return in this exact order

1. **Snapshot acknowledgement:** base, supplied-file hashes used, missing context
   and any contradiction with old responses. List actual changed/new paths.
2. **Small contract and state table:** resolver decisions, request/response
   compatibility, stage transitions, source/replay handling and expiry policy.
3. **Implementation:** complete new modules; complete replacement functions with
   necessary imports, or valid narrow unified diffs anchored to this snapshot.
   No pseudocode, ellipses, omitted branches or full large-file replacements.
4. **Proposed tests — UNRUN:** complete files, explicit expected outcomes and
   an integration checklist. Include the existing test changes required by the
   extra acknowledgement stage.
5. **Compatibility notes:** dependency/schema needs (prefer none beyond the
   required scorer), G1 adapters, API/provenance/hash impacts, unresolved issues
   and commands for the coordinator to run, all labelled UNRUN.
6. **Part 2 handoff:** exact interfaces it should consume and what the coordinator
   must include in a refreshed snapshot after accepting this package. Do not
   implement Part 2 against your own unaccepted hypothetical modifications.
