from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from test_api import wav_bytes

from app.config import Settings
from app.gnani.errors import SpeechError
from app.main import create_app


@pytest.mark.parametrize("limit", [0, 2])
def test_failed_recording_retries_are_bounded_and_survive_restart(tmp_path, limit):
    cfg = Settings(
        _env_file=None,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'app.db'}",
        utterance_retry_limit=limit,
    )
    with TestClient(create_app(cfg)) as client:
        profile = client.post("/api/profile", json={}).json()
        headers = {"Authorization": "Bearer " + profile["token"]}
        failed = AsyncMock(side_effect=SpeechError("provider_error", 503))
        client.app.state.stt.transcribe = failed
        response = client.post(
            "/api/utterance", headers=headers, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
        ).json()
        assert response["retry_allowed"] is (limit > 0)
        path = f"/api/utterance/{response['utterance_id']}/retry"
        stranger = client.post("/api/profile", json={}).json()
        assert client.post(path, headers={"Authorization": "Bearer " + stranger["token"]}).status_code == 404
        for index in range(limit):
            retry = client.post(path, headers=headers)
            assert retry.status_code == 200
            assert retry.json()["retry_allowed"] is (index + 1 < limit)
        assert failed.await_count == 1 + limit
        assert client.post(path, headers=headers).status_code == 429
        assert failed.await_count == 1 + limit
        assert client.get("/api/ledger", headers=headers).json() == []
    with TestClient(create_app(cfg)) as restarted:
        restarted.app.state.stt.transcribe = AsyncMock()
        assert restarted.post(path, headers=headers).status_code == 429
        restarted.app.state.stt.transcribe.assert_not_awaited()


def test_retry_count_upgrade_preserves_existing_recording(tmp_path):
    from sqlalchemy import insert, select

    from app.ledger.models import utterances
    from app.ledger.service import Ledger, now

    url = f"sqlite:///{tmp_path / 'upgrade.db'}"
    ledger = Ledger(url)
    worker, _ = ledger.create_profile()
    with ledger.transaction() as conn:
        conn.execute(
            insert(utterances).values(
                id="old",
                worker_id=worker,
                status="FAILED",
                audio_sha256="original-hash",
                created_at=now().isoformat(),
            )
        )
        conn.exec_driver_sql("ALTER TABLE utterances DROP COLUMN retry_count")
    ledger.engine.dispose()
    reopened = Ledger(url)
    with reopened.engine.connect() as conn:
        row = conn.execute(select(utterances)).mappings().one()
    assert row["retry_count"] == 0
    assert row["audio_sha256"] == "original-hash"
    assert reopened.integrity(worker)["status"] == "OK"
    reopened.engine.dispose()
