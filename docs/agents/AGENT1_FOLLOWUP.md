# Agent 1 follow-up: two integration-ready backend patches

You are continuing your external read-only review of Hisaab. Your first response
provided valuable findings, but its proposed replacements are not safe to apply
as a unit. This assignment asks you to correct that by delivering two focused,
complete patch packages against the **fresh source snapshot attached below**.

## Source authority and execution limits

- The current checkout, not your previous replacements, is the source of truth.
  The packet records its Git commit and SHA256 for each attached file. Some
  documentation is newer than that commit; actual supplied content takes priority.
- Your previous proposed code has **not** been installed in the project.
- You cannot access the repository, execute commands or edit files. Do not say
  tests, patches, migrations, syntax checks or commits have run when they have not.
- The implementation agent will apply your suggestions in isolation, inspect
  the diff and run the actual checks before accepting them.
- Default mock mode and zero live-call allowance stay unchanged. No frontend,
  Odia, Evon, live provider or infrastructure changes. Agent 2 owns the frontend
  on a separate branch; your changes must preserve its existing API contract.

## Corrections required from the first response

Read `docs/agents/AGENT1_RESPONSE_TRIAGE.md` in the fresh packet. Address these
shortcomings explicitly before presenting new patches:

1. Your proposed concurrency test has a syntax error: the function name contains
   a space. Provide valid Python and complete imports/fixtures in every new test.
2. Your proposed `main.py` replacement removes newer recording retention and
   expired-audio retry handling. Both are implemented now and must remain intact.
3. Your overpayment calculation exempts zero/negative available balances. This
   needs correction in a later gate package, not silent inclusion in these patches.
4. Recording evidence and safety acknowledgements are not trustworthy merely
   because dictionaries contain them. Do not claim you completed grounding or
   transactional gate binding without enforcing and testing the correspondence.
5. Your balance clarification answer leaves the old state pending. Test the next
   unrelated turn after a successful answer, not just the answer itself.
6. Your provenance test checks the same response ID twice. Actual provenance
   tests must independently identify both distinct uploaded utterance records.
7. Separate work duration from backfill age, freeze test clocks consistently and
   do not exempt first-employer confirmation merely to preserve old assertions.

The ambiguous-range and negated-payment bugs have already been conservatively
fixed in current code. Preserve those changes and their regression tests.
Current recorded baseline: **91 backend tests**, two browser flows and lint pass.
These results belong to the implementation agent's prior runs, not your review.

## Package A: strict validation at the transactional ledger boundary

Deliver a narrow patch for ledger operations and focused regression tests.
You may add a small validation module under `backend/app/ledger/` and modify
`service.py` where needed. Prefer no schema changes for this package.

Required behaviour:

- Validate every proposed WORK, PAYMENT and ADVANCE operation without coercing
  malformed data. Reject booleans as numbers, fractional/string rates, fractional
  rupee payments, NaN/infinity, unknown kinds and missing fields.
- Days must be a finite positive supported half-day increment. Distinguish an
  invalid increment from a large duration requiring a future plausibility gate.
  Do not equate 35 days of work with a work date 35 days in the past.
- Rates and received amounts must be positive integer rupees. Preserve current
  half-up rounding for half a day at an odd integer rate.
- Employer must be a nonempty string. Do not create an employer until the entire
  batch has passed validation. Do not implement fuzzy matching or new-employer
  confirmation here.
- Work dates must have a canonical ISO-date representation. Enforce the brief's
  no-future and maximum-31-day-backfill rule using an explicit Asia/Kolkata clock.
  Clearly document the clock used when a pending batch crosses midnight.
- Validate at preparation and revalidate the stored payload inside confirmation's
  transaction. A tampered/malformed persisted proposal must fail even if the
  caller bypasses normal parsing. Validation at preparation alone is insufficient.
- If any operation fails, no entry, employer or successful audit event is created.
  Preserve pending-batch rejection/replay semantics and profile ownership.
- Preserve exact existing entry canonical fields and historical hashes. Do not
  rewrite ledger history or change `entry_hash()` to accommodate new models.
- Preserve legitimate high-rate proposals for the later separate plausibility
  work; do not quietly add a blanket rate ceiling that conflicts with AT-8.
