import hashlib
import io
import json
import struct
import wave
from datetime import timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, select, update

from app.audio.retention import cleanup_audio
from app.config import Settings
from app.gnani.errors import SpeechError
from app.ledger import service
from app.ledger.models import conversation, utterances
from app.ledger.service import Ledger
from app.main import create_app


def clip(value=0):
    output = io.BytesIO()
    with wave.open(output, "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(struct.pack("<h", value) * 16000)
    return output.getvalue()


@pytest.fixture
def client(tmp_path):
    manifest = tmp_path / "sources.json"
    texts = {
        "work": "आज शर्मा जी के यहाँ काम किया",
        "rate": "पाँच सौ",
        "bad": "दो-तीन सौ",
        "yes": "हाँ",
        "no": "नहीं",
        "undo": "आखिरी वाला हटाओ",
        "new": "आज वर्मा जी के यहाँ काम किया छह सौ दिहाड़ी",
        "multi": "आज काम किया दिहाड़ी पैसे मिले",
        "name": "शर्मा जी",
        "paid": "दो सौ",
    }
    manifest.write_text(
        json.dumps({f"{key}.wav": {"verbatim": text} for key, text in texts.items()}), encoding="utf-8"
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        mock_manifest=manifest,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'provenance.db'}",
    )
    with TestClient(create_app(cfg)) as instance:
        yield instance


def profile(client):
    value = client.post("/api/profile", json={}).json()
    return value["worker_id"], {"Authorization": "Bearer " + value["token"]}


def say(client, headers, name, value=0):
    result = client.post(
        "/api/utterance", headers=headers, files={"audio": (f"{name}.wav", clip(value), "audio/wav")}
    )
    assert result.status_code == 200, result.text
    return result.json()


def records(client, worker):
    with client.app.state.ledger.engine.connect() as conn:
        return {
            row["id"]: dict(row)
            for row in conn.execute(select(utterances).where(utterances.c.worker_id == worker)).mappings()
        }


def acknowledge_identity(client, headers, proposal):
    assert proposal["confirmation_stage"] == "IDENTITY"
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": proposal["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200, response.text
    final = response.json()
    assert final["confirmation_stage"] == "FINAL"
    assert final["batch_id"] != proposal["batch_id"]
    assert client.get("/api/ledger", headers=headers).json() == []
    assert client.get("/api/employers", headers=headers).json() == []
    return final


@pytest.mark.parametrize("same_audio", [True, False])
def test_two_uploads_remain_distinct_ordered_sources_after_confirmation(client, same_audio):
    worker, headers = profile(client)
    original = say(client, headers, "work")
    answer = say(client, headers, "rate", 0 if same_audio else 1)
    first, second = original["utterance_id"], answer["utterance_id"]
    assert first != second
    assert answer["primary_utterance_id"] == first
    assert answer["source_utterance_ids"] == [first, second]
    assert client.get("/api/ledger", headers=headers).json() == []
    answer = acknowledge_identity(client, headers, answer)
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": answer["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 200
    entry = client.get("/api/ledger", headers=headers).json()[0]
    assert entry["utterance_id"] == first
    assert entry["audio_sha256"] == hashlib.sha256(clip()).hexdigest()
    assert [item["utterance_id"] for item in entry["sources"]] == [first, second]
    assert [item["role"] for item in entry["sources"]] == ["STATEMENT", "CLARIFICATION"]
    source_rows = records(client, worker)
    assert source_rows[first]["status"] == source_rows[second]["status"] == "COMMITTED"
    assert source_rows[first]["original_filename"] == "work.wav"
    assert source_rows[second]["original_filename"] == "rate.wav"
    assert all(item["audio_url"] for item in entry["sources"])
    assert client.get("/api/integrity", headers=headers).json()["status"] == "OK"


def test_multiple_field_clarifications_and_voice_yes_are_all_preserved(client):
    worker, headers = profile(client)
    responses = [
        say(client, headers, name, index) for index, name in enumerate(["multi", "name", "paid", "rate"])
    ]
    ids = [response["utterance_id"] for response in responses]
    assert len(set(ids)) == 4
    assert responses[-1]["state"] == "AWAITING_CONFIRM", responses
    acknowledge_identity(client, headers, responses[-1])
    result = say(client, headers, "yes", 5)
    assert result["state"] == "COMMITTED"
    rows = records(client, worker)
    confirmation_id = next(
        identity for identity, row in rows.items() if row["original_filename"] == "yes.wav"
    )
    assert confirmation_id not in ids
    entries = client.get("/api/ledger", headers=headers).json()
    assert len(entries) == 2
    for entry in entries:
        assert [item["utterance_id"] for item in entry["sources"]] == ids + [confirmation_id]
        assert entry["sources"][-1]["role"] == "CONFIRMATION"
    assert all(rows[identity]["status"] == "COMMITTED" for identity in ids + [confirmation_id])


