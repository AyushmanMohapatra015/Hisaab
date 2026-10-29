# B2 continuation review: rejected before integration

Reviewed Responses_Agent1/SPEECH_PART_B2_RESPONSE_incomplete.txt and
Responses_Agent1/SPEECH_PART_B2_CONTINUATION.txt. No B2 application code integrated.
Combined candidate is preserved only under ignored data/b2-review/.

## Reproducible blockers

1. Exact requested splice fails compile(): SyntaxError line 1212, expected except
   or finally block. The continuation finally aligns with the wrong scope.
2. Prefix defines action dictionaries (`action`, `act_type`, `resp_status`,
   `resp_body`, `before_snap`, `after_snap`). Tail references `act.kind`, `body`,
   `status_code`, `pre_snap.entries`, `post_snap.entries`, `step_outcomes`,
   `actors`, `scenario.final_expect`, `owns_temp`, `run_root` that it never defines.
3. Prefix ActionOutcome accepts action_type/http_status/state; tail passes
   kind/status_code/response_state/error_code. Prefix ScenarioOutcome requires
   file_name/file_sha256/reference_time/status/actions_planned/actions_executed;
   tail supplies category/passed/action_count/completed_actions/actions/failure.
4. Prefix is async run_single_scenario(spec, *, file_name, file_sha256, temp_root).
   New run_conversation_suite calls it synchronously with one argument, then
   accesses nonexistent .passed. SuiteReport and multiple expectation types and
   helper functions are undefined. A casing fix cannot bridge this mismatch.
5. Prefix schema requires reference_time, actors list, clips and action key.
   Continuation fixtures use initial_clock, actors dict, inline transcript and
   kind key, plus category/final_expect. Strict preflight rejects these files.
6. First fixture expects IDENTITY from an incomplete missing-rate utterance.
   Actual product completes missing fields first. Tests must follow production,
   never alter safety ordering to fit fabricated expectations.

No tests were run against broken application code. Syntax was checked without
executing the candidate. No provider calls, production files or financial schema
changes occurred. Existing verified B1 baseline remains 577 backend tests passed,
5 skipped; that baseline was not rerun for this documentation-only review.

## Recovery

Request one internally consistent COMPLETE new conversations.py module first,
with matching CLI/fixtures/tests in subsequent replies. Replacing this not-yet-
integrated NEW module is appropriate here; do not replace production files.
Exact correction instructions: docs/agents/AGENT1_SPEECH_PART_B2_REPAIR.md.
Original delivered prefix: Agent1/Speech/B2/ORIGINAL_REPLAY_PREFIX.md.

Resolution: coordinator implemented and verified a separate compact B2 harness; see speech-part-b2.md. External repair handoff is no longer needed.
