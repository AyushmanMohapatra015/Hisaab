from datetime import date

import pytest

from app.nlu.parse import fill_field, parse

TODAY = date(2026, 10, 26)


@pytest.mark.parametrize("answer", ["दो-तीन सौ", "दो – तीन सौ", "500-600", "-500", "पाँच या छह सौ"])
@pytest.mark.parametrize("field", ["rate", "amount", "days"])
def test_numeric_clarifications_reject_ranges_and_negative_values(answer, field):
    pending = parse("आज शर्मा जी के यहाँ काम किया", today=TODAY)
    with pytest.raises(ValueError):
        fill_field(pending, field, answer)
    assert pending.ops[0]["rate_inr"] is None


@pytest.mark.parametrize(
    "text",
    [
        "आज शर्मा जी से पाँच सौ नहीं मिले",
        "शर्मा जी ने पाँच सौ नहीं दिए",
        "शर्मा जी से एडवांस नहीं मिला",
        "आज काम नहीं किया पाँच सौ दिहाड़ी",
    ],
)
def test_negated_statements_cannot_propose_positive_entries(text):
    result = parse(text, today=TODAY)
    assert result.flags == ["negated_statement"]
    assert result.ops == []


@pytest.mark.parametrize("field,answer", [("rate", "पाँच सौ नहीं"), ("employer", "शर्मा नहीं")])
def test_negated_clarification_is_not_an_answer(field, answer):
    with pytest.raises(ValueError):
        fill_field(parse("आज शर्मा जी के यहाँ काम किया", today=TODAY), field, answer)


def test_positive_exact_clarification_still_completes():
    result = fill_field(parse("आज शर्मा जी के यहाँ काम किया", today=TODAY), "rate", "पाँच सौ")
    assert result.ops[0]["rate_inr"] == 500
    assert result.missing == [] and result.flags == []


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