def test_invalid_clarification_is_not_contributing_evidence(client):
    worker, headers = profile(client)
    first = say(client, headers, "work")
    bad = say(client, headers, "bad")
    answer = say(client, headers, "rate")
    final = acknowledge_identity(client, headers, answer)
    client.post("/api/confirm", headers=headers, json={"batch_id": final["batch_id"], "answer": "yes"})
    rows = records(client, worker)
    assert rows[bad["utterance_id"]]["status"] == "REJECTED"
    entry = client.get("/api/ledger", headers=headers).json()[0]
    assert [item["utterance_id"] for item in entry["sources"]] == [
        first["utterance_id"],
        answer["utterance_id"],
    ]


@pytest.mark.parametrize("finish", ["reject", "replace", "expire", "two_failures"])
def test_abandoned_sources_are_rejected_without_entries(client, finish):
    worker, headers = profile(client)
    first = say(client, headers, "work")
    ids = [first["utterance_id"]]
    if finish != "two_failures":
        answer = say(client, headers, "rate")
        ids.append(answer["utterance_id"])
    if finish == "reject":
        client.post("/api/confirm", headers=headers, json={"batch_id": answer["batch_id"], "answer": "no"})
    elif finish == "replace":
        say(client, headers, "new")
    elif finish == "expire":
        with client.app.state.ledger.transaction() as conn:
            conn.execute(
                update(conversation)
                .where(conversation.c.worker_id == worker)
                .values(expires_at=(service.now() - timedelta(seconds=1)).isoformat())
            )
        client.app.state.ledger.state(worker)
    else:
        say(client, headers, "bad")
        say(client, headers, "bad")
    assert all(records(client, worker)[identity]["status"] == "REJECTED" for identity in ids)
    assert client.get("/api/ledger", headers=headers).json() == []


def test_pending_sources_survive_ledger_restart(client):
    worker, headers = profile(client)
    first = say(client, headers, "work")
    ledger = client.app.state.ledger
    reloaded = Ledger(str(ledger.engine.url))
    assert reloaded.state(worker)[1]["sources"][0]["utterance_id"] == first["utterance_id"]
    reloaded.engine.dispose()
    final = say(client, headers, "rate")
    assert final["primary_utterance_id"] == first["utterance_id"]


def test_retention_preserves_exported_evidence_and_purge_removes_links(client):
    from app.ledger.models import entry_sources

    worker, headers = profile(client)
    first, answer = say(client, headers, "work"), say(client, headers, "rate")
    final = acknowledge_identity(client, headers, answer)
    client.post("/api/confirm", headers=headers, json={"batch_id": final["batch_id"], "answer": "yes"})
    ledger = client.app.state.ledger
    head = ledger.integrity(worker)["head"]
    with ledger.transaction() as conn:
        conn.execute(
            update(utterances)
            .where(utterances.c.worker_id == worker)
            .values(created_at=(service.now() - timedelta(days=31)).isoformat())
        )
    assert cleanup_audio(ledger, client.app.state.stt.settings.data_dir, 30) == 2
    exported = client.get("/api/export.json", headers=headers).json()
    assert len(exported["entries"][0]["sources"]) == 2
    assert {row["id"] for row in exported["utterances"]} == {first["utterance_id"], answer["utterance_id"]}
    assert "audio_path" not in json.dumps(exported)
    assert "token_hash" not in json.dumps(exported)
    assert ledger.integrity(worker)["head"] == head
    assert client.delete("/api/me", headers=headers).status_code == 204
    with ledger.engine.connect() as conn:
        assert conn.execute(select(entry_sources).where(entry_sources.c.worker_id == worker)).all() == []


def test_old_failed_recording_cannot_replace_a_newer_turn(client):
    worker, headers = profile(client)
    original = client.app.state.stt.transcribe
    client.app.state.stt.transcribe = AsyncMock(side_effect=SpeechError("synthetic_failure"))
    failed = say(client, headers, "work")
    client.app.state.stt.transcribe = original
    pending = say(client, headers, "new")
    # Equal clock timestamps must still respect upload insertion order.
    with client.app.state.ledger.transaction() as conn:
        conn.execute(
            update(utterances)
            .where(utterances.c.worker_id == worker)
            .values(created_at="2026-10-27T12:00:00+05:30")
        )
    response = client.post(f"/api/utterance/{failed['utterance_id']}/retry", headers=headers)
    assert response.status_code == 409
    assert client.app.state.ledger.state(worker)[1]["batch_id"] == pending["batch_id"]


