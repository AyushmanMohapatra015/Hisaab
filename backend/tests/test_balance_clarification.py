import io
import json
import wave
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.config import Settings
from app.ledger import service
from app.ledger.models import conversation, utterances
from app.main import create_app
from app.nlu.parse import ParseResult, fill_field


def wav_bytes():
    content = io.BytesIO()
    with wave.open(content, "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(b"\0\0" * 16000)
    return content.getvalue()


@pytest.fixture
def client(tmp_path):
    manifest = tmp_path / "queries.json"
    phrases = {
        "ask": "कितना बाकी है",
        "sharma": "शर्मा जी",
        "verma": "वर्मा जी",
        "short": "वर्मा",
        "suffix": "वर्मा जी का।",
        "unknown": "अनजान मालिक",
        "both": "शर्मा जी और वर्मा जी",
        "both_query": "शर्मा जी और वर्मा जी का कितना बाकी है",
        "all": "सबका हिसाब बताओ",
        "yes": "हाँ",
        "no": "नहीं",
        "foreign": "गुप्ता जी",
        "new": "आज शर्मा जी के यहाँ काम किया सात सौ दिहाड़ी",
        "missing_employer": "आज काम किया पाँच सौ दिहाड़ी",
        "missing_rate": "आज शर्मा जी के यहाँ काम किया",
        "resolved_query": "शर्मा जी का कितना बाकी है",
        "live_reference": "शर्मा जी से कितना पैसा बाकी है?",
        "live_transcript": "शर्मा जी से कितने पैसे बाकी हैं",
        "ram_ji": "राम जी",
        "undo": "आखिरी वाला हटाओ",
        "long": "श्री राम प्रसाद शर्मा जी",
        "substring": "आराम",
        "ram": "राम",
        "malformed": "blah blah",
    }
    manifest.write_text(
        json.dumps({f"{name}.wav": {"verbatim": text} for name, text in phrases.items()}), encoding="utf-8"
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        mock_manifest=manifest,
        data_dir=tmp_path,
        db_url=f"sqlite:///{tmp_path / 'queries.db'}",
    )
    with TestClient(create_app(cfg)) as instance:
        yield instance


def worker(client):
    response = client.post("/api/profile", json={})
    assert response.status_code == 201
    profile = response.json()
    return profile["worker_id"], {"Authorization": "Bearer " + profile["token"]}


def speak(client, headers, name):
    response = client.post(
        "/api/utterance", headers=headers, files={"audio": (f"{name}.wav", wav_bytes(), "audio/wav")}
    )
    assert response.status_code == 200, response.text
    return response.json()


def seed(client, identity, name="शर्मा जी", rate=500, paid=200):
    ledger = client.app.state.ledger
    today = service.now().date().isoformat()
    ops = [dict(kind="WORK", employer=name, date=today, days=1, rate_inr=rate)]
    if paid:
        ops.append(dict(kind="PAYMENT", employer=name, date=today, amount_inr=paid))
    ledger.confirm(identity, ledger.prepare(identity, ops), True)


def seed_two(client, identity):
    seed(client, identity)
    seed(client, identity, "वर्मा जी", 900, 100)


def counts(client, identity):
    ledger = client.app.state.ledger
    return len(ledger.entries(identity)), len(ledger.employers(identity))


@pytest.mark.parametrize("name", ["live_reference", "live_transcript"])
def test_live_balance_wording_answers_without_writes_or_other_profile_data(client, name):
    identity, headers = worker(client)
    other, _ = worker(client)
    seed(client, identity)
    seed(client, other, rate=900, paid=100)
    before = counts(client, identity)
    answer = speak(client, headers, name)
    assert answer["state"] == "ANSWERED", answer
    assert len(answer["balance_snapshot"]) == 1
    assert answer["balance_snapshot"][0]["balance_inr"] == 300
    assert "batch_id" not in answer
    assert counts(client, identity) == before


@pytest.mark.parametrize(
    "text",
    [
        "शर्मा जी से कितना पैसा बाकी है?",
        "शर्मा जी से कितने पैसे बाकी हैं",
        "शर्मा जी का कितना रुपये बाकी है।",
        "शर्मा जी का बाकी कितना पैसा है",
        "शर्मा जी का हिसाब बताओ",
    ],
)
def test_balance_query_wording(text):
    from app.nlu.parse import parse

    result = parse(text, employers=["शर्मा जी"])
    assert result.intent == "QUERY_BALANCE"
    assert result.query == "शर्मा जी"
    assert result.ops == [] and result.missing == []


@pytest.mark.parametrize("text", ["कितने पैसे बाकी हैं", "कितना पैसा बाकी है?"])
def test_balance_wording_requires_employer(text):
    from app.nlu.parse import parse

    result = parse(text, employers=["शर्मा जी"])
    assert result.intent == "QUERY_BALANCE"
    assert result.query is None and result.missing == ["employer"]


@pytest.mark.parametrize("text", ["आज दिन कैसा है", "पैसा बाकी है", "कितने पैसे मिले"])
def test_general_or_receipt_wording_is_not_balance_query(text):
    from app.nlu.parse import parse

    assert parse(text, employers=["शर्मा जी"]).intent != "QUERY_BALANCE"


@pytest.mark.parametrize("name", ["verma", "short", "suffix"])
def test_missing_employer_query_answers_clears_state_and_preserves_next_turn(client, name):
    identity, headers = worker(client)
    seed_two(client, identity)
    before = counts(client, identity)
    question = speak(client, headers, "ask")
    assert question["state"] == "NEEDS_CLARIFICATION"
    assert question["reply_text"] == "किसका हिसाब बताऊँ?"
    assert question.get("utterance_id")
    state, payload = client.app.state.ledger.state(identity)
    assert state == "AWAITING_CLARIFICATION"
    assert payload["result"]["intent"] == "QUERY_BALANCE"
    answer = speak(client, headers, name)
    assert answer["state"] == "ANSWERED", answer
    assert answer["balance_snapshot"][0]["name"] == "वर्मा जी"
    assert answer["balance_snapshot"][0]["balance_inr"] == 800
    assert "आठ सौ" in answer["reply_text"]
    assert "batch_id" not in answer
    with client.app.state.ledger.engine.connect() as conn:
        assert conn.scalar(select(conversation.c.state).where(conversation.c.worker_id == identity)) == "IDLE"
    following = speak(client, headers, "new")
    assert following["state"] == "AWAITING_CONFIRM", following
    assert following["ops_preview"][0]["rate_inr"] == 700
    assert counts(client, identity) == before


@pytest.mark.parametrize(
    "replacement,expected", [("all", "ANSWERED"), ("new", "AWAITING_CONFIRM"), ("undo", "AWAITING_CONFIRM")]
)
def test_complete_command_replaces_query_clarification_without_creating_name(client, replacement, expected):
    identity, headers = worker(client)
    seed_two(client, identity)
    before = counts(client, identity)
    speak(client, headers, "ask")
    result = speak(client, headers, replacement)
    assert result["state"] == expected, result
    assert counts(client, identity) == before
    if expected == "ANSWERED":
        assert client.app.state.ledger.state(identity)[0] == "IDLE"


def test_two_unknown_answers_reset_query_without_writes(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    before = counts(client, identity)
    speak(client, headers, "ask")
    first = speak(client, headers, "unknown")
    assert first["state"] == "NEEDS_CLARIFICATION"
    assert first["reply_text"] == "किसका हिसाब बताऊँ?"
    assert client.app.state.ledger.state(identity)[1]["attempts"] == 1
    second = speak(client, headers, "unknown")
    assert second["state"] == "NEEDS_CLARIFICATION"
    assert client.app.state.ledger.state(identity)[0] == "IDLE"
    assert speak(client, headers, "verma")["state"] != "ANSWERED"
    assert counts(client, identity) == before
    with client.app.state.ledger.engine.connect() as conn:
        statuses = conn.scalars(select(utterances.c.status).where(utterances.c.worker_id == identity)).all()
    assert all(status == "PARSED" for status in statuses)


def test_expired_query_and_idle_confirmation_never_write(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    before = counts(client, identity)
    speak(client, headers, "ask")
    with client.app.state.ledger.transaction() as conn:
        conn.execute(
            update(conversation)
            .where(conversation.c.worker_id == identity)
            .values(expires_at=(service.now() - timedelta(seconds=1)).isoformat())
        )
    assert speak(client, headers, "verma")["state"] != "ANSWERED"
    assert speak(client, headers, "yes")["state"] != "COMMITTED"
    assert counts(client, identity) == before


def test_foreign_employer_name_cannot_answer_or_leak_balance(client):
    a, headers = worker(client)
    b, _ = worker(client)
    seed_two(client, a)
    seed(client, b, "गुप्ता जी", 12345, 0)
    speak(client, headers, "ask")
    result = speak(client, headers, "foreign")
    assert result["state"] == "NEEDS_CLARIFICATION"
    assert not result.get("balance_snapshot")
    assert "12345" not in json.dumps(result)
    assert counts(client, a) == (4, 2)


def test_multiple_employers_in_query_are_clarified_without_guessing(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    result = speak(client, headers, "both_query")
    assert result["state"] == "NEEDS_CLARIFICATION"
    assert speak(client, headers, "sharma")["balance_snapshot"][0]["balance_inr"] == 300
    assert counts(client, identity) == (4, 2)


def test_query_without_any_records_answers_empty_without_sticky_clarification(client):
    identity, headers = worker(client)
    result = speak(client, headers, "ask")
    assert result["state"] == "ANSWERED"
    assert result["balance_snapshot"] == []
    assert client.app.state.ledger.state(identity)[0] == "IDLE"


def test_stale_add_batch_is_invalidated_when_query_replaces_it(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    pending = speak(client, headers, "new")
    speak(client, headers, "ask")
    response = client.post(
        "/api/confirm", headers=headers, json={"batch_id": pending["batch_id"], "answer": "yes"}
    )
    assert response.status_code == 409
    assert speak(client, headers, "verma")["state"] == "ANSWERED"
    assert counts(client, identity) == (4, 2)


@pytest.mark.parametrize(
    "names,answer,expected",
    [
        (["वर्मा जी", "शर्मा जी"], "वर्मा जी", "वर्मा जी"),
        (["वर्मा जी", "शर्मा जी"], "वर्मा", "वर्मा जी"),
        (["राम", "राम जी"], "राम", "राम"),
        (["श्री राम प्रसाद शर्मा जी"], "श्री राम प्रसाद शर्मा जी", "श्री राम प्रसाद शर्मा जी"),
    ],
)
def test_query_name_resolution_uses_exact_known_names_before_honorific_aliases(names, answer, expected):
    pending = ParseResult(intent="QUERY_BALANCE", missing=["employer"])
    result = fill_field(pending, "employer", answer, employers=names)
    assert result.query == expected and result.missing == [] and result.ops == []
    assert pending.query is None


@pytest.mark.parametrize(
    "names,answer",
    [
        (["राम"], "आराम"),
        (["राम लाल", "राम पाल"], "राम"),
        (["शर्मा जी"], "गुप्ता जी"),
        (["शर्मा जी", "वर्मा जी"], "शर्मा जी और वर्मा जी"),
        (["राम जी", "राम  जी"], "राम"),
    ],
)
def test_query_name_resolution_rejects_unknown_substrings_and_ambiguity(names, answer):
    with pytest.raises(ValueError):
        fill_field(
            ParseResult(intent="QUERY_BALANCE", missing=["employer"]), "employer", answer, employers=names
        )


def test_long_exact_known_name_is_accepted_in_api_clarification(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    seed(client, identity, "श्री राम प्रसाद शर्मा जी", 450, 0)
    speak(client, headers, "ask")
    result = speak(client, headers, "long")
    assert result["state"] == "ANSWERED"
    assert result["balance_snapshot"][0]["balance_inr"] == 450
    assert counts(client, identity) == (5, 3)


def test_unknown_then_correct_answer_recovers_without_losing_query(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    speak(client, headers, "ask")
    speak(client, headers, "unknown")
    assert speak(client, headers, "sharma")["state"] == "ANSWERED"
    assert client.app.state.ledger.state(identity)[0] == "IDLE"
    assert counts(client, identity) == (4, 2)


def test_replacement_query_during_missing_add_employer_does_not_create_a_literal_command_name(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    result = speak(client, headers, "missing_employer")
    assert result["state"] == "NEEDS_CLARIFICATION"
    assert client.app.state.ledger.state(identity)[1]["field"] == "employer"
    result = speak(client, headers, "all")
    assert result["state"] == "ANSWERED"
    assert counts(client, identity) == (4, 2)
    assert client.app.state.ledger.state(identity)[0] == "IDLE"


def test_large_balance_query_keeps_numeric_result_when_speech_range_is_exceeded(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    today = service.now().date().isoformat()
    ledger = client.app.state.ledger
    batch = ledger.prepare(
        identity, [dict(kind="WORK", employer="वर्मा जी", date=today, days=3, rate_inr=500000000)]
    )
    ledger.confirm(identity, batch, True)
    speak(client, headers, "ask")
    result = speak(client, headers, "verma")
    assert result["state"] == "ANSWERED"
    assert result["reply_text"] == "पूरा हिसाब स्क्रीन पर देखें।"
    assert result["balance_snapshot"][0]["balance_inr"] == 1500000800
    assert ledger.state(identity)[0] == "IDLE"
    employer_id = result["balance_snapshot"][0]["id"]
    response = client.get(f"/api/balance?employer_id={employer_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["balance_snapshot"][0]["balance_inr"] == 1500000800


@pytest.mark.parametrize("answer", ["हाँ", "सबका हिसाब बताओ", "पाँच सौ"])
def test_non_name_clarification_is_not_stored_as_new_add_employer(answer):
    pending = ParseResult(
        intent="ADD_ENTRIES",
        missing=["employer"],
        ops=[dict(kind="WORK", employer=None, date="2026-10-27", days=1, rate_inr=500)],
    )
    with pytest.raises(ValueError):
        fill_field(pending, "employer", answer)
    assert pending.ops[0]["employer"] is None


@pytest.mark.parametrize("initial", ["missing_employer", "missing_rate"])
def test_new_balance_question_replaces_an_unfinished_add_clarification(client, initial):
    identity, headers = worker(client)
    seed_two(client, identity)
    speak(client, headers, initial)
    assert client.app.state.ledger.state(identity)[1]["result"]["intent"] == "ADD_ENTRIES"
    result = speak(client, headers, "ask")
    assert result["reply_text"] == "किसका हिसाब बताऊँ?"
    assert client.app.state.ledger.state(identity)[1]["result"]["intent"] == "QUERY_BALANCE"
    assert speak(client, headers, "verma")["balance_snapshot"][0]["balance_inr"] == 800
    assert counts(client, identity) == (4, 2)


def test_resolved_question_replaces_clarification_and_clears_state(client):
    identity, headers = worker(client)
    seed_two(client, identity)
    speak(client, headers, "ask")
    result = speak(client, headers, "resolved_query")
    assert result["state"] == "ANSWERED"
    assert result["balance_snapshot"][0]["name"] == "शर्मा जी"
    assert result["balance_snapshot"][0]["balance_inr"] == 300
    assert client.app.state.ledger.state(identity)[0] == "IDLE"
    assert counts(client, identity) == (4, 2)


@pytest.mark.parametrize("name,expected", [("ram", 300), ("ram_ji", 700)])
def test_exact_name_priority_in_complete_query_flow(client, name, expected):
    identity, headers = worker(client)
    seed(client, identity, "राम", 300, 0)
    seed(client, identity, "राम जी", 700, 0)
    speak(client, headers, "ask")
    result = speak(client, headers, name)
    assert result["state"] == "ANSWERED"
    assert result["balance_snapshot"][0]["balance_inr"] == expected
    assert client.app.state.ledger.state(identity)[0] == "IDLE"
    assert counts(client, identity) == (2, 2)