- Keep VOID handling working; new-entry validation must not accidentally reject
  an existing valid void confirmation because its shape differs from WORK/PAYMENT.

Tests must cover valid work/payment/advance, odd-rate half days, malformed numeric
types, empty employers, dates around IST midnight/backfill boundaries, whole-batch
rollback and direct mutation of stored pending JSON before confirmation. Use an
independent expected amount calculation. Bad input may be rejected earlier at
prepare; tests should require no writes and the correct failure boundary rather
than assume all invalid values survive prepare. Add a separate persisted-payload
test that necessarily reaches confirm's validation.

Do not delete or weaken existing tests. Identify any old fixed-date fixtures
that need a frozen clock to remain reproducible as dates advance. Supply minimal
clock-fixture adjustments with a reason; do not change wage expectations.

## Package B: complete missing-employer balance clarification

Deliver a separate narrow patch against the current `main.py`, `nlu/parse.py`
and templates only as needed, plus focused API/state tests. It must apply
independently of Package A; if you cannot avoid a dependency, state it explicitly.

Required behaviour:

- With multiple known employers, a balance question lacking a name persists its
  QUERY_BALANCE intent and asks one appropriate Hindi question.
- An employer-only answer selects an employer from that worker's own records,
  answers the query and returns conversation state to IDLE. It must not create an
  employer, wage entry or pending add batch.
- Unknown/ambiguous names ask safely; do not silently pick an arbitrary employer.
  Existing conservative resolution is acceptable here; fuzzy matching is a later
  package. No new financial intent may be invented by the clarification path.
- A succeeding unrelated utterance is interpreted as a new turn, not another
  employer answer. A new complete query/command during clarification must not
  become a literal employer name such as `सबका हिसाब बताओ`.
- Two failed clarification attempts reset the state. Expiry remains five minutes;
  idle/expired yes must not commit anything.
- Exact same short yes/no buttons and response state contract remain usable.
  No frontend changes or new public endpoints are required.
- Preserve the existing different-turn invalidation rule and original/converted
  recording cleanup, pending expiry, signed media, export and profile purge.

Tests must seed two distinct employers, assert pre/post entry and employer counts,
ask without an employer, supply a name, verify the answered amount, independently
check persisted IDLE, and execute another unrelated turn. Include unknown name,
two failures, expiry, replacement command and a cross-profile employer name.

## Do not implement these in this follow-up

No broad parser rewrite, clause-level negation overhaul, complete fuzzy employer
resolution, schema/provenance migration, live dual pass, staged financial gates,
LLM fallback or global architecture replacement. These deserve their own smaller
packages once the first two integrate. It is better to return two correct,
complete changes than an enormous partially verified rewrite.

At the end, provide a short future-package contract addressing the unresolved
overpayment condition, exact payload/ledger-state binding, distinct recording
evidence, first-employer policy and stage-token rotation. Label it **design only,
not implemented by these patches**. Do not claim those features are completed.

## Exact required response format

1. **Correction note:** acknowledge the concrete issues in the previous response
   and identify what the fresh snapshot already fixed. Quote the actual source
   file count supplied in this packet, not an assumed count.
2. **Package A:** scope, invariants and complete applicable unified diff, including
   new module/test files, imports and fixtures. No ellipses or pseudocode inside
   code. Use original repo-relative paths and current context lines.
3. **Package B:** same structure; independently applicable diff and tests.
4. **Application order and rollback:** identify touched files and compatibility.
   Rollback means reversing your package in a review branch, never deleting user
   databases or resetting the coordinator's working tree.
5. **Verification commands:** exact offline commands the implementation agent
   should run, plus expected behavioural assertions. Clearly mark them unrun.
6. **Preservation checklist:** confirm that your diffs retain current recording
   retention lifecycle, `audio_expired`, range/negation guards, explicit final
   confirmation, existing hash fields and frontend response shapes. Point to the
   relevant unchanged code or hunks; an unsupported blanket assurance is not enough.
7. **Unresolved risks and future contract:** concise, with no invented completion.

Reason carefully through syntax, imports, type changes, test clocks and JSON
serialization before answering. If your context or attachment is truncated,
identify the last visible file and request that missing section instead of
claiming the whole packet was reviewed. If response length is limited, deliver
Package A completely first and clearly state Package B remains pending; never
truncate a patch while calling it complete.
