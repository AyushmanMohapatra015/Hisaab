import io
import json
import sqlite3
import wave
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, select, update

from app import main
from app.config import Settings
from app.ledger import service
from app.ledger.models import (
    audit,
    conversation,
    employers,
    entries,
    entry_keypad_inputs,
    keypad_inputs,
    utterances,
)
from app.ledger.service import Ledger
from app.nlu.parse import (
    ParseResult,
    fill_keypad_field,
    keypad_eligible_field,
    validate_keypad_rupees,
)


def make_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav_file.writeframes(b"\0\0" * 16000)
    return buf.getvalue()


@pytest.fixture
def app_ctx(tmp_path):
    manifest = tmp_path / "keypad-manifest.json"
    clips = {
        "work_missing_rate": "आज शर्मा जी के यहाँ काम किया",
        "work_two_days_missing_rate": "आज शर्मा जी के यहाँ दो दिन काम किया",
        "paid_missing_amount": "आज शर्मा जी से पैसे मिले",
        "advance_missing_amount": "आज शर्मा जी से एडवांस मिला",
        "work_and_paid_missing_both": "आज शर्मा जी के यहाँ दो दिन काम किया दिहाड़ी पैसे मिले",
        "missing_all": "काम किया",
        "missing_emp_and_rate": "आज काम किया",
        "missing_days_and_rate": "शर्मा जी के यहाँ काम किया",
        "name_sharma": "शर्मा जी",
        "days_two": "दो",
        "rate_500": "पाँच सौ",
        "paid_200": "दो सौ",
        "bad_number": "दो-तीन सौ",
        "ask_balance": "कितना बाकी है",
        "new_complete": "आज वर्मा जी के यहाँ काम किया छह सौ दिहाड़ी",
        "yes": "हाँ",
        "no": "नहीं",
    }
    manifest.write_text(
        json.dumps({f"{k}.wav": {"verbatim": v} for k, v in clips.items()}, ensure_ascii=False),
        encoding="utf-8",
    )
    db_path = tmp_path / "keypad.db"
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        data_dir=tmp_path,
        mock_manifest=manifest,
        db_url=f"sqlite:///{db_path}",
    )
    with TestClient(main.create_app(cfg)) as client:
        yield client, cfg, db_path


def create_worker(client):
    res = client.post("/api/profile", json={})
    assert res.status_code == 201
    body = res.json()
    return body["worker_id"], {"Authorization": f"Bearer {body['token']}"}


def speak(client, headers, clip_name: str):
    res = client.post(
        "/api/utterance",
        headers=headers,
        files={"audio": (f"{clip_name}.wav", make_wav(), "audio/wav")},
    )
    assert res.status_code == 200, res.text
    return res.json()


def submit_keypad(client, headers, payload: dict):
    return client.post("/api/clarification/keypad", headers=headers, json=payload)


# ---------------------------------------------------------------------------
# 1. Pure Validator & Direct Fill Helper Tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "valid_str,expected",
    [
        ("1", 1),
        ("500", 500),
        ("1250", 1250),
        ("999999999", 999999999),
    ],
)
def test_validate_keypad_rupees_accepts_canonical_positive_strings(valid_str, expected):
    assert validate_keypad_rupees(valid_str) == expected


@pytest.mark.parametrize(
    "bad_value",
    [
        None,
        True,
        False,
        1,
        500,
        500.0,
        5.5,
        [],
        {},
        "",
        "0",
        "00",
        "0500",
        "-500",
        "+500",
        " 500",
        "500 ",
        "5 00",
        "5.5",
        "500.0",
        "5,00",
        "1e3",
        "1E3",
        "1000000000",
        "9999999999",
        "पाँच सौ",
        "५००",
        "500abc",
        "NaN",
        "inf",
    ],
)
def test_validate_keypad_rupees_rejects_malformed_or_non_string_inputs(bad_value):
    with pytest.raises(ValueError, match="invalid_keypad_value"):
        validate_keypad_rupees(bad_value)


