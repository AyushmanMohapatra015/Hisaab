import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import insert, select, update

from app.ledger import service
from app.ledger.models import audit, conversation, utterances
from app.ledger.service import Ledger


@pytest.fixture
def clock(monkeypatch):
    value = [datetime(2026, 10, 27, 12, tzinfo=ZoneInfo("Asia/Kolkata"))]
    monkeypatch.setattr(service, "now", lambda: value[0])
    return value


@pytest.fixture
def ledger(tmp_path, clock):
    instance = Ledger(f"sqlite:///{tmp_path / 'validation.db'}")
    yield instance
    instance.engine.dispose()


def work(**changes):
    return {
        "kind": "WORK",
        "employer": "शर्मा जी",
        "date": "2026-10-27",
        "days": 1,
        "rate_inr": 500,
        **changes,
    }


BAD_OPS = [
    work(days=True),
    work(days="1"),
    work(days=0),
    work(days=-1),
    work(days=0.3),
    work(days=float("nan")),
    work(days=float("inf")),
    work(days=9007199254740993, rate_inr=1),
    work(rate_inr=True),
    work(rate_inr=500.9),
    work(rate_inr="500"),
    work(rate_inr=0),
    work(rate_inr=-1),
    work(rate_inr=2**63),
    work(days=2, rate_inr=2**62),
    work(employer=None),
    work(employer="  "),
    work(employer=42),
    work(date="20261027"),
    work(date="2026-10-27T12:00:00"),
    work(date="2026-02-30"),
    work(date="2026-10-28"),
    work(date="2026-09-25"),
    work(kind="VOID"),
    {"kind": "WORK", "employer": "शर्मा", "date": "2026-10-27", "days": 1},
    {"kind": "PAYMENT", "employer": "शर्मा", "date": "2026-10-27", "amount_inr": True},
    {"kind": "PAYMENT", "employer": "शर्मा", "date": "2026-10-27", "amount_inr": 0},
    {"kind": "ADVANCE", "employer": "शर्मा", "date": "2026-10-27", "amount_inr": 2.5},
    {"kind": "PAYMENT", "employer": "शर्मा", "date": "2026-10-27", "amount_inr": -10},
    {"kind": "PAYMENT", "employer": "शर्मा", "date": "2026-10-27", "amount_inr": 2**63},
    work(amount_inr=1),
    work(kind=[]),
    work(kind={}),
    None,
]


@pytest.mark.parametrize("op", BAD_OPS)
def test_prepare_rejects_malformed_operations_without_replacing_pending(ledger, op):
    worker, _ = ledger.create_profile()
    existing = ledger.prepare(worker, [work()])
    with pytest.raises(ValueError):
        ledger.prepare(worker, [op])
    assert ledger.state(worker)[1]["batch_id"] == existing
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []


@pytest.mark.parametrize("bad_ops", [[], {}, "work", None])
def test_prepare_requires_a_nonempty_operation_list(ledger, bad_ops):
    worker, _ = ledger.create_profile()
    with pytest.raises(ValueError):
        ledger.prepare(worker, bad_ops)
    assert ledger.state(worker)[0] == "IDLE"


@pytest.mark.parametrize("bad_op", BAD_OPS)
def test_confirm_revalidates_stored_ops_and_rolls_back_whole_batch(ledger, bad_op):
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work()])
    _, payload = ledger.state(worker)
    payload["ops"] = [work(employer="नया मालिक"), bad_op]
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    assert ledger.integrity(worker)["status"] == "OK"
    with ledger.engine.connect() as conn:
        assert conn.execute(select(audit).where(audit.c.worker_id == worker)).all() == []


def test_valid_types_half_up_rounding_and_large_plausibility_values(ledger):
    worker, _ = ledger.create_profile()
    ops = [
        work(days=0.5, rate_inr=501),
        work(days=35, rate_inr=5000),
        {"kind": "PAYMENT", "employer": "शर्मा जी", "date": "2026-10-27", "amount_inr": 100},
        {"kind": "ADVANCE", "employer": "शर्मा जी", "date": "2026-10-27", "amount_inr": 50},
    ]
    ledger.confirm(worker, ledger.prepare(worker, ops), True)
    assert ledger.employers(worker)[0]["balance_inr"] == 251 + 175000 - 100 - 50
    assert ledger.integrity(worker)["status"] == "OK"


