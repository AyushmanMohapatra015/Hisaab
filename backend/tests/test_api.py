import io
import json
import wave
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def wav_bytes():
    content = io.BytesIO()
    with wave.open(content, "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(b"\0\0" * 16000)
    return content.getvalue()


def test_bilingual_metadata_preserves_confirmation_and_exposes_void_target(client, monkeypatch):
    # Full response equality includes signed URLs. Freeze only the media module's
    # clock so crossing a wall-clock second cannot change expiry/signature fields.
    monkeypatch.setattr("app.api.media.time", SimpleNamespace(time=lambda: 1793444400))
    headers = profile(client)
    draft = client.post(
        "/api/utterance",
        headers=headers,
        files={"audio": ("sample.wav", wav_bytes(), "audio/wav")},
    ).json()
    assert draft["confirmation_context"]["identity_status"] == "new_name_question"
    assert draft["confirmation_context"]["reasons"] == []
    final = acknowledge_identity(client, headers, draft)
    assert final["confirmation_stage"] == "FINAL"
    client.post("/api/confirm", headers=headers, json={"batch_id": final["batch_id"], "answer": "yes"})
    rows = client.get("/api/ledger", headers=headers).json()
    payment = next(row for row in rows if row["kind"] == "PAYMENT")
    for response in [
        client.post(f"/api/entries/{payment['id']}/void", headers=headers),
        client.post(
            "/api/utterance", headers=headers, files={"audio": ("undo.wav", wav_bytes(), "audio/wav")}
        ),
    ]:
        assert response.status_code == 200
        body = response.json()
        assert body["confirmation_stage"] == "VOID"
        assert body["ops_preview"][0]["amount_inr"] == 200
        assert body["ops_preview"][0]["date"] == payment["work_date"]
        assert body["ops_preview"][0]["employer"]
        assert client.get("/api/ledger", headers=headers).json() == rows


@pytest.fixture
def client(tmp_path):
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'app.db'}",
        demo_access_code="test-code",
    )
    with TestClient(create_app(cfg)) as test_client:
        yield test_client


def profile(client):
    response = client.post("/api/profile", json={"access_code": "test-code"})
    assert response.status_code == 201
    return {"Authorization": "Bearer " + response.json()["token"]}


def acknowledge_identity(client, headers, result):
    assert result["confirmation_stage"] == "IDENTITY"
    assert client.get("/api/employers", headers=headers).json() == []
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200, response.text
    final = response.json()
    assert final["state"] == "AWAITING_CONFIRM" and final["confirmation_stage"] == "FINAL"
    assert final["batch_id"] != result["batch_id"]
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []
    return final


def test_offline_end_to_end_confirmation_undo_and_delete(client):
    headers = profile(client)
    audio = wav_bytes()
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("sample.wav", audio, "audio/wav")}
    ).json()
    assert result["state"] == "AWAITING_CONFIRM", result
    assert len(result["ops_preview"]) == 2
    assert client.get("/api/ledger", headers=headers).json() == []
    media = result["reply_audio_url"]
    assert client.get(media).status_code == 200
    assert client.get(media.replace("signature=", "signature=bad")).status_code == 403
    result = acknowledge_identity(client, headers, result)
    result = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    ).json()
    assert result["state"] == "COMMITTED", result
    assert client.get("/api/employers", headers=headers).json()[0]["balance_inr"] == 300
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("undo.wav", audio, "audio/wav")}
    ).json()
    assert result["state"] == "AWAITING_CONFIRM", result
    client.post("/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"})
    assert client.get("/api/employers", headers=headers).json()[0]["balance_inr"] == 500
    assert client.get("/api/integrity", headers=headers).json()["status"] == "OK"
    assert client.delete("/api/me", headers=headers).status_code == 204
    assert client.get(media).status_code == 403
    assert client.get("/api/ledger", headers=headers).status_code == 401


def test_access_isolation_and_replay(client):
    assert client.post("/api/profile", json={}).status_code == 403
    assert client.get("/api/ledger").status_code == 401
    a, b = profile(client), profile(client)
    result = client.post(
        "/api/utterance", headers=a, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
    ).json()
    assert (
        client.post(
            "/api/confirm", headers=b, json={"batch_id": result["batch_id"], "answer": "yes"}
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/confirm", headers=a, json={"batch_id": result["batch_id"], "answer": "no"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/confirm", headers=a, json={"batch_id": result["batch_id"], "answer": "yes"}
        ).status_code
        == 409
    )


def test_missing_rate_clarification_and_stale_confirmation(client, tmp_path):
    manifest = tmp_path / "clarify.json"
    manifest.write_text(
        json.dumps(
            {"work.wav": {"verbatim": "आज शर्मा जी के यहाँ काम किया"}, "rate.wav": {"verbatim": "पाँच सौ"}}
        ),
        encoding="utf-8",
    )
    client.app.state.stt.settings.mock_manifest = manifest
    headers = profile(client)
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("work.wav", wav_bytes(), "audio/wav")}
    ).json()
    assert result["state"] == "NEEDS_CLARIFICATION", result
    assert result["reply_text"] == "दिहाड़ी कितनी थी?"
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("rate.wav", wav_bytes(), "audio/wav")}
    ).json()
    assert result["state"] == "AWAITING_CONFIRM", result
    assert result["ops_preview"][0]["rate_inr"] == 500


