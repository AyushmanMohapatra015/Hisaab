import io
import json
import struct
import wave
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, select, update

from app import main
from app.audio.retention import cleanup_audio
from app.config import Settings
from app.ledger import service
from app.ledger.gates import GatePolicy, evaluate_gates
from app.ledger.models import audit, conversation, employers, entry_sources, utterances
from app.ledger.provenance import source
from app.ledger.service import Ledger
from app.ledger.validation import validate_operations
from app.nlu.parse import parse

TODAY = datetime(2026, 10, 28, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata"))


def clip(seed: int = 0) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav_file.writeframes(struct.pack("<h", seed) * 16000)
    return buf.getvalue()


@pytest.fixture
def clock(monkeypatch):
    current = [TODAY]
    monkeypatch.setattr(service, "now", lambda: current[0])
    monkeypatch.setattr(main, "now", lambda: current[0])
    return current


@pytest.fixture
def ledger_ctx(tmp_path, clock):
    ledger = Ledger(f"sqlite:///{tmp_path / 'gates.db'}")
    worker, _ = ledger.create_profile()
    yield ledger, worker, clock
    ledger.engine.dispose()


def record_clip(ledger, worker, text: str, clip_id: str, created_at: str | None = None):
    with ledger.transaction() as conn:
        conn.execute(
            insert(utterances).values(
                id=clip_id,
                worker_id=worker,
                audio_sha256=f"sha-{clip_id}",
                stt_verbatim=text,
                status="PARSED",
                created_at=created_at or service.now().isoformat(),
            )
        )
    return source(clip_id, f"sha-{clip_id}")


# --- 1. Pure Policy & Settings Boolean/Env-String Validation Tests ---


@pytest.mark.parametrize(
    "kwargs",
    [
        {"min_rate_inr": True},
        {"max_rate_inr": False},
        {"min_rate_inr": 0},
        {"min_rate_inr": 3001, "max_rate_inr": 3000},
        {"min_days": True},
        {"max_days": False},
        {"min_days": 0.0},
        {"min_days": 0.25},
        {"max_days": float("nan")},
        {"max_days": float("inf")},
        {"min_days": 10.0, "max_days": 5.0},
        {"max_payment_inr": 0},
        {"max_payment_inr": True},
        {"duplicate_window_seconds": 0},
        {"duplicate_window_seconds": -10},
        {"duplicate_window_seconds": True},
    ],
)
def test_gate_policy_rejects_malformed_bounds(kwargs):
    with pytest.raises(ValueError):
        GatePolicy(**kwargs)


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("plausibility_min_rate_inr", True),
        ("plausibility_max_rate_inr", False),
        ("plausibility_min_days", True),
        ("plausibility_max_days", False),
        ("plausibility_max_payment_inr", True),
        ("duplicate_window_seconds", True),
        ("plausibility_min_rate_inr", 100.5),
        ("plausibility_min_rate_inr", "true"),
        ("plausibility_min_days", 0.25),
        ("plausibility_min_rate_inr", 4000),
    ],
)
def test_settings_rejects_booleans_and_invalid_bounds_before_coercion(field, bad_value):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **{field: bad_value})


def test_settings_accepts_valid_environment_strings(monkeypatch):
    monkeypatch.setenv("PLAUSIBILITY_MIN_RATE_INR", "150")
    monkeypatch.setenv("PLAUSIBILITY_MAX_RATE_INR", "2500")
    monkeypatch.setenv("PLAUSIBILITY_MIN_DAYS", "0.5")
    monkeypatch.setenv("PLAUSIBILITY_MAX_DAYS", "20.5")
    monkeypatch.setenv("PLAUSIBILITY_MAX_PAYMENT_INR", "50000")
    monkeypatch.setenv("DUPLICATE_WINDOW_SECONDS", "300")
    cfg = Settings(_env_file=None)
    policy = cfg.gate_policy()
    assert policy.min_rate_inr == 150
    assert policy.max_rate_inr == 2500
    assert policy.min_days == 0.5
    assert policy.max_days == 20.5
    assert policy.max_payment_inr == 50000
    assert policy.duplicate_window_seconds == 300