def test_fill_keypad_field_preserves_populated_fields_and_enforces_bounds():
    initial = ParseResult(
        intent="ADD_ENTRIES",
        ops=[
            dict(kind="WORK", employer="शर्मा जी", date="2026-10-27", days=2.5, rate_inr=None),
            dict(kind="PAYMENT", employer="शर्मा जी", date="2026-10-27", amount_inr=200),
        ],
        missing=["rate"],
        spoken_employer="शर्मा जी",
    )
    assert keypad_eligible_field(initial) == "rate"

    # Direct validator bound check when calling fill_keypad_field directly
    for bad in ("0", "0500", "5.5", "1000000000", 500, True, None):
        with pytest.raises(ValueError):
            fill_keypad_field(initial, "rate", bad)

    # Wrong field rejected
    with pytest.raises(ValueError, match="clarification_field_mismatch"):
        fill_keypad_field(initial, "amount", "600")
    with pytest.raises(ValueError, match="unsupported_keypad_field"):
        fill_keypad_field(initial, "days", "2")

    filled = fill_keypad_field(initial, "rate", "600")
    assert filled.missing == []
    assert filled.ops[0]["rate_inr"] == 600
    assert filled.ops[0]["days"] == 2.5
    assert filled.ops[0]["employer"] == "शर्मा जी"
    assert filled.ops[1]["amount_inr"] == 200  # Immutable original amount is never overwritten


def test_keypad_eligibility_rejects_non_numeric_or_flagged_or_unsupported_ops():
    # Missing employer first -> not keypad eligible
    r_emp = ParseResult(
        intent="ADD_ENTRIES",
        ops=[dict(kind="WORK", employer=None, date="2026-10-27", days=1.0, rate_inr=None)],
        missing=["employer", "rate"],
    )
    assert keypad_eligible_field(r_emp) is None

    # Missing days first -> not keypad eligible
    r_days = ParseResult(
        intent="ADD_ENTRIES",
        ops=[dict(kind="WORK", employer="शर्मा जी", date="2026-10-27", days=None, rate_inr=None)],
        missing=["days", "rate"],
    )
    assert keypad_eligible_field(r_days) is None

    # Flagged parse -> not keypad eligible
    r_flagged = ParseResult(
        intent="ADD_ENTRIES",
        ops=[dict(kind="WORK", employer="शर्मा जी", date="2026-10-27", days=1.0, rate_inr=None)],
        missing=["rate"],
        flags=["ambiguous_number"],
    )
    assert keypad_eligible_field(r_flagged) is None
    with pytest.raises(ValueError, match="invalid_clarification_state"):
        fill_keypad_field(r_flagged, "rate", "500")

    # Unsupported operation kind -> rejected
    r_void = ParseResult(
        intent="ADD_ENTRIES",
        ops=[dict(kind="VOID", employer="शर्मा जी", date="2026-10-27", amount_inr=None)],
        missing=["amount"],
    )
    assert keypad_eligible_field(r_void) is None
    with pytest.raises(ValueError, match="unsupported_operation_kind"):
        fill_keypad_field(r_void, "amount", "500")


# ---------------------------------------------------------------------------
# 2. Schema Validation, 422 Redaction & Unknown Fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_payload,secret_marker",
    [
        ({"revision": "abc123", "field": "rate", "value": "5.5"}, "5.5"),
        ({"revision": "abc123", "field": "rate", "value": "0500"}, "0500"),
        ({"revision": "abc123", "field": "rate", "value": "0"}, "0"),
        ({"revision": "abc123", "field": "rate", "value": "-500"}, "-500"),
        ({"revision": "abc123", "field": "rate", "value": "+500"}, "+500"),
        ({"revision": "abc123", "field": "rate", "value": " 777 "}, "777"),
        ({"revision": "abc123", "field": "rate", "value": "1234567890"}, "1234567890"),
        ({"revision": "abc123", "field": "rate", "value": 987654}, "987654"),
        ({"revision": "abc123", "field": "rate", "value": True}, "True"),
        ({"revision": "abc123", "field": "rate", "value": None}, "None"),
        ({"revision": "abc123", "field": "days", "value": "8888"}, "8888"),
        ({"revision": "UPPER_BAD", "field": "rate", "value": "7654"}, "7654"),
        ({"revision": "abc123", "field": "rate", "value": "6543", "extra_field": "999111"}, "6543"),
    ],
)
def test_keypad_422_redacts_digits_and_rejects_unknown_fields_while_preserving_other_routes(
    app_ctx, bad_payload, secret_marker
):
    client, _, _ = app_ctx
    _, headers = create_worker(client)
    res = submit_keypad(client, headers, bad_payload)
    assert res.status_code == 422
    assert res.json() == {"detail": "invalid_keypad_input"}
    assert secret_marker not in res.text

    # Existing routes keep standard FastAPI validation error structure
    confirm_422 = client.post("/api/confirm", headers=headers, json={"batch_id": "", "answer": "maybe"})
    assert confirm_422.status_code == 422
    assert isinstance(confirm_422.json()["detail"], list)