def test_backfill_boundary_is_rechecked_at_ist_midnight(ledger, clock):
    clock[0] = datetime(2026, 10, 27, 23, 59, tzinfo=ZoneInfo("Asia/Kolkata"))
    oldest = (clock[0].date() - timedelta(days=31)).isoformat()
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work(date=oldest)])
    clock[0] += timedelta(minutes=2)
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []
    # Invalid proposals can still be explicitly dismissed.
    ledger.confirm(worker, batch, False)
    assert ledger.state(worker)[0] == "IDLE"


def test_validation_uses_ist_date_even_when_clock_has_utc_offset(ledger, clock):
    clock[0] = datetime.fromisoformat("2026-10-26T20:00:00+00:00")
    worker, _ = ledger.create_profile()
    ledger.confirm(worker, ledger.prepare(worker, [work(date="2026-10-27")]), True)
    assert len(ledger.entries(worker)) == 1


def test_reject_does_not_require_invalid_ops_to_be_validated(ledger):
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work()])
    _, payload = ledger.state(worker)
    payload["ops"] = [work(rate_inr=False)]
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    ledger.confirm(worker, batch, False)
    assert ledger.entries(worker) == [] and ledger.state(worker)[0] == "IDLE"


@pytest.mark.parametrize("answer", ["yes", "no", 1, 0, None])
def test_confirmation_answer_cannot_be_coerced(ledger, answer):
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work()])
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, answer)
    assert ledger.entries(worker) == []


def test_source_must_belong_to_worker_and_match_its_hash_at_both_boundaries(ledger):
    a, _ = ledger.create_profile()
    b, _ = ledger.create_profile()
    with ledger.transaction() as conn:
        for identity, source in [(a, "source-a"), (b, "source-b")]:
            conn.execute(
                insert(utterances).values(
                    id=source,
                    worker_id=identity,
                    audio_sha256="evidence",
                    stt_verbatim="आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                    status="PARSED",
                    created_at=service.now().isoformat(),
                )
            )
    for source, sha in [("source-b", "evidence"), ("source-a", "wrong-hash"), ("missing", "evidence")]:
        with pytest.raises(ValueError):
            ledger.prepare(a, [work()], sha, source)
    batch = ledger.prepare(a, [work()], "evidence", "source-a")
    assert ledger.state(a)[1]["stage"] == "IDENTITY"
    ledger.confirm(a, batch, True)
    assert ledger.entries(a) == [] and ledger.employers(a) == []
    batch = ledger.state(a)[1]["batch_id"]
    _, payload = ledger.state(a)
    payload["utterance_id"] = "source-b"
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation).where(conversation.c.worker_id == a).values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(a, batch, True)
    assert ledger.entries(a) == []


def test_void_uses_authoritative_fields_and_works_for_historical_work(ledger, clock):
    a, _ = ledger.create_profile()
    b, _ = ledger.create_profile()
    ledger.confirm(a, ledger.prepare(a, [work()]), True)
    ledger.confirm(b, ledger.prepare(b, [work(employer="दूसरे मालिक")]), True)
    original = ledger.entries(a)[0]
    head = original["entry_hash"]
    clock[0] += timedelta(days=40)
    batch = ledger.prepare_void(a, original["id"])
    _, payload = ledger.state(a)
    payload["target"]["employer_id"] = ledger.entries(b)[0]["employer_id"]
    payload["target"]["work_date"] = "2099-01-01"
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation).where(conversation.c.worker_id == a).values(payload_json=json.dumps(payload))
        )
    ledger.confirm(a, batch, True)
    void, unchanged = ledger.entries(a)
    assert unchanged["entry_hash"] == head
    assert void["employer_id"] == original["employer_id"]
    assert void["work_date"] == original["work_date"]
    assert ledger.integrity(a)["status"] == "OK"
    assert ledger.employers(a)[0]["balance_inr"] == 0


def test_add_state_cannot_be_switched_to_undo_by_injecting_target(ledger):
    worker, _ = ledger.create_profile()
    ledger.confirm(worker, ledger.prepare(worker, [work()]), True)
    batch = ledger.prepare(worker, [work()])
    _, payload = ledger.state(worker)
    payload["target"] = ledger.entries(worker)[0]
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert len(ledger.entries(worker)) == 1


@pytest.mark.parametrize("corrupted", [[], None, 42, "unexpected", {"ops": []}])
def test_malformed_pending_envelope_cannot_write(ledger, corrupted):
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work()])
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(corrupted))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []


def test_missing_pending_source_metadata_cannot_silently_change_hash_inputs(ledger):
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(worker, [work()], "synthetic-source")
    _, payload = ledger.state(worker)
    del payload["audio_sha256"]
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []
