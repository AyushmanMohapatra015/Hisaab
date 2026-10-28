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


def test_daily_retry_quota_spans_recordings_and_resets_at_ist_midnight(tmp_path, monkeypatch):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    from app import main
    from app.ledger import service

    clock = [datetime(2026, 10, 28, 23, 59, tzinfo=ZoneInfo("Asia/Kolkata"))]
    monkeypatch.setattr(main, "now", lambda: clock[0])
    monkeypatch.setattr(service, "now", lambda: clock[0])
    cfg = Settings(
        _env_file=None,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'daily.db'}",
        profile_daily_retry_limit=1,
    )
    with TestClient(create_app(cfg)) as client:
        client.app.state.stt.transcribe = AsyncMock(side_effect=SpeechError("provider_error", 503))
        profile = client.post("/api/profile", json={}).json()
        headers = {"Authorization": "Bearer " + profile["token"]}

        def failed_upload(auth):
            return client.post(
                "/api/utterance", headers=auth, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
            ).json()

        first = failed_upload(headers)
        retry = client.post(f"/api/utterance/{first['utterance_id']}/retry", headers=headers)
        assert retry.status_code == 200
        assert retry.json()["retry_allowed"] is False
        second = failed_upload(headers)
        assert second["retry_allowed"] is False
        path = f"/api/utterance/{second['utterance_id']}/retry"
        before = client.app.state.stt.transcribe.await_count
        blocked = client.post(path, headers=headers)
        assert blocked.status_code == 429 and blocked.json()["detail"] == "daily_retry_limit"
        assert int(blocked.headers["Retry-After"]) == 60
        assert client.app.state.stt.transcribe.await_count == before
        other = client.post("/api/profile", json={}).json()
        other_headers = {"Authorization": "Bearer " + other["token"]}
        own = failed_upload(other_headers)
        assert (
            client.post(f"/api/utterance/{own['utterance_id']}/retry", headers=other_headers).status_code
            == 200
        )
    with TestClient(create_app(cfg)) as restarted:
        restarted.app.state.stt.transcribe = AsyncMock(side_effect=SpeechError("provider_error", 503))
        assert restarted.post(path, headers=headers).status_code == 429
        clock[0] += timedelta(minutes=1)
        assert restarted.post(path, headers=headers).status_code == 200
        assert restarted.app.state.stt.transcribe.await_count == 1
        assert restarted.delete("/api/me", headers=headers).status_code == 204
        from sqlalchemy import func, select

        from app.ledger.models import audit

        with restarted.app.state.ledger.engine.connect() as conn:
            assert (
                conn.scalar(
                    select(func.count()).select_from(audit).where(audit.c.worker_id == profile["worker_id"])
                )
                == 0
            )