@pytest.mark.parametrize(
    "rate,expected_plausible",
    [(99, True), (100, False), (3000, False), (3001, True)],
)
def test_g3_rate_boundaries(rate, expected_plausible):
    ops = validate_operations(
        [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-28", "days": 1, "rate_inr": rate}],
        today=TODAY.date(),
    )
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_id="emp-1",
        employer_balances={"emp-1": 0},
        active_entries=[],
        current_time=TODAY,
    )
    assert ev.needs_plausibility is expected_plausible
    if expected_plausible:
        assert ev.plausibility_reasons[0]["code"] == "rate_out_of_bounds"


@pytest.mark.parametrize(
    "days,expected_plausible",
    [(0.5, False), (31.0, False), (31.5, True), (35.0, True)],
)
def test_g3_days_boundaries_and_strict_invalid_days(days, expected_plausible):
    ops = validate_operations(
        [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-28", "days": days, "rate_inr": 500}],
        today=TODAY.date(),
    )
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_id="emp-1",
        employer_balances={"emp-1": 0},
        active_entries=[],
        current_time=TODAY,
    )
    assert ev.needs_plausibility is expected_plausible
    if expected_plausible:
        assert ev.plausibility_reasons[0]["code"] == "days_out_of_bounds"

    for invalid_day in [0, 0.25, float("nan")]:
        with pytest.raises(ValueError):
            validate_operations(
                [
                    {
                        "kind": "WORK",
                        "employer": "शर्मा जी",
                        "date": "2026-10-28",
                        "days": invalid_day,
                        "rate_inr": 500,
                    }
                ],
                today=TODAY.date(),
            )


@pytest.mark.parametrize("kind", ["PAYMENT", "ADVANCE"])
@pytest.mark.parametrize("amount,expected_limit_flag", [(100000, False), (100001, True)])
def test_g3_received_amount_ceiling(kind, amount, expected_limit_flag):
    ops = validate_operations(
        [{"kind": kind, "employer": "शर्मा जी", "date": "2026-10-28", "amount_inr": amount}],
        today=TODAY.date(),
    )
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_id="emp-1",
        employer_balances={"emp-1": 200000},
        active_entries=[],
        current_time=TODAY,
    )
    codes = [r["code"] for r in ev.plausibility_reasons]
    assert ("payment_exceeds_limit" in codes) is expected_limit_flag


@pytest.mark.parametrize(
    "opening,earnings_rate,receipts,expect_overpayment",
    [
        (0, 0, [1], True),
        (-200, 0, [100], True),
        (-200, 500, [400], True),
        (300, 500, [800], False),
        (300, 500, [801], True),
        (300, 500, [400, 401], True),
    ],
)
def test_g3_overpayment_zero_negative_equal_exceeding_and_split_receipts(
    opening, earnings_rate, receipts, expect_overpayment
):
    raw_ops = []
    if earnings_rate > 0:
        raw_ops.append(
            {
                "kind": "WORK",
                "employer": "शर्मा जी",
                "date": "2026-10-28",
                "days": 1,
                "rate_inr": earnings_rate,
            }
        )
    for amt in receipts:
        raw_ops.append({"kind": "PAYMENT", "employer": "शर्मा जी", "date": "2026-10-28", "amount_inr": amt})
    ops = validate_operations(raw_ops, today=TODAY.date())
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_id="emp-sharma",
        employer_balances={"emp-sharma": opening},
        active_entries=[],
        current_time=TODAY,
    )
    codes = [r["code"] for r in ev.plausibility_reasons]
    assert ("overpayment" in codes) is expect_overpayment


