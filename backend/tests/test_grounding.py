import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import insert, select, update

from app.ledger import service
from app.ledger.models import audit, conversation, employers, utterances
from app.ledger.provenance import source
from app.ledger.service import Ledger
from app.nlu.parse import fill_field, parse

TODAY = datetime(2026, 10, 27, 12, tzinfo=ZoneInfo("Asia/Kolkata"))
STATEMENT = "आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले"


@pytest.fixture
def context(tmp_path, monkeypatch):
    clock = [TODAY]
    monkeypatch.setattr(service, "now", lambda: clock[0])
    ledger = Ledger(f"sqlite:///{tmp_path / 'grounding.db'}")
    worker, _ = ledger.create_profile()
    yield ledger, worker, clock
    ledger.engine.dispose()


def recording(ledger, worker, text, identity="statement", created_at=None):
    with ledger.transaction() as conn:
        conn.execute(
            insert(utterances).values(
                id=identity,
                worker_id=worker,
                audio_sha256=f"hash-{identity}",
                stt_verbatim=text,
                status="PARSED",
                created_at=created_at or service.now().isoformat(),
            )
        )
    return source(identity, f"hash-{identity}")


def prepare(ledger, worker, ops, sources):
    batch = ledger.prepare(
        worker, ops, sources[0]["audio_sha256"], sources[0]["utterance_id"], sources=sources
    )
    if ledger.state(worker)[1]["stage"] == "IDENTITY":
        ledger.confirm(worker, batch, True)
        assert ledger.entries(worker) == [] and ledger.employers(worker) == []
        final = ledger.state(worker)[1]
        assert final["stage"] == "FINAL" and final["batch_id"] != batch
        batch = final["batch_id"]
    return batch


@pytest.mark.parametrize("change", ["rate", "days", "payment", "swap", "date", "extra", "kind"])
@pytest.mark.parametrize("boundary", ["prepare", "confirm"])
def test_ungrounded_numeric_proposals_cannot_write(context, change, boundary):
    ledger, worker, _ = context
    evidence = recording(ledger, worker, STATEMENT)
    ops = parse(STATEMENT, today=TODAY.date()).ops
    batch = prepare(ledger, worker, ops, [evidence]) if boundary == "confirm" else None
    if change == "rate":
        ops[0]["rate_inr"] = 999
    elif change == "days":
        ops[0]["days"] = 2
    elif change == "payment":
        ops[1]["amount_inr"] = 999
    elif change == "swap":
        ops[0]["rate_inr"], ops[1]["amount_inr"] = 200, 500
    elif change == "date":
        ops[0]["date"] = "2026-10-26"
    elif change == "extra":
        ops.append(dict(ops[1]))
    else:
        ops[1]["kind"] = "ADVANCE"
    if boundary == "prepare":
        with pytest.raises(ValueError):
            prepare(ledger, worker, ops, [evidence])
    else:
        payload = ledger.state(worker)[1]
        payload["ops"] = ops
        payload["grounding"] = {"verified": True, "amount": 999}
        with ledger.transaction() as conn:
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(payload_json=json.dumps(payload))
            )
            conn.execute(
                update(utterances)
                .where(utterances.c.id == evidence["utterance_id"])
                .values(parse_json=json.dumps({"ops": ops, "grounded": True}))
            )
        with pytest.raises(ValueError):
            ledger.confirm(worker, batch, True)
        ledger.confirm(worker, batch, False)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    with ledger.engine.connect() as conn:
        assert (
            conn.execute(select(audit).where(audit.c.worker_id == worker, audit.c.event == "CONFIRMED")).all()
            == []
        )


@pytest.mark.parametrize("transcript", [None, "", " ", "चाय पीने चलो"])
def test_voice_source_needs_a_supported_stored_transcript(context, transcript):
    ledger, worker, _ = context
    evidence = recording(ledger, worker, transcript)
    with pytest.raises(ValueError):
        prepare(ledger, worker, parse(STATEMENT, today=TODAY.date()).ops, [evidence])


def test_grounding_survives_midnight_and_missing_audio_binary(context):
    ledger, worker, clock = context
    clock[0] = TODAY.replace(hour=23, minute=59, second=50)
    evidence = recording(ledger, worker, STATEMENT)
    batch = prepare(ledger, worker, parse(STATEMENT, today=TODAY.date()).ops, [evidence])
    clock[0] += timedelta(seconds=20)
    with ledger.transaction() as conn:
        conn.execute(
            update(utterances)
            .where(utterances.c.id == evidence["utterance_id"])
            .values(audio_path=None, parse_json='{"invented": 123}')
        )
    ledger.confirm(worker, batch, True)
    assert ledger.employers(worker)[0]["balance_inr"] == 300
    assert {row["work_date"] for row in ledger.entries(worker)} == {"2026-10-27"}


