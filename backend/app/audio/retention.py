"""Delete expired recordings without rewriting ledger rows or their hashes."""

from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select, update

from app.ledger.models import utterances
from app.ledger.service import Ledger, now


def cleanup_audio(ledger: Ledger, data_dir: Path, retention_days: int) -> int:
    if retention_days < 1:
        raise ValueError("retention_days must be positive")
    data_root = data_dir.resolve()
    profiles = data_root / "profiles"
    if profiles.is_symlink():
        return 0
    root = profiles.resolve()
    if not root.is_relative_to(data_root):
        return 0
    cutoff = now() - timedelta(days=retention_days)
    removed = 0
    # Serialize against other ledger writes. Age is based on recorded creation,
    # not file mtime, which conversion/retry can change.
    with ledger.transaction() as conn:
        records = (
            conn.execute(select(utterances).where(utterances.c.audio_path.is_not(None))).mappings().all()
        )
        for record in records:
            created = datetime.fromisoformat(record["created_at"])
            if created.tzinfo is None or created >= cutoff:
                continue
            directory = (root / record["worker_id"] / "audio").resolve()
            original = Path(record["audio_path"])
            converted = original.with_suffix(".wav")
            if (
                not directory.is_relative_to(root)
                or directory == root
                or original.name != f"{record['id']}.original"
                or any(
                    path.is_symlink() or path.resolve().parent != directory for path in (original, converted)
                )
            ):
                continue
            for path in (original, converted):
                path.unlink(missing_ok=True)
            conn.execute(
                update(utterances)
                .where(
                    utterances.c.id == record["id"],
                    utterances.c.worker_id == record["worker_id"],
                    utterances.c.audio_path == record["audio_path"],
                )
                .values(audio_path=None)
            )
            removed += 1
    return removed
