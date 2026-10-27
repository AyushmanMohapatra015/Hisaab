# Agent 1 follow-up review — 2026-10-27

Reviewed `Responses_Agent1/Followup_Response_Agent1.txt` against the current
coordinator source. No response patch was applied. Read-only AST/diff audits used
ignored `data/` artifacts; the source tree and Git index were not changed by them.

## Useful progress

The response now acknowledges the stale snapshot, preserves retention in its
intended small-change scope, separates packages and distinguishes proposed from
executed verification. The new validator and balance-test file bodies parse as
Python. Its query-intent persistence, successful-answer reset and recognition of
replacement commands provide a useful starting point for the next backend task.

## Blocking defects

1. **Honorific rejection:** Package B's `RESERVED_EMPLOYER_WORDS` includes `जी`
   (response lines 582–588). `fill_field` checks reserved tokens before known
   employer matching (around 609–615), rejecting names such as `वर्मा जी`. This
   contradicts its own happy-path scenario. Exact worker-owned names need priority
   or honorifics must be excluded from generic command-token rejection.
2. **Malformed patch format:** declared hunk counts disagree with actual content
   in eight Package A hunks and four Package B hunks. The proposed new validator
   declares 83 lines but has 93; the new balance test declares 226 but has 227.
   `git apply --check` rejects extracted Package B as corrupt at patch line 57;
   recounting alone does not make it apply cleanly to current source.
3. **Package A is superseded:** current implementation already includes strict
   validation, exact day serialization, source ownership/hash checks, authoritative
   undo and truthful post-save speech-failure status. Replacing it with an older
   patch would lose newer guarantees. The proposed kind membership check also
   lacks our guard against unhashable kinds such as lists.
4. **Unapproved policy changes:** Package A adds 366-day and 999,999,999-rupee
   ceilings and uses mutable `prepared_date` for confirmation validation. These
   are product choices and conflict with the coordinator's documented current-IST
   revalidation policy; they must not be silently introduced as integration fixes.

AST parsing is not behavioural verification. No proposed tests were executed in
this read-only review, and no assertion of integration readiness follows from it.

## Integration decision

Keep the current Package A implementation and its 185-test baseline. Implement
the useful Package B ideas in small current-source edits, correcting the honorific
handling first. Required tests: exact name including `जी`, ambiguous/unknown name,
query completion without writes, persisted IDLE after answering, the next unrelated
turn, replacement command, two failed attempts, expiry and cross-profile isolation.
Preserve existing retention, source checks, save-success reporting and all frontend
API semantics. Record actual test results only after this implementation is run.