def test_mixed_employers_reject_single_employer_id_and_isolate_per_employer_balances():
    ops = validate_operations(
        [
            {"kind": "WORK", "employer": "अल्फा", "date": "2026-10-28", "days": 1, "rate_inr": 1000},
            {"kind": "PAYMENT", "employer": "बीटा", "date": "2026-10-28", "amount_inr": 200},
        ],
        today=TODAY.date(),
    )
    # Alpha's balance must not mask Beta's payment through a shared employer ID.
    with pytest.raises(ValueError, match="mixed_employers_with_single_id"):
        evaluate_gates(
            ops,
            policy=GatePolicy(),
            employer_id="emp-alpha",
            employer_balances={"emp-alpha": 5000, "emp-beta": 0},
            active_entries=[],
            current_time=TODAY,
        )

    # Explicit mapping isolates Alpha's 5000 balance from Beta's zero balance.
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_ids_by_norm={"अल्फा": "emp-alpha", "बीटा": "emp-beta"},
        employer_balances={"emp-alpha": 5000, "emp-beta": 0},
        active_entries=[
            {
                "id": "alpha-hist",
                "employer_id": "emp-alpha",
                "kind": "PAYMENT",
                "work_date": "2026-10-28",
                "amount_inr": 200,
                "created_at": TODAY.isoformat(),
            }
        ],
        current_time=TODAY,
    )
    assert len(ev.plausibility_reasons) == 1
    assert ev.plausibility_reasons[0]["code"] == "overpayment"
    assert ev.plausibility_reasons[0]["employer_id"] == "emp-beta"
    # Alpha's 200-rupee history does NOT trigger a duplicate for Beta's 200-rupee payment
    assert not ev.needs_duplicate


