from datetime import date

from app.nlu.parse import parse

TODAY = date(2026, 10, 26)


def test_work_and_payment_and_grounded_values():
    result = parse("आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले", today=TODAY)
    assert result.intent == "ADD_ENTRIES"
    assert result.missing == []
    assert result.ops[0]["days"] == 1
    assert result.ops[0]["rate_inr"] == 500
    assert result.ops[1]["amount_inr"] == 200
    assert result.ops[0]["employer"] == "शर्मा जी"


def test_half_days_and_missing_rate():
    result = parse("कल शर्मा जी के यहाँ आधा दिन काम किया", today=TODAY)
    assert result.ops[0]["date"] == "2026-10-25"
    assert result.ops[0]["days"] == 0.5
    assert result.missing == ["rate"]


def test_ambiguity_hours_multiple_employers_and_unrecognized_content():
    assert parse("आज शर्मा जी के यहाँ दो-तीन सौ मिले", today=TODAY).flags
    assert parse("शर्मा जी के यहाँ आठ घंटे काम किया", today=TODAY).flags
    assert parse("आज शर्मा जी के यहाँ और वर्मा जी के यहाँ काम किया", today=TODAY).flags
    assert parse("चाय पीने चलो", today=TODAY).intent == "UNKNOWN"


def test_query_and_advance_do_not_create_work():
    assert parse("सबका हिसाब बताओ", today=TODAY).intent == "QUERY_ALL"
    assert parse("शर्मा जी का कितना बाकी है", employers=["शर्मा जी"], today=TODAY).query == "शर्मा जी"
    result = parse("शर्मा जी से डेढ़ सौ एडवांस मिले", today=TODAY)
    assert len(result.ops) == 1
    assert result.ops[0]["kind"] == "ADVANCE"
    assert result.ops[0]["amount_inr"] == 150