# ---------------------------------------------------------------------------
# 3. End-to-End Rate/Amount Keypad Flows, Zero Premature Writes & Gates
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "clip,expected_field,typed_val,expected_days,expected_earned,expected_received,expected_balance",
    [
        ("work_two_days_missing_rate", "rate", "650", 2.0, 1300, 0, 1300),
        ("paid_missing_amount", "amount", "450", 0, 0, 450, -450),
        ("advance_missing_amount", "amount", "800", 0, 0, 800, -800),
    ],
)
def test_keypad_rate_and_amount_write_zero_entries_until_final_yes(
    app_ctx,
    clip,
    expected_field,
    typed_val,
    expected_days,
    expected_earned,
    expected_received,
    expected_balance,
):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)

    turn1 = speak(client, headers, clip)
    assert turn1["state"] == "NEEDS_CLARIFICATION"
    assert "keypad" in turn1
    assert turn1["keypad"]["field"] == expected_field
    rev = turn1["keypad"]["revision"]
    assert isinstance(rev, str) and len(rev) == 32

    # Keypad submit transitions to IDENTITY (new employer शर्मा जी) with zero DB entries/employers
    step2 = submit_keypad(
        client,
        headers,
        {"revision": rev, "field": expected_field, "value": typed_val},
    )
    assert step2.status_code == 200, step2.text
    proposal = step2.json()
    assert proposal["state"] == "AWAITING_CONFIRM"
    assert proposal["confirmation_stage"] == "IDENTITY"
    assert "keypad" not in proposal
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []

    # Acknowledge IDENTITY -> PLAUSIBILITY (for overpayment when paid/advance with 0 opening balance) or FINAL
    ack1 = client.post(
        "/api/confirm",
        headers=headers,
        json={"batch_id": proposal["batch_id"], "answer": "yes"},
    ).json()
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []

    if expected_received > 0:
        # G3 overpayment gate fires because opening balance is 0
        assert ack1["confirmation_stage"] == "PLAUSIBILITY"
        ack2 = client.post(
            "/api/confirm",
            headers=headers,
            json={"batch_id": ack1["batch_id"], "answer": "yes"},
        ).json()
        assert ack2["confirmation_stage"] == "FINAL"
        final_batch = ack2["batch_id"]
    else:
        assert ack1["confirmation_stage"] == "FINAL"
        final_batch = ack1["batch_id"]

    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []

    # Final yes commits atomically
    committed = client.post(
        "/api/confirm",
        headers=headers,
        json={"batch_id": final_batch, "answer": "yes"},
    ).json()
    assert committed["state"] == "COMMITTED"

    emps = client.get("/api/employers", headers=headers).json()
    assert len(emps) == 1
    assert emps[0]["earned"] == expected_earned
    assert emps[0]["received"] == expected_received
    assert emps[0]["balance_inr"] == expected_balance
    assert emps[0]["days_total"] == expected_days

    ledger_rows = client.get("/api/ledger", headers=headers).json()
    assert len(ledger_rows) == 1
    assert len(ledger_rows[0]["sources"]) == 1
    assert ledger_rows[0]["sources"][0]["utterance_id"] == turn1["utterance_id"]
    assert len(ledger_rows[0]["keypad_inputs"]) == 1
    assert ledger_rows[0]["keypad_inputs"][0]["field"] == expected_field
    assert ledger_rows[0]["keypad_inputs"][0]["value_inr"] == int(typed_val)
    assert ledger_rows[0]["keypad_inputs"][0]["status"] == "COMMITTED"
    assert client.get("/api/integrity", headers=headers).json()["status"] == "OK"


