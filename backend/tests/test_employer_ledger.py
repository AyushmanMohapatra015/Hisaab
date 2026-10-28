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


@pytest.fixture
def context(tmp_path, monkeypatch):
    clock = [datetime(2026, 10, 28, 12, tzinfo=ZoneInfo("Asia/Kolkata"))]
    monkeypatch.setattr(service, "now", lambda: clock[0])
    ledger = Ledger(f"sqlite:///{tmp_path / 'identity.db'}")
    worker, _ = ledger.create_profile()
    yield ledger, worker, clock
    ledger.engine.dispose()


def clip(ledger, worker, text, name):
    with ledger.transaction() as conn:
        conn.execute(
            insert(utterances).values(
                id=name,
                worker_id=worker,
                audio_sha256=f"sha-{name}",
                stt_verbatim=text,
                status="PARSED",
                created_at=service.now().isoformat(),
            )
        )
    return source(name, f"sha-{name}")


def prepare(ledger, worker, ops, sources):
    return ledger.prepare(
        worker, ops, sources[0]["audio_sha256"], sources[0]["utterance_id"], sources=sources
    )


def proposal(context, text="आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"):
    ledger, worker, clock = context
    evidence = clip(ledger, worker, text, "statement")
    batch = prepare(ledger, worker, parse(text, today=clock[0].date()).ops, [evidence])
    return batch


def test_first_employer_requires_identity_then_separate_final_yes(context):
    ledger, worker, _ = context
    batch = proposal(context)
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    ledger.confirm(worker, batch, True)
    state, pending = ledger.state(worker)
    assert state == "AWAITING_CONFIRM" and pending["stage"] == "FINAL"
    assert pending["batch_id"] != batch
    assert ledger.entries(worker) == ledger.employers(worker) == []
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    ledger.confirm(worker, pending["batch_id"], True)
    assert len(ledger.entries(worker)) == 1
    assert ledger.employers(worker)[0]["name"] == "शर्मा जी"
    assert ledger.integrity(worker)["status"] == "OK"


def test_identity_no_never_creates_employer_and_rejects_sources(context):
    ledger, worker, _ = context
    batch = proposal(context)
    ledger.confirm(worker, batch, False)
    assert ledger.state(worker) == ("IDLE", {})
    assert ledger.entries(worker) == ledger.employers(worker) == []
    assert ledger.export_utterances(worker)[0]["status"] == "REJECTED"


def test_voice_ack_and_final_consent_have_distinct_owned_sources(context):
    ledger, worker, _ = context
    batch = proposal(context)
    acknowledgement = clip(ledger, worker, "हाँ", "identity-yes")
    ledger.confirm(
        worker, batch, True, confirmation_source={k: v for k, v in acknowledgement.items() if k != "role"}
    )
    pending = ledger.state(worker)[1]
    final = clip(ledger, worker, "हाँ", "final-yes")
    ledger.confirm(
        worker, pending["batch_id"], True, confirmation_source={k: v for k, v in final.items() if k != "role"}
    )
    sources = ledger.entries(worker)[0]["sources"]
    assert [(item["utterance_id"], item["role"]) for item in sources] == [
        ("statement", "STATEMENT"),
        ("identity-yes", "IDENTITY_CONFIRMATION"),
        ("final-yes", "CONFIRMATION"),
    ]
    assert {row["status"] for row in ledger.export_utterances(worker)} == {"COMMITTED"}


@pytest.mark.parametrize(
    "field,value",
    [
        ("identity_ack_id", 99999),
        ("stage", "DUPLICATE"),
        ("stage", "PLAUSIBILITY"),
        ("stage", None),
        ("stage", ["FINAL"]),
    ],
)
def test_forged_acceptance_or_unknown_stage_cannot_write(context, field, value):
    ledger, worker, _ = context
    batch = proposal(context)
    ledger.confirm(worker, batch, True)
    payload = ledger.state(worker)[1]
    payload[field] = value
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, payload["batch_id"], True)
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_missing_authoritative_button_acceptance_cannot_write(context):
    ledger, worker, _ = context
    batch = proposal(context)
    payload = ledger.state(worker)[1]
    payload.update(stage="FINAL", identity_ack_id=1, identity_ack={"method": "button", "accepted": True})
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_numeric_clarifications_precede_identity_and_replay_survives_restart(context):
    ledger, worker, clock = context
    text = "आज काम किया"
    result = parse(text, today=clock[0].date())
    sources = [clip(ledger, worker, text, "statement")]
    for name, answer in [("name", "शर्मा जी"), ("rate", "पाँच सौ")]:
        assert result.missing
        result = fill_field(result, result.missing[0], answer)
        evidence = clip(ledger, worker, answer, name)
        evidence["role"] = "CLARIFICATION"
        sources.append(evidence)
    assert not result.missing
    batch = prepare(ledger, worker, result.ops, sources)
    ledger.confirm(worker, batch, True)
    pending = ledger.state(worker)[1]
    reopened = Ledger(str(ledger.engine.url))
    try:
        reopened.confirm(worker, pending["batch_id"], True)
        assert reopened.employers(worker)[0]["balance_inr"] == 500
    finally:
        reopened.engine.dispose()


def test_expired_identity_and_cross_worker_voice_never_advance(context):
    ledger, worker, clock = context
    batch = proposal(context)
    other, _ = ledger.create_profile()
    ack = clip(ledger, other, "हाँ", "other-yes")
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True, confirmation_source={k: v for k, v in ack.items() if k != "role"})
    clock[0] += timedelta(minutes=6)
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.state(worker) == ("IDLE", {})
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_existing_employer_exact_match_goes_directly_to_final(context):
    ledger, worker, clock = context
    with ledger.transaction() as conn:
        conn.execute(
            insert(employers).values(
                id="owned",
                worker_id=worker,
                name="शर्मा जी",
                name_norm="शर्मा जी",
                created_at=(clock[0] - timedelta(seconds=1)).isoformat(),
            )
        )
    batch = proposal(context)
    assert ledger.state(worker)[1]["stage"] == "FINAL"
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker)[0]["employer_id"] == "owned"


def test_mutated_ops_after_identity_yes_are_not_covered_by_acceptance(context):
    ledger, worker, _ = context
    batch = proposal(context)
    ledger.confirm(worker, batch, True)
    payload = ledger.state(worker)[1]
    payload["ops"][0]["employer"] = "गुप्ता जी"
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, payload["batch_id"], True)
    assert ledger.entries(worker) == ledger.employers(worker) == []
    with ledger.engine.connect() as conn:
        assert not conn.execute(select(audit).where(audit.c.event == "CONFIRMED")).all()


def test_fuzzy_candidate_ack_keeps_owned_id_and_never_creates_another_employer(context):
    ledger, worker, clock = context
    with ledger.transaction() as conn:
        conn.execute(
            insert(employers).values(
                id="candidate",
                worker_id=worker,
                name="सुरेश कुमार",
                name_norm="सुरेश कुमार",
                created_at=(clock[0] - timedelta(seconds=1)).isoformat(),
            )
        )
    text = "आज सुरेश कमल के यहाँ काम किया पाँच सौ दिहाड़ी"
    evidence = clip(ledger, worker, text, "candidate-statement")
    batch = prepare(ledger, worker, parse(text, today=clock[0].date()).ops, [evidence])
    pending = ledger.state(worker)[1]
    assert pending["stage"] == "IDENTITY"
    assert pending["identity_decision"]["status"] == "candidate_question"
    assert pending["ops"][0]["employer"] == "सुरेश कुमार"
    ledger.confirm(worker, batch, True)
    final = ledger.state(worker)[1]
    ledger.confirm(worker, final["batch_id"], True)
    assert len(ledger.employers(worker)) == 1
    assert ledger.entries(worker)[0]["employer_id"] == "candidate"


@pytest.mark.parametrize("spoken", ["नहीं", "पाँच सौ", "काम किया"])
def test_nonpositive_identity_voice_clip_cannot_advance(context, spoken):
    ledger, worker, _ = context
    batch = proposal(context)
    evidence = clip(ledger, worker, spoken, "not-yes")
    with pytest.raises(ValueError):
        ledger.confirm(
            worker,
            batch,
            True,
            confirmation_source={key: value for key, value in evidence.items() if key != "role"},
        )
    assert ledger.state(worker)[1]["batch_id"] == batch
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_second_ledger_cannot_replay_consumed_identity_batch(context):
    ledger, worker, _ = context
    batch = proposal(context)
    other = Ledger(str(ledger.engine.url))
    try:
        ledger.confirm(worker, batch, True)
        with pytest.raises(ValueError):
            other.confirm(worker, batch, True)
        final = other.state(worker)[1]
        assert final["stage"] == "FINAL"
        assert other.entries(worker) == []
        other.confirm(worker, final["batch_id"], True)
        assert len(ledger.entries(worker)) == 1
    finally:
        other.engine.dispose()


def test_audit_binding_is_checked_not_only_the_pending_ack_id(context):
    ledger, worker, _ = context
    batch = proposal(context)
    ledger.confirm(worker, batch, True)
    payload = ledger.state(worker)[1]
    with ledger.transaction() as conn:
        conn.execute(
            update(audit)
            .where(audit.c.id == payload["identity_ack_id"])
            .values(detail_json=json.dumps({"accepted": True}))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, payload["batch_id"], True)
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_source_reordering_after_ack_is_rejected_without_source_loss(context):
    ledger, worker, _ = context
    batch = proposal(context)
    yes = clip(ledger, worker, "हाँ", "identity-yes")
    ledger.confirm(worker, batch, True, confirmation_source={k: v for k, v in yes.items() if k != "role"})
    payload = ledger.state(worker)[1]
    # Even a valid owned recording cannot be reused as another numeric field.
    payload["sources"][1]["role"] = "CLARIFICATION"
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, payload["batch_id"], True)
    assert ledger.entries(worker) == ledger.employers(worker) == []


def test_replacement_discards_identity_consent_and_rejects_old_sources(context):
    ledger, worker, _ = context
    old = proposal(context)
    ledger.confirm(worker, old, True)
    final = ledger.state(worker)[1]["batch_id"]
    text = "आज गुप्ता जी के यहाँ काम किया छह सौ दिहाड़ी"
    evidence = clip(ledger, worker, text, "replacement")
    new = prepare(ledger, worker, parse(text).ops, [evidence])
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    assert new != final
    with pytest.raises(ValueError):
        ledger.confirm(worker, final, True)
    states = {item["id"]: item["status"] for item in ledger.export_utterances(worker)}
    assert states["statement"] == "REJECTED"


def test_internal_seed_stays_source_free_and_requires_only_final_consent(context):
    ledger, worker, clock = context
    batch = ledger.prepare(
        worker, [dict(kind="PAYMENT", employer="synthetic", date=clock[0].date().isoformat(), amount_inr=100)]
    )
    assert ledger.state(worker)[1]["stage"] == "FINAL"
    ledger.confirm(worker, batch, True)
    assert len(ledger.entries(worker)) == 1