@pytest.mark.parametrize(
    "age_seconds,emp_id,work_date,amount,expect_dup",
    [
        (599, "emp-1", "2026-10-28", 500, True),
        (600, "emp-1", "2026-10-28", 500, True),
        (601, "emp-1", "2026-10-28", 500, False),
        (10, "emp-2", "2026-10-28", 500, False),
        (10, "emp-1", "2026-10-27", 500, False),
        (10, "emp-1", "2026-10-28", 501, False),
    ],
)
def test_g6_duplicate_window_and_key_boundaries(age_seconds, emp_id, work_date, amount, expect_dup):
    ops = validate_operations(
        [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-28", "days": 1, "rate_inr": 500}],
        today=TODAY.date(),
    )
    active = [
        {
            "id": "entry-old",
            "employer_id": emp_id,
            "kind": "WORK",
            "work_date": work_date,
            "amount_inr": amount,
            "created_at": (TODAY - timedelta(seconds=age_seconds)).isoformat(),
        }
    ]
    ev = evaluate_gates(
        ops,
        policy=GatePolicy(),
        employer_id="emp-1",
        employer_balances={"emp-1": 500},
        active_entries=active,
        current_time=TODAY,
    )
    assert ev.needs_duplicate is expect_dup


# --- 2. Triage Blocker #1: Exact Source Extension & Unacked Clip Injection Tests ---


@pytest.mark.parametrize("target_stage", ["IDENTITY", "PLAUSIBILITY", "DUPLICATE"])
def test_button_acknowledged_stage_rejects_injected_owned_positive_stage_clip(ledger_ctx, target_stage):
    ledger, worker, clock = ledger_ctx
    if target_stage in {"PLAUSIBILITY", "DUPLICATE"}:
        with ledger.transaction() as conn:
            conn.execute(
                insert(employers).values(
                    id="emp-sharma",
                    worker_id=worker,
                    name="शर्मा जी",
                    name_norm="शर्मा जी",
                    created_at=(clock[0] - timedelta(minutes=15)).isoformat(),
                )
            )
    if target_stage == "DUPLICATE":
        seed_b = ledger.prepare(
            worker,
            [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-28", "days": 1, "rate_inr": 500}],
        )
        ledger.confirm(worker, seed_b, True)
        clock[0] += timedelta(minutes=1)

    text = (
        "आज शर्मा जी के यहाँ काम किया पाँच हज़ार दिहाड़ी"
        if target_stage == "PLAUSIBILITY"
        else "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"
    )
    known = ["शर्मा जी"] if target_stage != "IDENTITY" else []
    stmt = record_clip(ledger, worker, text, f"stmt-{target_stage}")
    batch = ledger.prepare(
        worker,
        parse(text, employers=known, today=clock[0].date()).ops,
        stmt["audio_sha256"],
        stmt["utterance_id"],
        sources=[stmt],
    )
    assert ledger.state(worker)[1]["stage"] == target_stage
    entries_before = len(ledger.entries(worker))
    employers_before = len(ledger.employers(worker))
    head_before = ledger.integrity(worker)["head"]

    # Button-acknowledge the stage (no confirmation_source)
    ledger.confirm(worker, batch, True)
    _, payload = ledger.state(worker)
    assert payload["stage"] == "FINAL"

    # Inject an unrelated owned positive 'हाँ' clip with that stage's confirmation role
    role_map = {
        "IDENTITY": "IDENTITY_CONFIRMATION",
        "PLAUSIBILITY": "PLAUSIBILITY_CONFIRMATION",
        "DUPLICATE": "DUPLICATE_CONFIRMATION",
    }
    rogue_clip = record_clip(ledger, worker, "हाँ", f"rogue-{target_stage}")
    rogue_clip["role"] = role_map[target_stage]
    payload["sources"].append(rogue_clip)
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )

    # Final confirmation MUST fail without writing employers, entries, or CONFIRMED audit
    with pytest.raises(ValueError, match="unacked_stage_confirmation_source"):
        ledger.confirm(worker, payload["batch_id"], True)

    assert len(ledger.entries(worker)) == entries_before
    assert len(ledger.employers(worker)) == employers_before
    assert ledger.integrity(worker)["head"] == head_before
    with ledger.engine.connect() as conn:
        confirmed_audits = conn.execute(
            select(audit).where(audit.c.worker_id == worker, audit.c.event == "CONFIRMED")
        ).all()
        assert len(confirmed_audits) == (1 if target_stage == "DUPLICATE" else 0)


# --- 3. Multi-Stage Conversation, Duplicate Aging, Policy Change, Restart & Expiry Tests ---


def pending_high_rate(ledger, worker, clock):
    text = "आज शर्मा जी के यहाँ काम किया पाँच हज़ार दिहाड़ी"
    statement = record_clip(ledger, worker, text, "statement-high")
    ledger.prepare(
        worker,
        parse(text, today=clock[0].date()).ops,
        statement["audio_sha256"],
        statement["utterance_id"],
        sources=[statement],
    )


@pytest.mark.parametrize("stage", ["IDENTITY", "PLAUSIBILITY", "DUPLICATE", "FINAL"])
def test_no_at_each_stage_rejects_without_financial_changes(ledger_ctx, stage):
    ledger, worker, clock = ledger_ctx
    if stage == "DUPLICATE":
        batch = ledger.prepare(
            worker,
            [
                dict(
                    kind="WORK",
                    employer="शर्मा जी",
                    date=clock[0].date().isoformat(),
                    days=1,
                    rate_inr=5000,
                )
            ],
        )
        ledger.confirm(worker, batch, True)
    pending_high_rate(ledger, worker, clock)
    while ledger.state(worker)[1]["stage"] != stage:
        payload = ledger.state(worker)[1]
        ledger.confirm(worker, payload["batch_id"], True)
    payload = ledger.state(worker)[1]
    before = ledger.entries(worker)
    head = ledger.integrity(worker)["head"]
    ledger.confirm(worker, payload["batch_id"], False)
    assert ledger.state(worker)[0] == "IDLE"
    assert ledger.entries(worker) == before
    assert ledger.integrity(worker)["head"] == head
    with pytest.raises(ValueError, match="no_pending_batch"):
        ledger.confirm(worker, payload["batch_id"], True)


def test_warning_ack_survives_restart_and_consumed_batches_cannot_replay(ledger_ctx):
    ledger, worker, clock = ledger_ctx
    pending_high_rate(ledger, worker, clock)
    identity = ledger.state(worker)[1]
    ledger.confirm(worker, identity["batch_id"], True)
    warning = ledger.state(worker)[1]
    ledger.confirm(worker, warning["batch_id"], True)
    final = ledger.state(worker)[1]
    reopened = Ledger(str(ledger.engine.url))
    try:
        for consumed in (identity, warning):
            with pytest.raises(ValueError, match="batch_expired_or_replaced"):
                reopened.confirm(worker, consumed["batch_id"], True)
        assert reopened.entries(worker) == []
        reopened.confirm(worker, final["batch_id"], True)
        assert len(reopened.entries(worker)) == 1
    finally:
        reopened.engine.dispose()


def test_expired_warning_cannot_acknowledge_or_write(ledger_ctx):
    ledger, worker, clock = ledger_ctx
    pending_high_rate(ledger, worker, clock)
    ledger.confirm(worker, ledger.state(worker)[1]["batch_id"], True)
    warning = ledger.state(worker)[1]
    assert warning["stage"] == "PLAUSIBILITY"
    clock[0] += timedelta(minutes=5)
    with pytest.raises(ValueError, match="batch_expired_or_replaced"):
        ledger.confirm(worker, warning["batch_id"], True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []


def test_nonpositive_spoken_warning_ack_is_rejected(ledger_ctx):
    ledger, worker, clock = ledger_ctx
    pending_high_rate(ledger, worker, clock)
    ledger.confirm(worker, ledger.state(worker)[1]["batch_id"], True)
    warning = ledger.state(worker)[1]
    negative = record_clip(ledger, worker, "नहीं", "negative-ack")
    with pytest.raises(ValueError, match="invalid_identity_confirmation"):
        ledger.confirm(
            worker,
            warning["batch_id"],
            True,
            confirmation_source={
                "utterance_id": negative["utterance_id"],
                "audio_sha256": negative["audio_sha256"],
            },
        )
    assert ledger.state(worker)[1]["batch_id"] == warning["batch_id"]
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []


def test_duplicate_window_aging_to_zero_after_duplicate_ack_still_commits_cleanly(ledger_ctx):
    ledger, worker, clock = ledger_ctx
    with ledger.transaction() as conn:
        conn.execute(
            insert(employers).values(
                id="emp-sharma",
                worker_id=worker,
                name="शर्मा जी",
                name_norm="शर्मा जी",
                created_at=(clock[0] - timedelta(minutes=20)).isoformat(),
            )
        )
    # Seed initial work entry 8 minutes ago (480s)
    clock_initial = clock[0] - timedelta(minutes=8)
    clock[0] = clock_initial
    b_seed = ledger.prepare(
        worker,
        [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-28", "days": 1, "rate_inr": 500}],
    )
    ledger.confirm(worker, b_seed, True)

    # At T+8m (480s <= 600s), repeat triggers DUPLICATE stage
    clock[0] = TODAY
    text = "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"
    s1 = record_clip(ledger, worker, text, "dup-stmt")
    b_dup = ledger.prepare(
        worker,
        parse(text, employers=["शर्मा जी"], today=clock[0].date()).ops,
        s1["audio_sha256"],
        s1["utterance_id"],
        sources=[s1],
    )
    assert ledger.state(worker)[1]["stage"] == "DUPLICATE"
    ledger.confirm(worker, b_dup, True)
    _, p_final = ledger.state(worker)
    assert p_final["stage"] == "FINAL"

    # Advance clock 3 minutes (within 5-min pending expiry, but original entry is now 11 minutes old > 600s)
    clock[0] = TODAY + timedelta(minutes=3)
    ledger.confirm(worker, p_final["batch_id"], True)
    assert len(ledger.entries(worker)) == 2
    assert ledger.employers(worker)[0]["balance_inr"] == 1000
    assert ledger.integrity(worker)["status"] == "OK"


def test_policy_change_or_cross_worker_audit_or_forged_stage_acks_fail_closed(ledger_ctx):
    ledger, worker, clock = ledger_ctx
    other_worker, _ = ledger.create_profile()
    text = "आज शर्मा जी के यहाँ काम किया पाँच हज़ार दिहाड़ी"
    s1 = record_clip(ledger, worker, text, "s-worker")
    b1 = ledger.prepare(
        worker, parse(text, today=clock[0].date()).ops, s1["audio_sha256"], s1["utterance_id"], sources=[s1]
    )
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    ledger.confirm(worker, b1, True)
    _, p_plaus = ledger.state(worker)
    assert p_plaus["stage"] == "PLAUSIBILITY"
    ledger.confirm(worker, p_plaus["batch_id"], True)
    _, p_final = ledger.state(worker)
    assert p_final["stage"] == "FINAL"

    # 1. Cross-worker audit ID injection fails
    with ledger.transaction() as conn:
        res = conn.execute(
            insert(audit).values(
                worker_id=other_worker,
                event="PLAUSIBILITY_ACKNOWLEDGED",
                detail_json=json.dumps({"worker_id": other_worker}),
                created_at=clock[0].isoformat(),
            )
        )
        foreign_audit_id = res.inserted_primary_key[0]
    tampered = dict(p_final, stage_acks=dict(p_final["stage_acks"], PLAUSIBILITY=foreign_audit_id))
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(tampered))
        )
    with pytest.raises(ValueError, match="invalid_plausibility_acknowledgement"):
        ledger.confirm(worker, p_final["batch_id"], True)

    # Restore valid payload, then change ledger.gate_policy before final confirm -> fails closed
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(p_final))
        )
    ledger.gate_policy = GatePolicy(min_rate_inr=100, max_rate_inr=2000)
    with pytest.raises(ValueError, match="gate_policy_changed"):
        ledger.confirm(worker, p_final["batch_id"], True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []


def test_retention_export_and_purge_preserve_and_clean_all_stage_confirmation_roles(tmp_path, clock):
    manifest = tmp_path / "roles.json"
    manifest.write_text(
        json.dumps(
            {
                "high.wav": {"verbatim": "आज शर्मा जी के यहाँ काम किया पाँच हज़ार दिहाड़ी"},
                "yes.wav": {"verbatim": "हाँ"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        mock_manifest=manifest,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'roles.db'}",
    )
    with TestClient(main.create_app(cfg)) as client:
        prof = client.post("/api/profile", json={}).json()
        worker_id = prof["worker_id"]
        headers = {"Authorization": f"Bearer {prof['token']}"}

        def send(name, seed):
            res = client.post(
                "/api/utterance", headers=headers, files={"audio": (f"{name}.wav", clip(seed), "audio/wav")}
            )
            assert res.status_code == 200
            return res.json()

        # First entry: IDENTITY -> PLAUSIBILITY -> FINAL -> COMMITTED
        t1 = send("high", 1)
        assert t1["confirmation_stage"] == "IDENTITY"
        t2 = send("yes", 2)
        assert t2["confirmation_stage"] == "PLAUSIBILITY"
        t3 = send("yes", 3)
        assert t3["confirmation_stage"] == "FINAL"
        t4 = send("yes", 4)
        assert t4["state"] == "COMMITTED"

        # Second identical entry 1 minute later: PLAUSIBILITY -> DUPLICATE -> FINAL -> COMMITTED
        clock[0] += timedelta(minutes=1)
        d1 = send("high", 5)
        assert d1["confirmation_stage"] == "PLAUSIBILITY"
        d2 = send("yes", 6)
        assert d2["confirmation_stage"] == "DUPLICATE"
        d3 = send("yes", 7)
        assert d3["confirmation_stage"] == "FINAL"
        d4 = send("yes", 8)
        assert d4["state"] == "COMMITTED"

        ledger = client.app.state.ledger
        head = ledger.integrity(worker_id)["head"]
        entries_list = client.get("/api/ledger", headers=headers).json()
        assert len(entries_list) == 2
        assert [s["role"] for s in entries_list[0]["sources"]] == [
            "STATEMENT",
            "PLAUSIBILITY_CONFIRMATION",
            "DUPLICATE_CONFIRMATION",
            "CONFIRMATION",
        ]
        assert [s["role"] for s in entries_list[1]["sources"]] == [
            "STATEMENT",
            "IDENTITY_CONFIRMATION",
            "PLAUSIBILITY_CONFIRMATION",
            "CONFIRMATION",
        ]

        # Expire audio files > 30 days and run cleanup_audio
        with ledger.transaction() as conn:
            conn.execute(
                update(utterances)
                .where(utterances.c.worker_id == worker_id)
                .values(created_at=(clock[0] - timedelta(days=31)).isoformat())
            )
        removed = cleanup_audio(ledger, tmp_path, 30)
        assert removed == 8
        exported = client.get("/api/export.json", headers=headers).json()
        assert len(exported["utterances"]) == 8
        assert len(exported["entries"][0]["sources"]) == 4
        assert ledger.integrity(worker_id)["head"] == head

        # Purge profile removes all entry_sources, entries, utterances, employers, audit rows
        assert client.delete("/api/me", headers=headers).status_code == 204
        with ledger.engine.connect() as conn:
            assert (
                conn.execute(select(entry_sources).where(entry_sources.c.worker_id == worker_id)).all() == []
            )
            assert conn.execute(select(audit).where(audit.c.worker_id == worker_id)).all() == []