def test_plausibility_g3_and_duplicate_g6_still_fire_on_keypad_clarified_entries(app_ctx):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger

    # Pre-seed employer शर्मा जी
    with ledger.transaction() as conn:
        conn.execute(
            insert(employers).values(
                id="emp-sharma",
                worker_id=worker,
                name="शर्मा जी",
                name_norm="शर्मा जी",
                created_at="2026-10-01T00:00:00+05:30",
            )
        )

    # 1. High rate (5000 > 3000) via keypad triggers PLAUSIBILITY -> FINAL
    t1 = speak(client, headers, "work_missing_rate")
    p1 = submit_keypad(
        client,
        headers,
        {"revision": t1["keypad"]["revision"], "field": "rate", "value": "5000"},
    ).json()
    assert p1["confirmation_stage"] == "PLAUSIBILITY"
    assert client.get("/api/ledger", headers=headers).json() == []
    f1 = client.post(
        "/api/confirm", headers=headers, json={"batch_id": p1["batch_id"], "answer": "yes"}
    ).json()
    assert f1["confirmation_stage"] == "FINAL"
    c1 = client.post(
        "/api/confirm", headers=headers, json={"batch_id": f1["batch_id"], "answer": "yes"}
    ).json()
    assert c1["state"] == "COMMITTED"

    # 2. Repeating the same 5000 rate within 10 minutes triggers PLAUSIBILITY -> DUPLICATE -> FINAL
    t2 = speak(client, headers, "work_missing_rate")
    p2 = submit_keypad(
        client,
        headers,
        {"revision": t2["keypad"]["revision"], "field": "rate", "value": "5000"},
    ).json()
    assert p2["confirmation_stage"] == "PLAUSIBILITY"
    d2 = client.post(
        "/api/confirm", headers=headers, json={"batch_id": p2["batch_id"], "answer": "yes"}
    ).json()
    assert d2["confirmation_stage"] == "DUPLICATE"
    f2 = client.post(
        "/api/confirm", headers=headers, json={"batch_id": d2["batch_id"], "answer": "yes"}
    ).json()
    assert f2["confirmation_stage"] == "FINAL"
    assert len(client.get("/api/ledger", headers=headers).json()) == 1
    c2 = client.post(
        "/api/confirm", headers=headers, json={"batch_id": f2["batch_id"], "answer": "yes"}
    ).json()
    assert c2["state"] == "COMMITTED"
    assert len(client.get("/api/ledger", headers=headers).json()) == 2


# ---------------------------------------------------------------------------
# 4. Mixed Voice <-> Keypad Ordering & Midnight Date Preservation
# ---------------------------------------------------------------------------