def test_original_filename_survives_parse_update_and_is_used_on_retry(client):
    worker, headers = profile(client)
    result = say(client, headers, "work")
    identity = result["utterance_id"]
    ledger = client.app.state.ledger
    ledger.set_state(worker, "IDLE", {})
    with ledger.transaction() as conn:
        conn.execute(update(utterances).where(utterances.c.id == identity).values(status="FAILED"))
    response = client.post(f"/api/utterance/{identity}/retry", headers=headers)
    assert response.status_code == 200
    assert response.json()["state"] == "NEEDS_CLARIFICATION", response.json()
    assert records(client, worker)[identity]["original_filename"] == "work.wav"


def test_voice_undo_and_confirmation_keep_their_own_recording_statuses(client):
    worker, headers = profile(client)
    say(client, headers, "work")
    answer = say(client, headers, "rate")
    answer = acknowledge_identity(client, headers, answer)
    client.post("/api/confirm", headers=headers, json={"batch_id": answer["batch_id"], "answer": "yes"})
    undo = say(client, headers, "undo", 6)
    assert undo["state"] == "AWAITING_CONFIRM"
    assert say(client, headers, "yes", 7)["state"] == "COMMITTED"
    source_rows = records(client, worker)
    undo_id = undo["utterance_id"]
    yes_id = next(identity for identity, row in source_rows.items() if row["original_filename"] == "yes.wav")
    void = client.get("/api/ledger", headers=headers).json()[0]
    assert void["kind"] == "VOID" and void["utterance_id"] == undo_id
    assert [item["utterance_id"] for item in void["sources"]] == [undo_id, yes_id]
    assert source_rows[undo_id]["status"] == source_rows[yes_id]["status"] == "COMMITTED"


def test_voice_no_rejects_all_contributors_and_the_no_recording(client):
    worker, headers = profile(client)
    first, answer = say(client, headers, "work"), say(client, headers, "rate")
    assert say(client, headers, "no")["state"] == "REJECTED"
    rows = records(client, worker)
    assert len(rows) == 3
    assert all(row["status"] == "REJECTED" for row in rows.values())
    assert first["utterance_id"] != answer["utterance_id"]
    assert client.get("/api/ledger", headers=headers).json() == []


def test_exports_do_not_expose_another_workers_recordings(client):
    a, headers_a = profile(client)
    b, headers_b = profile(client)
    first_a, first_b = say(client, headers_a, "work"), say(client, headers_b, "new")
    exported = client.get("/api/export.json", headers=headers_a).json()
    assert [row["id"] for row in exported["utterances"]] == [first_a["utterance_id"]]
    assert first_b["utterance_id"] not in json.dumps(exported)
    assert client.app.state.ledger.entries(a) == []
    assert client.app.state.ledger.entries(b) == []


@pytest.mark.parametrize("bad_source", ["foreign", "wrong_hash", "duplicate", "confirmation_role"])
def test_bad_secondary_source_rolls_back_whole_batch(tmp_path, bad_source):
    from app.ledger.models import entry_sources

    ledger = Ledger(f"sqlite:///{tmp_path / 'source-validation.db'}")
    worker, _ = ledger.create_profile()
    other, _ = ledger.create_profile()
    with ledger.transaction() as conn:
        for identity, owner in [("primary", worker), ("second", worker), ("foreign", other)]:
            conn.execute(
                insert(utterances).values(
                    id=identity,
                    worker_id=owner,
                    audio_sha256="evidence",
                    stt_verbatim="आज शर्मा के यहाँ काम किया" if identity == "primary" else "पाँच सौ",
                    status="PARSED",
                    created_at=service.now().isoformat(),
                )
            )
    sources = [
        dict(utterance_id="primary", audio_sha256="evidence", role="STATEMENT"),
        dict(utterance_id="second", audio_sha256="evidence", role="CLARIFICATION"),
    ]
    batch = ledger.prepare(
        worker,
        [dict(kind="WORK", employer="शर्मा", date=service.now().date().isoformat(), days=1, rate_inr=500)],
        "evidence",
        "primary",
        sources=sources,
    )
    assert ledger.state(worker)[1]["stage"] == "IDENTITY"
    ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    batch = ledger.state(worker)[1]["batch_id"]
    _, payload = ledger.state(worker)
    if bad_source == "foreign":
        payload["sources"][1]["utterance_id"] = "foreign"
    elif bad_source == "wrong_hash":
        payload["sources"][1]["audio_sha256"] = "wrong"
    elif bad_source == "duplicate":
        payload["sources"][1]["utterance_id"] = "primary"
    else:
        payload["sources"][1]["role"] = "CONFIRMATION"
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    with pytest.raises(ValueError):
        ledger.confirm(worker, batch, True)
    assert ledger.entries(worker) == [] and ledger.employers(worker) == []
    with ledger.engine.connect() as conn:
        assert conn.execute(select(entry_sources)).all() == []
