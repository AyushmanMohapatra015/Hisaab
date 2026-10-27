import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import update

from app.ledger import service
from app.ledger.models import conversation
from app.ledger.service import Ledger


@pytest.fixture(autouse=True)
def frozen_ledger_clock(monkeypatch):
    monkeypatch.setattr(service, "now", lambda: datetime(2026, 10, 26, 12, tzinfo=ZoneInfo("Asia/Kolkata")))


def test_failed_batch_rolls_back_every_entry_and_new_employer(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'atomic.db'}")
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(
        worker,
        [
            dict(kind="WORK", employer="शर्मा जी", date="2026-10-26", days=1, rate_inr=500),
            dict(kind="PAYMENT", employer="शर्मा जी", date="2026-10-26", amount_inr=100),
        ],
    )
    # Preparation now rejects invalid data; simulate corruption after a valid
    # proposal to independently exercise confirmation's transactional boundary.
    _, payload = ledger.state(worker)
    payload["ops"][1]["amount_inr"] = -100
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == []
    assert ledger.employers(worker) == []
    assert ledger.integrity(worker)["status"] == "OK"


def test_expiry_and_replaced_batch_never_write(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'expiry.db'}")
    worker, _ = ledger.create_profile()
    op = dict(kind="PAYMENT", employer="शर्मा जी", date="2026-10-26", amount_inr=100)
    old = ledger.prepare(worker, [op])
    new = ledger.prepare(worker, [op])
    with pytest.raises(ValueError):
        ledger.confirm(worker, old, True)
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(expires_at=(service.now() - timedelta(seconds=1)).isoformat())
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, new, True)
    assert ledger.entries(worker) == []


def test_ordered_chain_and_half_rupee_rounding(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'round.db'}")
    worker, _ = ledger.create_profile()
    batch = ledger.prepare(
        worker, [dict(kind="WORK", employer="शर्मा जी", date="2026-10-26", days=0.5, rate_inr=501)]
    )
    ledger.confirm(worker, batch, True)
    assert ledger.employers(worker)[0]["earned"] == 251
    assert ledger.integrity(worker)["status"] == "OK"