def test_source_timestamp_is_converted_to_ist(context):
    ledger, worker, clock = context
    clock[0] = TODAY.replace(day=28, hour=0, minute=20)
    evidence = recording(ledger, worker, STATEMENT, created_at="2026-10-27T18:45:00+00:00")
    batch = prepare(ledger, worker, parse(STATEMENT, today=clock[0].date()).ops, [evidence])
    ledger.confirm(worker, batch, True)
    assert {row["work_date"] for row in ledger.entries(worker)} == {"2026-10-28"}


def test_stored_transcript_is_rechecked_at_confirmation(context):
    ledger, worker, _ = context
    evidence = recording(ledger, worker, STATEMENT)
    batch = prepare(ledger, worker, parse(STATEMENT, today=TODAY.date()).ops, [evidence])
    with ledger.transaction() as conn:
        conn.execute(
            update(utterances)
            .where(utterances.c.id == evidence["utterance_id"])
            .values(stt_verbatim=STATEMENT.replace("पाँच सौ", "छह सौ"))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []


def test_clarifications_replay_with_original_single_employer_context(context):
    ledger, worker, _ = context
    with ledger.transaction() as conn:
        for name, identity, offset in [("शर्मा जी", "old", -1), ("वर्मा जी", "later", 1)]:
            conn.execute(
                insert(employers).values(
                    id=identity,
                    worker_id=worker,
                    name=name,
                    name_norm=name,
                    created_at=(TODAY + timedelta(minutes=offset)).isoformat(),
                )
            )
    first = recording(ledger, worker, "आज काम किया")
    second = recording(ledger, worker, "पाँच सौ", identity="rate")
    second["role"] = "CLARIFICATION"
    parsed = fill_field(parse("आज काम किया", employers=["शर्मा जी"], today=TODAY.date()), "rate", "पाँच सौ")
    batch = prepare(ledger, worker, parsed.ops, [first, second])
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker)[0]["rate_inr"] == 500


def test_missing_clarification_or_dropped_all_voice_metadata_cannot_bypass_grounding(context):
    ledger, worker, _ = context
    first = recording(ledger, worker, "आज शर्मा जी के यहाँ काम किया")
    second = recording(ledger, worker, "पाँच सौ", identity="rate")
    second["role"] = "CLARIFICATION"
    parsed = fill_field(parse("आज शर्मा जी के यहाँ काम किया", today=TODAY.date()), "rate", "पाँच सौ")
    batch = prepare(ledger, worker, parsed.ops, [first, second])
    payload = ledger.state(worker)[1]
    payload.update(sources=[], utterance_id=None, audio_sha256="")
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []


@pytest.mark.parametrize(
    "fragment", ["5O0", "500abc", "1e3", "5..0", "NaN", "five", "paanch", "minus पाँच", "माइनस पाँच"]
)
def test_malformed_numeral_does_not_leave_a_valid_multiplier(fragment):
    result = parse(f"आज शर्मा जी से {fragment} सौ मिले", today=TODAY.date())
    assert result.flags
    assert result.ops[0]["amount_inr"] is None


def test_repeated_explicit_days_are_ambiguous_even_with_today():
    result = parse("आज शर्मा जी के यहाँ दो दिन तीन दिन काम किया पाँच सौ दिहाड़ी", today=TODAY.date())
    assert "ambiguous_days" in result.flags


def test_half_day_total_is_derived_with_existing_rounding_not_a_spoken_amount(context):
    ledger, worker, _ = context
    text = "कल शर्मा जी के यहाँ आधा दिन काम किया पाँच सौ एक दिहाड़ी"
    evidence = recording(ledger, worker, text)
    batch = prepare(ledger, worker, parse(text, today=TODAY.date()).ops, [evidence])
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker)[0]["amount_inr"] == 251


def test_recording_sources_cannot_be_reordered(context):
    ledger, worker, _ = context
    text = "आज शर्मा जी के यहाँ काम किया"
    first = recording(ledger, worker, text)
    second = recording(ledger, worker, "पाँच सौ", identity="rate")
    parsed = fill_field(parse(text, today=TODAY.date()), "rate", "पाँच सौ")
    with pytest.raises(ValueError):
        prepare(ledger, worker, parsed.ops, [second, {**first, "role": "CLARIFICATION"}])
    assert ledger.entries(worker) == []
