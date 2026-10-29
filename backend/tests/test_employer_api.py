import io
import json
import wave

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    manifest = tmp_path / "speech.json"
    manifest.write_text(
        json.dumps(
            {
                "work.wav": {"verbatim": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
                "partial.wav": {"verbatim": "काम किया"},
                "name.wav": {"verbatim": "शर्मा जी"},
                "days.wav": {"verbatim": "दो"},
                "rate.wav": {"verbatim": "पाँच सौ"},
                "yes.wav": {"verbatim": "हाँ"},
                "no.wav": {"verbatim": "नहीं"},
                "other.wav": {"verbatim": "आज गुप्ता जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
                "candidate.wav": {"verbatim": "आज शमा जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
                "auto.wav": {"verbatim": "आज शरमा जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    cfg = Settings(
        _env_file=None,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'ledger.db'}",
        mock_manifest=manifest,
    )
    with TestClient(create_app(cfg)) as client:
        profile = client.post("/api/profile", json={}).json()
        client.headers["Authorization"] = "Bearer " + profile["token"]
        yield client


def upload(client, filename):
    content = io.BytesIO()
    with wave.open(content, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\0\0" * 16000)
    response = client.post("/api/utterance", files={"audio": (filename, content.getvalue(), "audio/wav")})
    assert response.status_code == 200, response.text
    return response.json()


def answer(client, proposal, value="yes"):
    return client.post("/api/confirm", json={"batch_id": proposal["batch_id"], "answer": value})


def test_first_employer_requires_identity_then_separate_final_yes(client):
    identity = upload(client, "work.wav")
    assert identity["confirmation_stage"] == "IDENTITY"
    assert client.get("/api/employers").json() == []
    final = answer(client, identity).json()
    assert final["state"] == "AWAITING_CONFIRM"
    assert final["confirmation_stage"] == "FINAL"
    assert final["batch_id"] != identity["batch_id"]
    assert client.get("/api/ledger").json() == []
    assert client.get("/api/employers").json() == []
    assert answer(client, identity).status_code == 409
    assert answer(client, final).json()["state"] == "COMMITTED"
    assert len(client.get("/api/ledger").json()) == 1
    assert answer(client, final).status_code == 409


@pytest.mark.parametrize("reject_stage", ["IDENTITY", "FINAL"])
def test_no_abandons_without_employer_or_entries(client, reject_stage):
    proposal = upload(client, "work.wav")
    if reject_stage == "FINAL":
        proposal = answer(client, proposal).json()
    assert answer(client, proposal, "no").json()["state"] == "REJECTED"
    assert client.get("/api/employers").json() == []
    assert client.get("/api/ledger").json() == []


def test_spoken_identity_and_final_yes_are_separate_evidence(client):
    original = upload(client, "work.wav")
    final = upload(client, "yes.wav")
    assert final["state"] == "AWAITING_CONFIRM"
    assert final["confirmation_stage"] == "FINAL"
    assert client.get("/api/ledger").json() == []
    assert upload(client, "yes.wav")["state"] == "COMMITTED"
    sources = client.get("/api/ledger").json()[0]["sources"]
    assert [item["role"] for item in sources] == ["STATEMENT", "IDENTITY_CONFIRMATION", "CONFIRMATION"]
    assert len({item["utterance_id"] for item in sources}) == 3
    assert sources[0]["utterance_id"] == original["utterance_id"]
    assert client.get("/api/integrity").json()["status"] == "OK"


def test_all_missing_fields_collected_before_identity_question(client):
    assert upload(client, "partial.wav")["state"] == "NEEDS_CLARIFICATION"
    assert upload(client, "name.wav")["state"] == "NEEDS_CLARIFICATION"
    assert upload(client, "days.wav")["state"] == "NEEDS_CLARIFICATION"
    identity = upload(client, "rate.wav")
    assert identity["confirmation_stage"] == "IDENTITY"
    final = upload(client, "yes.wav")
    assert final["confirmation_stage"] == "FINAL"
    assert upload(client, "yes.wav")["state"] == "COMMITTED"
    entry = client.get("/api/ledger").json()[0]
    assert entry["amount_inr"] == 1000
    assert [s["role"] for s in entry["sources"]] == [
        "STATEMENT",
        "CLARIFICATION",
        "CLARIFICATION",
        "CLARIFICATION",
        "IDENTITY_CONFIRMATION",
        "CONFIRMATION",
    ]


def test_explicit_different_name_never_uses_sole_known_employer(client):
    first = upload(client, "work.wav")
    final = answer(client, first).json()
    assert answer(client, final).json()["state"] == "COMMITTED"
    known = upload(client, "work.wav")
    assert known["confirmation_stage"] == "DUPLICATE"
    other = upload(client, "other.wav")
    assert other["confirmation_stage"] == "IDENTITY"
    assert "गुप्ता" in other["reply_text"]
    assert len(client.get("/api/employers").json()) == 1
    assert answer(client, known).status_code == 409


@pytest.mark.parametrize("clip,stage", [("candidate.wav", "IDENTITY"), ("auto.wav", "DUPLICATE")])
def test_fuzzy_matches_use_canonical_employer_and_required_stage(client, clip, stage):
    ledger = client.app.state.ledger
    worker = ledger.authenticate(client.headers["Authorization"].split()[1])
    from app.ledger.service import now

    batch = ledger.prepare(
        worker, [dict(kind="WORK", employer="शर्मा जी", date=now().date().isoformat(), days=1, rate_inr=500)]
    )
    ledger.confirm(worker, batch, True)
    employer_id = ledger.employers(worker)[0]["id"]
    proposal = upload(client, clip)
    assert proposal["confirmation_stage"] == stage
    assert proposal["ops_preview"][0]["employer"] == "शर्मा जी"
    if stage == "IDENTITY":
        proposal = answer(client, proposal).json()
        assert len(ledger.entries(worker)) == 1
    assert proposal["confirmation_stage"] == "DUPLICATE"
    proposal = answer(client, proposal).json()
    assert proposal["confirmation_stage"] == "FINAL"
    assert len(ledger.entries(worker)) == 1
    assert answer(client, proposal).json()["state"] == "COMMITTED"
    assert {entry["employer_id"] for entry in ledger.entries(worker)} == {employer_id}
    assert len(ledger.employers(worker)) == 1


def test_accepted_identity_survives_server_restart_before_final_save(tmp_path):
    cfg = Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'restart.db'}")
    with TestClient(create_app(cfg)) as first:
        profile = first.post("/api/profile", json={}).json()
        headers = {"Authorization": "Bearer " + profile["token"]}
        first.headers.update(headers)
        identity = upload(first, "sample.wav")
        final = answer(first, identity).json()
        assert final["confirmation_stage"] == "FINAL"
        assert first.get("/api/employers").json() == []
    with TestClient(create_app(cfg)) as restarted:
        restarted.headers.update(headers)
        assert answer(restarted, identity).status_code == 409
        assert answer(restarted, final).json()["state"] == "COMMITTED"
        assert len(restarted.get("/api/ledger").json()) == 2


@pytest.mark.parametrize("method", ["button", "voice"])
def test_malformed_source_role_cannot_crash_or_commit(client, method):
    from sqlalchemy import update

    from app.ledger.models import conversation

    proposal = upload(client, "work.wav")
    ledger = client.app.state.ledger
    worker = ledger.authenticate(client.headers["Authorization"].split()[1])
    payload = ledger.state(worker)[1]
    payload["sources"][0]["role"] = []
    with ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == worker)
            .values(payload_json=json.dumps(payload))
        )
    if method == "button":
        assert answer(client, proposal).status_code == 409
        assert answer(client, proposal, "no").json()["state"] == "REJECTED"
    else:
        assert upload(client, "yes.wav")["state"] == "NEEDS_CLARIFICATION"
    assert ledger.entries(worker) == ledger.employers(worker) == []