def test_mixed_voice_and_keypad_multi_field_clarifications(app_ctx):
    client, _, _ = app_ctx
    _, headers = create_worker(client)

    # Case A: missing employer (voice), days (voice), rate (keypad)
    t0 = speak(client, headers, "missing_all")
    assert t0["state"] == "NEEDS_CLARIFICATION"
    assert "keypad" not in t0  # employer is not keypad-eligible

    t1 = speak(client, headers, "name_sharma")
    assert t1["state"] == "NEEDS_CLARIFICATION"
    assert "keypad" not in t1  # days is not keypad-eligible

    t2 = speak(client, headers, "days_two")
    assert t2["state"] == "NEEDS_CLARIFICATION"
    assert t2["keypad"]["field"] == "rate"

    p_a = submit_keypad(
        client,
        headers,
        {"revision": t2["keypad"]["revision"], "field": "rate", "value": "550"},
    ).json()
    assert p_a["state"] == "AWAITING_CONFIRM"
    assert p_a["confirmation_stage"] == "IDENTITY"
    f_a = client.post(
        "/api/confirm", headers=headers, json={"batch_id": p_a["batch_id"], "answer": "yes"}
    ).json()
    assert f_a["confirmation_stage"] == "FINAL"
    c_a = client.post(
        "/api/confirm", headers=headers, json={"batch_id": f_a["batch_id"], "answer": "yes"}
    ).json()
    assert c_a["state"] == "COMMITTED"
    assert c_a["balance_snapshot"][0]["earned"] == 1100

    # Case B: missing amount AND rate ("आज शर्मा जी के यहाँ दो दिन काम किया दिहाड़ी पैसे मिले")
    # Order of missing_fields: ["amount", "rate"]
    # Step 0: keypad for amount (300) -> Step 1: voice for rate ("पाँच सौ" = 500)
    b0 = speak(client, headers, "work_and_paid_missing_both")
    assert b0["state"] == "NEEDS_CLARIFICATION"
    assert b0["keypad"]["field"] == "amount"

    b1 = submit_keypad(
        client,
        headers,
        {"revision": b0["keypad"]["revision"], "field": "amount", "value": "300"},
    ).json()
    assert b1["state"] == "NEEDS_CLARIFICATION"
    assert b1["keypad"]["field"] == "rate"
    assert b1["keypad"]["revision"] != b0["keypad"]["revision"]

    # Provide second missing field ("rate") by voice instead of keypad
    b2 = speak(client, headers, "rate_500")
    assert b2["state"] == "AWAITING_CONFIRM"
    assert b2["confirmation_stage"] == "FINAL"
    assert [op["amount_inr"] if op["kind"] == "PAYMENT" else op["rate_inr"] for op in b2["ops_preview"]] == [
        500,
        300,
    ]
    c_b = client.post(
        "/api/confirm", headers=headers, json={"batch_id": b2["batch_id"], "answer": "yes"}
    ).json()
    assert c_b["state"] == "COMMITTED"
    # Total earned: 1100 + (2 * 500) = 2100; received: 300; balance: 1800
    assert c_b["balance_snapshot"][0]["balance_inr"] == 1800

    # Case C: keypad -> keypad for both missing fields ("amount" then "rate")
    c0 = speak(client, headers, "work_and_paid_missing_both")
    c1 = submit_keypad(
        client,
        headers,
        {"revision": c0["keypad"]["revision"], "field": "amount", "value": "250"},
    ).json()
    assert c1["state"] == "NEEDS_CLARIFICATION"
    assert c1["keypad"]["field"] == "rate"
    c2 = submit_keypad(
        client,
        headers,
        {"revision": c1["keypad"]["revision"], "field": "rate", "value": "600"},
    ).json()
    assert c2["state"] == "AWAITING_CONFIRM"
    assert c2["confirmation_stage"] == "FINAL"
    done_c = client.post(
        "/api/confirm", headers=headers, json={"batch_id": c2["batch_id"], "answer": "yes"}
    ).json()
    assert done_c["state"] == "COMMITTED"
    # Total earned: 2100 + (2 * 600) = 3300; received: 300 + 250 = 550; balance: 2750
    assert done_c["balance_snapshot"][0]["balance_inr"] == 2750


def test_source_date_preserved_across_ist_midnight_when_keypad_submitted_next_day(app_ctx, monkeypatch):
    client, _, _ = app_ctx
    _, headers = create_worker(client)

    clock = [datetime(2026, 10, 27, 23, 59, 30, tzinfo=ZoneInfo("Asia/Kolkata"))]
    monkeypatch.setattr(main, "now", lambda: clock[0])
    monkeypatch.setattr(service, "now", lambda: clock[0])

    turn1 = speak(client, headers, "work_missing_rate")
    assert turn1["state"] == "NEEDS_CLARIFICATION"
    rev = turn1["keypad"]["revision"]

    # Advance clock across IST midnight to 2026-10-28 00:01:00
    clock[0] += timedelta(seconds=90)
    proposal = submit_keypad(
        client,
        headers,
        {"revision": rev, "field": "rate", "value": "500"},
    ).json()
    assert proposal["state"] == "AWAITING_CONFIRM"
    assert proposal["ops_preview"][0]["date"] == "2026-10-27"

    final = client.post(
        "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
    ).json()
    saved = client.post(
        "/api/confirm", headers=headers, json={"batch_id": final["batch_id"], "answer": "yes"}
    ).json()
    assert saved["state"] == "COMMITTED"
    entries_list = client.get("/api/ledger", headers=headers).json()
    assert entries_list[0]["work_date"] == "2026-10-27"


