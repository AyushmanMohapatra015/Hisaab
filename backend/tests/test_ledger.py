from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.ledger.service import Ledger


@pytest.fixture(autouse=True)
def frozen_ledger_clock(monkeypatch):
    monkeypatch.setattr(
        "app.ledger.service.now", lambda: datetime(2026, 10, 26, 12, tzinfo=ZoneInfo("Asia/Kolkata"))
    )


def test_confirm_atomic_idempotent_void_and_integrity(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'test.db'}")
    worker, _ = ledger.create_profile()
    ops = [
        dict(kind="WORK", employer="शर्मा जी", date="2026-10-26", days=1, rate_inr=500),
        dict(kind="PAYMENT", employer="शर्मा जी", date="2026-10-26", amount_inr=200),
    ]
    batch = ledger.prepare(worker, ops, "abc")
    assert ledger.entries(worker) == []
    ledger.confirm(worker, batch, True)
    assert ledger.employers(worker)[0]["balance_inr"] == 300
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert len(ledger.entries(worker)) == 2
    payment = ledger.entries(worker)[0]
    undo = ledger.prepare_void(worker, payment["id"])
    assert ledger.employers(worker)[0]["balance_inr"] == 300
    ledger.confirm(worker, undo, True)
    assert ledger.employers(worker)[0]["balance_inr"] == 500
    assert ledger.integrity(worker)["status"] == "OK"
    from sqlalchemy import text

    with ledger.engine.begin() as conn:
        conn.execute(text("UPDATE entries SET amount_inr=999 WHERE id=:id"), {"id": payment["id"]})
    assert ledger.integrity(worker)["status"] == "BROKEN"


def test_profile_isolation_reject_and_expiry(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'test.db'}")
    a, _ = ledger.create_profile()
    b, _ = ledger.create_profile()
    batch = ledger.prepare(a, [dict(kind="PAYMENT", employer="वर्मा", date="2026-10-26", amount_inr=50)])
    with pytest.raises(ValueError):
        ledger.confirm(b, batch, True)
    ledger.confirm(a, batch, False)
    assert ledger.entries(a) == []
    assert ledger.employers(b) == []
