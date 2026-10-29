import json

from sqlalchemy import insert, inspect, select

from app.ledger import service
from app.ledger.models import entries, entry_sources, utterances
from app.ledger.service import Ledger


def test_upgrade_from_previous_schema_preserves_entries_and_backfills_only_known_source(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'legacy.db'}"
    ledger = Ledger(db_url)
    worker, _ = ledger.create_profile()
    with ledger.transaction() as conn:
        conn.execute(
            insert(utterances).values(
                id="known-clip",
                worker_id=worker,
                audio_sha256="legacy-hash",
                stt_verbatim="आज शर्मा से एक सौ पचास मिले",
                original_filename=None,
                status="PARSED",
                created_at=service.now().isoformat(),
                parse_json=json.dumps({"original_filename": "C:\\private\\rate.wav"}),
            )
        )
        conn.execute(
            insert(utterances).values(
                id="unlinked-clip",
                worker_id=worker,
                audio_sha256="earlier-hash",
                status="PARSED",
                created_at=service.now().isoformat(),
            )
        )
    batch = ledger.prepare(
        worker,
        [dict(kind="PAYMENT", employer="शर्मा", date=service.now().date().isoformat(), amount_inr=150)],
        "legacy-hash",
        "known-clip",
    )
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    batch = ledger.state(worker)[1]["batch_id"]
    ledger.confirm(worker, batch, True)
    assert ledger.state(worker)[1]["stage"] == "FINAL"
    assert ledger.entries(worker) == []
    ledger.confirm(worker, ledger.state(worker)[1]["batch_id"], True)
    with ledger.engine.connect() as conn:
        before = [dict(row) for row in conn.execute(select(entries)).mappings()]
    head = ledger.integrity(worker)["head"]
    # Recreate the precise previous layout in this disposable DB: all original
    # entry fields remain, while both additive provenance structures are absent.
    with ledger.engine.begin() as conn:
        conn.exec_driver_sql("DROP TABLE entry_sources")
        conn.exec_driver_sql("ALTER TABLE utterances DROP COLUMN original_filename")
    ledger.engine.dispose()
    upgraded = Ledger(db_url)
    assert "original_filename" in {col["name"] for col in inspect(upgraded.engine).get_columns("utterances")}
    with upgraded.engine.connect() as conn:
        assert [dict(row) for row in conn.execute(select(entries)).mappings()] == before
        links = [dict(row) for row in conn.execute(select(entry_sources)).mappings()]
        assert len(links) == 1
        assert links[0]["utterance_id"] == "known-clip" and links[0]["role"] == "LEGACY"
        assert (
            conn.scalar(select(utterances.c.original_filename).where(utterances.c.id == "known-clip"))
            == "rate.wav"
        )
    assert upgraded.integrity(worker)["head"] == head
    assert upgraded.integrity(worker)["status"] == "OK"
    upgraded.engine.dispose()
    reopened = Ledger(db_url)
    with reopened.engine.connect() as conn:
        assert conn.execute(select(entry_sources)).mappings().all() == links
    assert reopened.integrity(worker)["head"] == head
    reopened.engine.dispose()