def test_failed_stt_preserves_audio_and_retry_needs_no_reupload(client):
    from unittest.mock import AsyncMock

    from app.gnani.errors import SpeechError
    from app.gnani.stt import Transcript

    headers = profile(client)
    client.app.state.stt.transcribe = AsyncMock(
        side_effect=[
            SpeechError("provider_error", 503),
            Transcript("आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी", "synthetic", 0, True),
        ]
    )
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
    ).json()
    assert result["state"] == "ERROR" and result["retry_allowed"]
    assert client.get("/api/ledger", headers=headers).json() == []
    result = client.post(f"/api/utterance/{result['utterance_id']}/retry", headers=headers).json()
    assert result["state"] == "AWAITING_CONFIRM", result


def test_retry_after_retention_reports_expired_without_provider_calls(client):
    from datetime import timedelta
    from unittest.mock import AsyncMock

    from sqlalchemy import update

    from app.audio.retention import cleanup_audio
    from app.ledger.models import utterances
    from app.ledger.service import now

    headers = profile(client)
    response = client.post(
        "/api/utterance", headers=headers, files={"audio": ("unknown.wav", wav_bytes(), "audio/wav")}
    ).json()
    utterance_id = response["utterance_id"]
    assert response["state"] == "ERROR" and response["retry_allowed"]
    ledger = client.app.state.ledger
    with ledger.transaction() as conn:
        conn.execute(
            update(utterances)
            .where(utterances.c.id == utterance_id)
            .values(created_at=(now() - timedelta(days=31)).isoformat())
        )
    cleanup_audio(ledger, client.app.state.stt.settings.data_dir, 30)
    client.app.state.stt.transcribe = AsyncMock()
    result = client.post(f"/api/utterance/{utterance_id}/retry", headers=headers).json()
    assert result["state"] == "ERROR" and result["error_code"] == "audio_expired"
    assert result["retry_allowed"] is False
    client.app.state.stt.transcribe.assert_not_awaited()
    assert client.get("/api/ledger", headers=headers).json() == []


def test_zero_payment_asks_for_clarification_instead_of_server_error(client, tmp_path):
    manifest = tmp_path / "zero.json"
    manifest.write_text(json.dumps({"zero.wav": {"verbatim": "आज शर्मा जी से शून्य रुपये मिले"}}), encoding="utf-8")
    client.app.state.stt.settings.mock_manifest = manifest
    headers = profile(client)
    response = client.post(
        "/api/utterance", headers=headers, files={"audio": ("zero.wav", wav_bytes(), "audio/wav")}
    )
    assert response.status_code == 200
    assert response.json()["state"] == "NEEDS_CLARIFICATION"
    assert "batch_id" not in response.json()
    assert client.get("/api/ledger", headers=headers).json() == []


def test_confirm_rejects_a_corrupted_pending_operation_without_writes(client):
    from sqlalchemy import update

    from app.ledger.models import conversation

    headers = profile(client)
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
    ).json()
    result = acknowledge_identity(client, headers, result)
    worker_id = client.app.state.ledger.authenticate(headers["Authorization"].split()[1])
    _, payload = client.app.state.ledger.state(worker_id)
    payload["ops"][0]["rate_inr"] = 500.9
    with client.app.state.ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker_id)
            .values(payload_json=json.dumps(payload))
        )
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 409
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []


def test_large_total_readback_cannot_turn_a_successful_commit_into_conflict(client, tmp_path):
    manifest = tmp_path / "large.json"
    manifest.write_text(
        json.dumps({"large.wav": {"verbatim": "आज शर्मा जी के यहाँ तीन दिन काम किया पचास करोड़ दिहाड़ी"}}),
        encoding="utf-8",
    )
    client.app.state.stt.settings.mock_manifest = manifest
    headers = profile(client)
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("large.wav", wav_bytes(), "audio/wav")}
    ).json()
    assert result["state"] == "AWAITING_CONFIRM", result
    assert result["confirmation_stage"] == "IDENTITY"
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200
    result = response.json()
    assert result["confirmation_stage"] == "PLAUSIBILITY"
    assert client.get("/api/ledger", headers=headers).json() == []
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200
    result = response.json()
    assert result["confirmation_stage"] == "FINAL"
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200
    saved = response.json()
    assert saved["state"] == "COMMITTED"
    assert saved["balance_snapshot"][0]["balance_inr"] == 1500000000
    assert saved["reply_text"] == "लिख लिया। पूरा हिसाब स्क्रीन पर देखें।"
    assert len(client.get("/api/ledger", headers=headers).json()) == 1


def test_tts_disk_failure_after_commit_still_reports_saved_entries(client):
    from unittest.mock import AsyncMock

    headers = profile(client)
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": ("sample.wav", wav_bytes(), "audio/wav")}
    ).json()
    result = acknowledge_identity(client, headers, result)
    client.app.state.tts.synthesize = AsyncMock(side_effect=OSError("synthetic disk failure"))
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": result["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200
    assert response.json()["state"] == "COMMITTED"
    assert response.json()["audio_unavailable"] is True
    assert len(client.get("/api/ledger", headers=headers).json()) == 2