# ---------------------------------------------------------------------------
# 5. Stale, Replayed, Foreign, Expired, Wrong-Field & Retry Preservation
# ---------------------------------------------------------------------------


def test_foreign_stale_replayed_expired_and_wrong_field_keypad_requests_fail_closed(app_ctx):
    client, _, _ = app_ctx
    worker_a, headers_a = create_worker(client)
    worker_b, headers_b = create_worker(client)
    ledger = client.app.state.ledger

    # 1. Idle worker has no pending clarification
    idle_res = submit_keypad(client, headers_a, {"revision": "a" * 32, "field": "rate", "value": "500"})
    assert idle_res.status_code == 409
    assert idle_res.json()["detail"] == "no_pending_clarification"

    # 2. Start pending clarification on Worker A
    turn1 = speak(client, headers_a, "work_missing_rate")
    rev = turn1["keypad"]["revision"]

    # Foreign profile B cannot submit Worker A's revision
    foreign_res = submit_keypad(client, headers_b, {"revision": rev, "field": "rate", "value": "500"})
    assert foreign_res.status_code == 409

    # Wrong field on Worker A fails closed without consuming revision
    wrong_field = submit_keypad(client, headers_a, {"revision": rev, "field": "amount", "value": "500"})
    assert wrong_field.status_code == 409
    assert wrong_field.json()["detail"] == "clarification_field_mismatch"

    # Wrong revision on Worker A fails closed without consuming revision
    wrong_rev = submit_keypad(client, headers_a, {"revision": "b" * 32, "field": "rate", "value": "500"})
    assert wrong_rev.status_code == 409
    assert wrong_rev.json()["detail"] == "clarification_expired_or_replaced"

    with ledger.engine.connect() as conn:
        assert conn.execute(select(keypad_inputs)).all() == []

    # Valid submission succeeds once
    ok_res = submit_keypad(client, headers_a, {"revision": rev, "field": "rate", "value": "500"})
    assert ok_res.status_code == 200
    assert ok_res.json()["state"] == "AWAITING_CONFIRM"

    # Replaying the same revision fails closed
    replay_res = submit_keypad(client, headers_a, {"revision": rev, "field": "rate", "value": "500"})
    assert replay_res.status_code == 409
    assert replay_res.json()["detail"] == "no_pending_clarification"

    # 3. Expired clarification fails closed and marks contributing sources REJECTED
    turn_exp = speak(client, headers_a, "work_missing_rate")
    rev_exp = turn_exp["keypad"]["revision"]
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker_a)
            .values(expires_at=(service.now() - timedelta(seconds=1)).isoformat())
        )
    exp_res = submit_keypad(client, headers_a, {"revision": rev_exp, "field": "rate", "value": "500"})
    assert exp_res.status_code == 409
    assert exp_res.json()["detail"] == "clarification_expired_or_replaced"
    assert ledger.state(worker_a)[0] == "IDLE"
    with ledger.engine.connect() as conn:
        u_status = conn.scalar(select(utterances.c.status).where(utterances.c.id == turn_exp["utterance_id"]))
        assert u_status == "REJECTED"


def test_failed_voice_clarification_preserves_attempts_and_rotates_keypad_revision(app_ctx):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger

    t1 = speak(client, headers, "work_missing_rate")
    rev1 = t1["keypad"]["revision"]

    # First bad voice answer ("दो-तीन सौ") increments attempts to 1 and issues a fresh keypad revision
    bad1 = speak(client, headers, "bad_number")
    assert bad1["state"] == "NEEDS_CLARIFICATION"
    assert ledger.state(worker)[1]["attempts"] == 1
    rev2 = bad1["keypad"]["revision"]
    assert rev2 != rev1

    # Old revision rev1 is now stale
    stale = submit_keypad(client, headers, {"revision": rev1, "field": "rate", "value": "500"})
    assert stale.status_code == 409

    # New revision rev2 works
    ok = submit_keypad(client, headers, {"revision": rev2, "field": "rate", "value": "500"})
    assert ok.status_code == 200
    assert ok.json()["state"] == "AWAITING_CONFIRM"


