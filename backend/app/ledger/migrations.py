"""Additive SQLite upgrades; no historical entry fields or hashes are rewritten."""

import json

from sqlalchemy import text


def migrate_schema(engine):
    with engine.connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        try:
            columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(utterances)")}
            if "original_filename" not in columns:
                conn.exec_driver_sql("ALTER TABLE utterances ADD COLUMN original_filename TEXT")
            if "retry_count" not in columns:
                conn.exec_driver_sql(
                    "ALTER TABLE utterances ADD COLUMN retry_count INTEGER NOT NULL DEFAULT 0"
                )
            for row in (
                conn.execute(
                    text(
                        "SELECT id, parse_json FROM utterances "
                        "WHERE original_filename IS NULL AND parse_json IS NOT NULL"
                    )
                )
                .mappings()
                .all()
            ):
                try:
                    payload = json.loads(row["parse_json"])
                except (ValueError, TypeError):
                    continue
                name = payload.get("original_filename") if isinstance(payload, dict) else None
                if isinstance(name, str) and name:
                    name = name.replace("\\", "/").rsplit("/", 1)[-1]
                    conn.execute(
                        text("UPDATE utterances SET original_filename=:name WHERE id=:id"),
                        dict(name=name, id=row["id"]),
                    )
            # Only the actual old reference is known. Never guess earlier clips.
            conn.exec_driver_sql("""
                INSERT INTO entry_sources (entry_id, utterance_id, worker_id, position, role, audio_sha256)
                SELECT e.id, u.id, e.worker_id, 0, 'LEGACY', e.audio_sha256
                FROM entries e JOIN utterances u ON e.utterance_id = u.id
                WHERE e.worker_id = u.worker_id AND e.audio_sha256 = u.audio_sha256
                  AND NOT EXISTS (SELECT 1 FROM entry_sources s WHERE s.entry_id = e.id)
            """)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
