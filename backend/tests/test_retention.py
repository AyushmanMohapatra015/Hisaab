from datetime import timedelta

from sqlalchemy import insert, select

from app.audio.retention import cleanup_audio
from app.ledger.models import utterances
from app.ledger.service import Ledger, now


def test_cleanup_removes_only_expired_owned_audio_preserving_ledger_evidence(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'app.db'}")
    worker, _ = ledger.create_profile()
    directory = tmp_path / "profiles" / worker / "audio"
    directory.mkdir(parents=True)
    records = []
    for name, days in [("old", 31), ("recent", 1)]:
        original = directory / f"{name}.original"
        original.write_bytes(b"original")
        original.with_suffix(".wav").write_bytes(b"converted")
        records.append(
            dict(
                id=name,
                worker_id=worker,
                audio_path=str(original),
                audio_sha256="evidence",
                stt_verbatim="आज शर्मा से सौ मिले",
                status="COMMITTED",
                created_at=(now() - timedelta(days=days)).isoformat(),
            )
        )
    with ledger.transaction() as conn:
        conn.execute(insert(utterances), records)
    batch = ledger.prepare(
        worker,
        [
            dict(
                kind="PAYMENT",
                employer="शर्मा",
                date=(now() - timedelta(days=31)).date().isoformat(),
                amount_inr=100,
            )
        ],
        "evidence",
        "old",
    )
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    batch = ledger.state(worker)[1]["batch_id"]
    ledger.confirm(worker, batch, True)
    assert cleanup_audio(ledger, tmp_path, 30) == 1
    assert not (directory / "old.original").exists()
    assert not (directory / "old.wav").exists()
    assert (directory / "recent.original").exists()
    assert ledger.integrity(worker)["status"] == "OK"
    with ledger.engine.connect() as conn:
        record = conn.execute(select(utterances).where(utterances.c.id == "old")).mappings().one()
    assert record["audio_path"] is None and record["audio_sha256"] == "evidence"
    assert cleanup_audio(ledger, tmp_path, 30) == 0


def test_cleanup_never_deletes_external_or_other_profile_paths(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'app.db'}")
    a, _ = ledger.create_profile()
    b, _ = ledger.create_profile()
    other = tmp_path / "profiles" / b / "audio" / "other.original"
    other.parent.mkdir(parents=True)
    other.write_bytes(b"private")
    external = tmp_path / "outside.original"
    external.write_bytes(b"keep")
    with ledger.transaction() as conn:
        for path in [other, external]:
            conn.execute(
                insert(utterances).values(
                    id=path.stem,
                    worker_id=a,
                    audio_path=str(path),
                    status="FAILED",
                    created_at=(now() - timedelta(days=31)).isoformat(),
                )
            )
    assert cleanup_audio(ledger, tmp_path, 30) == 0
    assert other.exists() and external.exists()
