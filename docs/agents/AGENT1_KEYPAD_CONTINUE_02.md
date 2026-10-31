# Keypad Part A: resume interrupted Continuation 01

Continue the SAME Agent 1 keypad backend implementation, using the original six
KEYPAD_A attachments and locked interfaces from your first response. No keypad
application code has been integrated. Do not start an alternate implementation,
repeat prior schema/model/parser diffs or regenerate the service/API changes.
No terminal access is expected; all tests/commands remain UNRUN.

## What the human actually saved

- Responses_Agent1/KEYPAD_PART_A_RESPONSE.txt: original six complete diffs and
  architecture/public contracts, 28,259 bytes.
- Responses_Agent1/KEYPAD_PART_A_CONTINUATION_01_incomplete.txt: 91,304 bytes,
  2,099 lines. Contains a corrected FULL grounding.py diff (section 2.6a), the
  service.py diff, main.py diff and most of test_keypad_clarification.py.
- The corrected grounding.py diff SUPERSEDES the earlier grounding.py diff;
  coordinator applies one version against the original authoritative source.
- No integration or test execution has happened. These are received proposals,
  not accepted/verified implementation. Preserve all interfaces across replies.

## Exact restart boundary

The response ends inside this test, after an incomplete context-manager line:

````python
def test_failed_prepare_during_keypad_submit_rolls_back_keypad_row_and_keeps_revision_usable(
    app_ctx, monkeypatch
):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger

    t1 = speak(client, headers, "work_missing_rate")
    rev = t1["keypad"]["revision"]

    orig_prepare = ledger._prepare_in_tx

    def broken_prepare(*args, **kwargs):
        raise ValueError("synthetic_prepare_failure")

    monkeypatch.setattr(ledger, "_prepare_in_tx", broken_prepare)
    failed = submit_keypad(client, headers, {"revision": rev, "field": "rate", "value": "500"})
    assert failed.status_code == 409
    with ledger.engine.connect() as conn
````

Start your response with a labelled REPLACEMENT TAIL for
backend/tests/test_keypad_clarification.py beginning at this exact function header:

`def test_failed_prepare_during_keypad_submit_rolls_back_keypad_row_and_keeps_revision_usable(`

Coordinator will discard the saved prefix from that header onward and append your
replacement. Reprint THIS ONE unfinished function completely, then any remaining
tests/import corrections. Do not repeat completed tests or service/API diffs.
Use a real fenced Python block; path and splice instructions belong outside it.
Complete every function/file before response limits, and checkpoint remaining work.

## Tests already delivered before the incomplete function

- test_validate_keypad_rupees_accepts_canonical_positive_strings
- test_validate_keypad_rupees_rejects_malformed_or_non_string_inputs
- test_fill_keypad_field_preserves_populated_fields_and_enforces_bounds
- test_keypad_eligibility_rejects_non_numeric_or_flagged_or_unsupported_ops
- test_keypad_422_redacts_digits_and_rejects_unknown_fields_while_preserving_other_routes
- test_keypad_rate_and_amount_write_zero_entries_until_final_yes
- test_plausibility_g3_and_duplicate_g6_still_fire_on_keypad_clarified_entries
- test_mixed_voice_and_keypad_multi_field_clarifications
- test_source_date_preserved_across_ist_midnight_when_keypad_submitted_next_day
- test_foreign_stale_replayed_expired_and_wrong_field_keypad_requests_fail_closed
- test_failed_voice_clarification_preserves_attempts_and_rotates_keypad_revision
- test_tampering_with_typed_evidence_or_payload_is_rejected_at_confirm
- test_abandoned_proposals_reject_keypad_rows_without_entries

Only correct earlier tests if you identify a concrete bug; provide a separate
small exact diff. Preserve fixture names and helper signatures from the saved
prefix (app_ctx, create_worker, speak, submit_keypad). No new incompatible fixture
schema or renamed request fields. Use revision/field/value, not digits/amount.

## Remaining work to complete after the rollback test

Check the original acceptance list against delivered tests. In particular, ensure
coverage for restart persistence, additive old-database startup/voice-only
compatibility, owned ledger/export typed evidence, complete deletion of keypad
links/rows/audit without foreign-profile damage, successful retry with the SAME
revision after failed prepare, and no partial issuance/acceptance records after
rollback. Supply tests actually missing rather than merely listing test names.
Use synthetic fixtures, real production API paths and isolated tmp_path storage.
Keep expiry, mixed voice/keypad replay and all stage bindings as already designed.

Then deliver an optional docs/changes/keypad-backend.md proposal, exact offline
commands from repository root (unique data/ pytest basetemp), a concrete acceptance
matrix mapping requirements to tests, limitations and a final completed-path list.
Do not claim these tests passed. Do not begin frontend Part B or redo B1/B2 speech.

If an earlier helper needs a correction, provide a small exact old/new diff with
the authoritative path rather than replacing whole production files. Do not alter
financial hash canonicalization or silence unsafe failures to make tests pass.

Human saves this response as
Responses_Agent1/KEYPAD_PART_A_CONTINUATION_02.txt.
