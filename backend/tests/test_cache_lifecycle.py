import asyncio
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.audio.tts_retention import cleanup_tts_cache
from app.config import Settings
from app.gnani.tts import TTS
from app.main import create_app


@pytest.mark.parametrize("seconds_left", [301, 300, 299, -1])
async def test_cache_reuse_leaves_full_signed_link_lifetime(tmp_path, seconds_left):
    cfg = Settings(_env_file=None, data_dir=tmp_path, gnani_mock=True)
    tts = TTS(cfg, None)
    first = await tts.synthesize("नमस्ते")
    clock = 2_000_000_000.0
    generated = clock - cfg.audio_retention_days * 86400 + seconds_left
    os.utime(first.path, (generated, generated))
    with patch("app.gnani.tts.time.time", return_value=clock):
        second = await tts.synthesize("नमस्ते")
    assert second.cached is (seconds_left > 300)
    if second.cached:
        assert first.path.stat().st_mtime == generated
    else:
        assert first.path.stat().st_mtime != generated


def test_startup_sweeps_expired_tts_but_preserves_recent_and_ledger(tmp_path):
    cfg = Settings(
        _env_file=None,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'ledger.db'}",
        gnani_mock=True,
    )
    directory = tmp_path / "profiles" / "synthetic-profile" / "tts"
    directory.mkdir(parents=True)
    old = directory / ("a" * 64 + ".wav")
    recent = directory / ("b" * 64 + ".wav")
    old.write_bytes(b"expired synthetic speech")
    recent.write_bytes(b"recent synthetic speech")
    os.utime(old, (1, 1))
    with TestClient(create_app(cfg)) as client:
        assert not old.exists()
        assert recent.exists()
        assert client.get("/api/health").json()["call_budget_left"] == 0
        assert len(client.app.state.locks) == 0


def test_stale_authenticated_request_cannot_recreate_deleted_profile_files(tmp_path):
    cfg = Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'ledger.db'}")
    app = create_app(cfg)
    with TestClient(app) as client:
        profile = client.post("/api/profile", json={}).json()
        identity = profile["worker_id"]
        headers = {"Authorization": "Bearer " + profile["token"]}
        assert client.get("/api/balance", headers=headers).status_code == 200
        assert len(app.state.locks) == 0
        assert client.delete("/api/me", headers=headers).status_code == 204
        assert len(app.state.locks) == 0

        # Model a request whose authentication completed before it waited for
        # the deleting request's lock. Only the lock-time check can reject it.
        route = next(route for route in app.routes if route.path == "/api/utterance")
        dependency = next(item.call for item in route.dependant.dependencies if item.name == "identity")
        app.dependency_overrides[dependency] = lambda: identity
        response = client.post("/api/utterance", files={"audio": ("sample.wav", b"synthetic", "audio/wav")})
        assert response.status_code == 401
        assert not (tmp_path / "profiles" / identity).exists()
        assert len(app.state.locks) == 0


async def test_hourly_sweep_waits_for_synthesis_lock(tmp_path, monkeypatch):
    cfg = Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'ledger.db'}")
    due, sleeping, swept = (asyncio.Event() for _ in range(3))
    real_sleep = asyncio.sleep
    sweeps = []

    async def scheduled_sleep(seconds):
        if seconds != 3600:
            return await real_sleep(seconds)
        sleeping.set()
        await due.wait()
        due.clear()

    def observe_sweep(*args):
        sweeps.append(cleanup_tts_cache(*args))
        if len(sweeps) > 1:
            swept.set()

    monkeypatch.setattr("app.main.asyncio.sleep", scheduled_sleep)
    monkeypatch.setattr("app.main.cleanup_tts_cache", observe_sweep)
    app = create_app(cfg)
    async with app.router.lifespan_context(app):
        assert sweeps == [0]
        await asyncio.wait_for(sleeping.wait(), timeout=1)
        speech = await app.state.tts.synthesize("नमस्ते")
        os.utime(speech.path, (1, 1))
        async with app.state.tts.lock:
            due.set()
            await real_sleep(0)
            assert speech.path.exists()
            assert not swept.is_set()
        await asyncio.wait_for(swept.wait(), timeout=1)
        assert sweeps == [0, 1]
        assert not speech.path.exists()
