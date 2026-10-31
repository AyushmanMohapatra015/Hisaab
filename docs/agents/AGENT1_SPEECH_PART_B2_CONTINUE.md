# Speech B2 continuation after interrupted response

Continue the SAME B2 implementation using the original seven PART_B2 attachments.
The human saved your interrupted response as
Responses_Agent1/SPEECH_PART_B2_RESPONSE_incomplete.txt. Coordinator has applied
NONE of that response. Application source is unchanged since the B2 snapshot.
Do not repeat B1, inventory, architecture or previously delivered module prefixes.
All tests and commands remain UNRUN. No live calls or production code changes.

## Exact saved checkpoint

Saved response: 63,352 bytes, 1,151 lines. It contains:
- Inventory/schema/adapter and stage-reachability design.
- Section 3.1: runtime.py helper diff adding deterministic_tone_wav and
  read_usage_calls. Treat as delivered proposal, not integrated or tested.
- Section 3.2: backend/app/evaluation/conversations.py from its imports through
  the middle of run_single_scenario. Earlier schema/clock/open-app/snapshot/mismatch
  helpers are delivered. This module is NOT complete.
- Nothing after this module: no CLI, scenario JSON files, tests or README delivered.

The saved tail ends EXACTLY here (not a valid complete Python statement):

    # 1. Verify zero CallBudget HTTP reservations occurred
    if failure is None and read_usage_calls(usage_db) != 0:
        failure = ReplayFailure(
            boundary="harness",
            action_id=act_id,
            message="CallBudget recorded non-zero HTTP reservations in offline replay",
            expected=0,
            observed=read_usage

Start with a labelled REPLACEMENT TAIL for conversations.py beginning at the
comment '# 1. Verify zero CallBudget HTTP reservations occurred'. We will discard
the incomplete saved block from that comment onward and append your replacement.
Preserve the ORIGINAL INDENTATION inside run_single_scenario (the simplified
checkpoint above omits leading indentation for readability). Finish this module
including all remaining invariants, outcomes, cleanup and run-level functions.
Use a fenced Python block with the path and exact splice anchor outside the fence.
Do not reprint the module prefix or create a second competing implementation.

Then deliver COMPLETE files in this order:
1. eval/replay_conversations.py CLI.
2. Compact eval/conversations/*.json fixtures covering the required B2 scenarios.
3. backend/tests/test_conversation_replay.py, tests explicitly UNRUN.
4. eval/conversations/README.md, exact commands, acceptance matrix and limitations.

Before response limits, finish a file and checkpoint completed/remaining paths.
If only the module tail fits this response, stop at its END FILE and list remaining
files. Human can ask 'continue from checkpoint'. Never leave a file truncated just
to begin the next. Preserve unknown-field validation, real-API paths, zero-network
execution, financial no-write-before-final checks and temp/clock restoration.

If you discover an earlier delivered defect, give a SMALL separate correction
with exact old/new context; do not regenerate the whole response. Reports must not
claim tested behavior or model quality. A mocked tone is not speech. The saved
response flattened markdown around headings ('...conversations.pyPython'); return
all code in actual fenced blocks so extraction and review are unambiguous.

Human saves this continuation as
Responses_Agent1/SPEECH_PART_B2_CONTINUATION.txt.