# ---------------------------------------------------------------------------
# 6. Tampering, Rollback, Lifecycle Rejection, Restart, Export, Purge & Upgrade
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tamper_kind",
    [
        "payload_ops_value",
        "payload_keypad_value",
        "payload_keypad_dropped",
        "db_keypad_value",
        "db_keypad_status_rejected",
        "stage_ack_tampered",
    ],
)
def test_tampering_with_typed_evidence_or_payload_is_rejected_at_confirm(app_ctx, tamper_kind):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger

    t1 = speak(client, headers, "work_missing_rate")
    p1 = submit_keypad(
        client,
        headers,
        {"revision": t1["keypad"]["revision"], "field": "rate", "value": "500"},
    ).json()
    assert p1["confirmation_stage"] == "IDENTITY"
    final = client.post(
        "/api/confirm", headers=headers, json={"batch_id": p1["batch_id"], "answer": "yes"}
    ).json()
    assert final["confirmation_stage"] == "FINAL"
    batch_id = final["batch_id"]

    _, payload = ledger.state(worker)
    kp_id = payload["keypad_inputs"][0]["keypad_id"]

    with ledger.transaction() as conn:
        if tamper_kind == "payload_ops_value":
            payload["ops"][0]["rate_inr"] = 900
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(payload_json=json.dumps(payload))
            )
        elif tamper_kind == "payload_keypad_value":
            payload["keypad_inputs"][0]["value_inr"] = 900
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(payload_json=json.dumps(payload))
            )
        elif tamper_kind == "payload_keypad_dropped":
            payload["keypad_inputs"] = []
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(payload_json=json.dumps(payload))
            )
        elif tamper_kind == "db_keypad_value":
            conn.execute(update(keypad_inputs).where(keypad_inputs.c.id == kp_id).values(value_inr=900))
        elif tamper_kind == "db_keypad_status_rejected":
            conn.execute(update(keypad_inputs).where(keypad_inputs.c.id == kp_id).values(status="REJECTED"))
        elif tamper_kind == "stage_ack_tampered":
            ack_id = payload["stage_acks"]["IDENTITY"]
            row = conn.execute(select(audit.c.detail_json).where(audit.c.id == ack_id)).first()
            detail = json.loads(row.detail_json)
            detail["keypad_inputs"][0]["value_inr"] = 999
            conn.execute(update(audit).where(audit.c.id == ack_id).values(detail_json=json.dumps(detail)))

    res = client.post("/api/confirm", headers=headers, json={"batch_id": batch_id, "answer": "yes"})
    assert res.status_code == 409
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []


@pytest.mark.parametrize("abandon_mode", ["button_no", "voice_no", "replace", "expire"])
def test_abandoned_proposals_reject_keypad_rows_without_entries(app_ctx, abandon_mode):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger

    t1 = speak(client, headers, "work_missing_rate")
    p1 = submit_keypad(
        client,
        headers,
        {"revision": t1["keypad"]["revision"], "field": "rate", "value": "500"},
    ).json()

    if abandon_mode == "button_no":
        res = client.post("/api/confirm", headers=headers, json={"batch_id": p1["batch_id"], "answer": "no"})
        assert res.status_code == 200
    elif abandon_mode == "voice_no":
        res = speak(client, headers, "no")
        assert res["state"] == "REJECTED"
    elif abandon_mode == "replace":
        res = speak(client, headers, "new_complete")
        assert res["state"] == "AWAITING_CONFIRM"
    elif abandon_mode == "expire":
        with ledger.transaction() as conn:
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(expires_at=(service.now() - timedelta(seconds=1)).isoformat())
            )
        assert ledger.state(worker)[0] == "IDLE"

    with ledger.engine.connect() as conn:
        kp_rows = (
            conn.execute(select(keypad_inputs).where(keypad_inputs.c.worker_id == worker)).mappings().all()
        )
        assert len(kp_rows) == 1
        assert kp_rows[0]["status"] == "REJECTED"
    assert client.get("/api/ledger", headers=headers).json() == []


