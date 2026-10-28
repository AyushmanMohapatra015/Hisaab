import io
import json
import wave
from datetime import datetime, timedelta
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import main
from app.config import Settings
from app.gnani.errors import SpeechError
from app.ledger import service
from app.ledger.models import conversation, utterances


@pytest.fixture
def client(tmp_path):
    manifest = tmp_path / "grounding-speech.json"
    manifest.write_text(
        json.dumps(
            {
                "work.wav": {"verbatim": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
                "yes.wav": {"verbatim": "हाँ"},
            }
        ),
        encoding="utf-8",
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        data_dir=tmp_path,
        mock_manifest=manifest,
        db_url=f"sqlite:///{tmp_path / 'api.db'}",
    )
    with TestClient(main.create_app(cfg)) as instance:
        profile = instance.post("/api/profile", json={}).json()
        yield instance, profile["worker_id"], {"Authorization": "Bearer " + profile["token"]}


def speak(client, headers, name):
    output = io.BytesIO()
    with wave.open(output, "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(b"\0\0" * 16000)
    return client.post(
        "/api/utterance", headers=headers, files={"audio": (name + ".wav", output.getvalue(), "audio/wav")}
    )


def test_unsupported_parser_value_is_discarded_before_readback(client, monkeypatch):
    instance, worker, headers = client
    original = main.parse

    def corrupted(*args, **kwargs):
        result = original(*args, **kwargs)
        result.ops[0]["rate_inr"] = 999
        return result

    monkeypatch.setattr(main, "parse", corrupted)
    response = speak(instance, headers, "work")
    assert response.status_code == 200
    assert response.json()["state"] == "NEEDS_CLARIFICATION"
    assert instance.app.state.ledger.state(worker)[0] == "IDLE"
    assert instance.get("/api/ledger", headers=headers).json() == []


@pytest.mark.parametrize("method", ["button", "voice"])
def test_invalid_pending_numbers_do_not_commit_or_crash_voice_confirmation(client, method):
    instance, worker, headers = client
    proposal = speak(instance, headers, "work").json()
    assert proposal["confirmation_stage"] == "IDENTITY"
    proposal = instance.post(
        "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
    ).json()
    assert proposal["confirmation_stage"] == "FINAL"
    assert instance.get("/api/ledger", headers=headers).json() == []
    ledger = instance.app.state.ledger
    payload = ledger.state(worker)[1]
    payload["ops"][0]["rate_inr"] = 999
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    if method == "button":
        response = instance.post(
            "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
        )
        assert response.status_code == 409
        assert (
            instance.post(
                "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "no"}
            ).status_code
            == 200
        )
    else:
        response = speak(instance, headers, "yes")
        assert response.status_code == 200
        assert response.json()["state"] == "NEEDS_CLARIFICATION"
    assert ledger.state(worker)[0] == "IDLE"
    assert instance.get("/api/ledger", headers=headers).json() == []
    with ledger.engine.connect() as conn:
        rows = conn.execute(utterances.select().where(utterances.c.worker_id == worker)).mappings().all()
        assert rows and all(row["status"] == "REJECTED" for row in rows)


@pytest.mark.parametrize("path", ["delayed_stt", "next_day_retry"])
def test_initial_parse_uses_upload_date_when_processing_finishes_later(client, monkeypatch, path):
    instance, _, headers = client
    clock = [datetime(2026, 10, 27, 23, 59, 55, tzinfo=ZoneInfo("Asia/Kolkata"))]
    monkeypatch.setattr(main, "now", lambda: clock[0])
    monkeypatch.setattr(service, "now", lambda: clock[0])
    original = instance.app.state.stt.transcribe
    if path == "delayed_stt":

        async def delayed(*args, **kwargs):
            result = await original(*args, **kwargs)
            clock[0] += timedelta(seconds=10)
            return result

        instance.app.state.stt.transcribe = delayed
        response = speak(instance, headers, "work")
    else:
        instance.app.state.stt.transcribe = AsyncMock(side_effect=SpeechError("synthetic_failure"))
        failed = speak(instance, headers, "work").json()
        assert failed["state"] == "ERROR"
        clock[0] += timedelta(days=1)
        instance.app.state.stt.transcribe = original
        response = instance.post(f"/api/utterance/{failed['utterance_id']}/retry", headers=headers)
    assert response.status_code == 200
    proposal = response.json()
    assert proposal["state"] == "AWAITING_CONFIRM", proposal
    assert proposal["ops_preview"][0]["date"] == "2026-10-27"
    assert proposal["confirmation_stage"] == "IDENTITY"
    proposal = instance.post(
        "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
    ).json()
    assert proposal["confirmation_stage"] == "FINAL"
    assert instance.get("/api/ledger", headers=headers).json() == []
    assert (
        instance.post(
            "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
        ).status_code
        == 200
    )