def test_failed_prepare_rolls_back_and_revision_can_be_retried(app_ctx, monkeypatch):
    client, _, _ = app_ctx
    worker, headers = create_worker(client)
    ledger = client.app.state.ledger
    turn = speak(client, headers, "work_missing_rate")
    revision = turn["keypad"]["revision"]
    original = ledger._prepare_in_tx

    def fail(*args, **kwargs):
        raise ValueError("synthetic_prepare_failure")

    monkeypatch.setattr(ledger, "_prepare_in_tx", fail)
    assert (
        submit_keypad(client, headers, {"revision": revision, "field": "rate", "value": "500"}).status_code
        == 409
    )
    with ledger.engine.connect() as conn:
        assert conn.execute(select(keypad_inputs)).all() == []
        assert conn.execute(select(audit).where(audit.c.event == "KEYPAD_INPUT_ACCEPTED")).all() == []
    assert ledger.state(worker)[1]["clarification_revision"] == revision
    monkeypatch.setattr(ledger, "_prepare_in_tx", original)
    result = submit_keypad(client, headers, {"revision": revision, "field": "rate", "value": "500"})
    assert result.status_code == 200 and result.json()["confirmation_stage"] == "IDENTITY"


def test_restart_export_and_purge_preserve_typed_evidence_and_other_worker(app_ctx):
    client, cfg, _ = app_ctx
    worker, headers = create_worker(client)
    other, other_headers = create_worker(client)
    turn = speak(client, headers, "work_missing_rate")
    proposal = submit_keypad(
        client, headers, {"revision": turn["keypad"]["revision"], "field": "rate", "value": "500"}
    ).json()
    old = client.app.state.ledger
    restarted = Ledger(cfg.db_url, gate_policy=cfg.gate_policy())
    client.app.state.ledger = restarted
    try:
        for stage in ["IDENTITY", "FINAL"]:
            assert proposal["confirmation_stage"] == stage
            response = client.post(
                "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
            )
            assert response.status_code == 200, response.text
            proposal = response.json()
        assert proposal["state"] == "COMMITTED"
        exported = client.get("/api/export.json", headers=headers).json()
        assert exported["keypad_inputs"][0]["value_inr"] == 500
        assert exported["keypad_inputs"][0]["status"] == "COMMITTED"
        assert exported["entries"][0]["keypad_inputs"][0]["value_inr"] == 500
        assert all(s["role"] != "KEYPAD" for s in exported["entries"][0]["sources"])
        assert client.get("/api/export.json", headers=other_headers).json()["keypad_inputs"] == []
        assert client.delete("/api/me", headers=headers).status_code == 204
        with restarted.engine.connect() as conn:
            for table in [keypad_inputs, entry_keypad_inputs, audit, utterances, entries]:
                assert conn.execute(select(table).where(table.c.worker_id == worker)).all() == []
        assert client.get("/api/ledger", headers=other_headers).status_code == 200
        assert restarted.authenticate(other_headers["Authorization"][7:]) == other
    finally:
        restarted.engine.dispose()
        client.app.state.ledger = old


def test_upgrade_without_keypad_tables_preserves_existing_hash_chain(tmp_path):
    path = tmp_path / "legacy.db"
    ledger = Ledger(f"sqlite:///{path}")
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(
        worker,
        [
            {
                "kind": "WORK",
                "employer": "test",
                "date": service.now().date().isoformat(),
                "days": 1,
                "rate_inr": 500,
            }
        ],
    )
    ledger.confirm(worker, batch, True)
    original = ledger.entries(worker)[0]["entry_hash"]
    ledger.engine.dispose()
    with sqlite3.connect(path) as conn:
        conn.execute("DROP TABLE entry_keypad_inputs")
        conn.execute("DROP TABLE keypad_inputs")
    upgraded = Ledger(f"sqlite:///{path}")
    try:
        assert upgraded.integrity(worker)["status"] == "OK"
        assert upgraded.entries(worker)[0]["entry_hash"] == original
        assert upgraded.export_keypad_inputs(worker) == []
    finally:
        upgraded.engine.dispose()


def test_malformed_operation_kind_is_ineligible_without_container_errors():
    for bad_kind in ([], {}, None, True):
        result = ParseResult(intent="ADD_ENTRIES", ops=[{"kind": bad_kind}], missing=["rate"])
        assert keypad_eligible_field(result) is None
