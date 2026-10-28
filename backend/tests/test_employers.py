from datetime import date

import pytest

from app.nlu.employers import extract_employer_mentions, resolve_employer
from app.nlu.normalize import normalize
from app.nlu.parse import fill_field, parse, query_employer_name

TODAY = date(2026, 10, 28)


def candidates(*names):
    return [dict(id=f"employer-{index}", name=name) for index, name in enumerate(names)]


@pytest.mark.parametrize(
    "score,status",
    [
        (90, "auto_match"),
        (89.999, "candidate_question"),
        (75, "candidate_question"),
        (74.999, "new_name_question"),
    ],
)
def test_fuzzy_thresholds_require_unique_candidate(score, status):
    result = resolve_employer("शरमा", candidates("शर्मा"), scorer=lambda *_: score)
    assert result.status == status


@pytest.mark.parametrize("score", [75, 90, 100])
def test_tied_fuzzy_scores_are_ambiguous_in_any_candidate_order(score):
    known = candidates("शर्मा", "वर्मा")
    first = resolve_employer("अनजान", known, scorer=lambda *_: score)
    second = resolve_employer("अनजान", list(reversed(known)), scorer=lambda *_: score)
    assert first.status == second.status == "ambiguous"
    assert first.candidate_ids == second.candidate_ids


def test_exact_names_precede_honorific_aliases():
    known = candidates("राम", "राम जी")
    assert resolve_employer("राम", known).employer_id == "employer-0"
    assert resolve_employer("राम जी", known).employer_id == "employer-1"
    assert resolve_employer("राम साहब", known).status == "ambiguous"
    assert resolve_employer("शर्मा", candidates("शर्मा जी")).reason == "honorific_alias"


@pytest.mark.parametrize("name", ["आराम", "परशुराम", "रामजी"])
def test_known_name_is_not_a_substring_match(name):
    result = parse(f"आज {name} से सौ मिले", employers=["राम"], today=TODAY)
    assert result.spoken_employer == name
    assert resolve_employer(name, candidates("राम")).status not in {"exact", "auto_match"}


def test_two_employers_with_same_honorific_base_stay_distinct():
    result = parse("आज राम और राम जी से सौ मिले", employers=["राम", "राम जी"], today=TODAY)
    assert "multiple_employers" in result.flags
    assert len(extract_employer_mentions("राम और राम जी से सौ मिले", ["राम", "राम जी"])) == 2


def test_complete_multiword_name_replaces_short_known_name():
    result = parse("आज राम लाल के यहाँ काम किया पाँच सौ दिहाड़ी", employers=["राम"], today=TODAY)
    assert result.spoken_employer == "राम लाल"
    assert result.ops[0]["employer"] == "राम लाल"
    assert not result.flags


def test_unknown_explicit_name_never_uses_sole_known_fallback():
    known = candidates("शर्मा जी")
    assert resolve_employer(None, known).reason == "sole_known_employer"
    assert resolve_employer("गुप्ता जी", known).status == "new_name_question"
    result = parse("आज गुप्ता जी के यहाँ काम किया पाँच सौ दिहाड़ी", employers=["शर्मा जी"], today=TODAY)
    assert result.spoken_employer == "गुप्ता जी"
    assert result.ops[0]["employer"] == "गुप्ता जी"
    absent = parse("आज काम किया पाँच सौ दिहाड़ी", employers=["शर्मा जी"], today=TODAY)
    assert absent.spoken_employer is None
    assert absent.ops[0]["employer"] == "शर्मा जी"


@pytest.mark.parametrize("statement", ["आज गुप्ता जी ने सौ दिए", "आज गुप्ता जी काम किया पाँच सौ दिहाड़ी"])
def test_explicit_unknown_name_before_supported_action_never_falls_back(statement):
    result = parse(statement, employers=["शर्मा जी"], today=TODAY)
    assert result.spoken_employer == "गुप्ता जी"
    assert result.ops[0]["employer"] == "गुप्ता जी"


def test_query_never_guesses_unknown_or_absent_name():
    assert parse("कितना बाकी है", employers=["शर्मा जी"], today=TODAY).missing == ["employer"]
    assert parse("गुप्ता जी का कितना बाकी है", employers=["शर्मा जी"], today=TODAY).query is None
    with pytest.raises(ValueError):
        query_employer_name("शरमा", ["शर्मा जी"])


def test_missing_employer_can_be_new_multiword_name():
    initial = parse("कल आधा दिन काम किया", today=TODAY)
    result = fill_field(initial, "employer", "श्री राम प्रसाद शर्मा जी")
    assert result.spoken_employer == "श्री राम प्रसाद शर्मा जी"
    assert result.ops[0]["employer"] == "श्री राम प्रसाद शर्मा जी"
    assert result.missing == ["rate"]
    assert initial.ops[0]["employer"] is None


@pytest.mark.parametrize(
    "answer", ["हाँ", "जी", "सही", "पाँच सौ", "five hundred", "paanch sau", "राम और श्याम", "राम <script>"]
)
def test_missing_employer_rejects_commands_numbers_and_unsafe_name_tokens(answer):
    with pytest.raises(ValueError):
        fill_field(parse("आज काम किया पाँच सौ दिहाड़ी", today=TODAY), "employer", answer)


def test_supported_cue_aliases_preserve_names_and_unsupported_numbers():
    assert normalize("आज शर्मा ji के यहाँ काम किया पाँच सौ rate") == "आज शर्मा जी के यहाँ काम किया पाँच सौ रेट"
    assert normalize("rateमा rate") == "rateमा रेट"
    assert normalize("वो ऐसा अर्थ") == "वो ऐसा अर्थ"
    result = parse("आज शर्मा ji के यहाँ काम किया five hundred rate", today=TODAY)
    assert result.flags and not result.ops[0]["rate_inr"]


def test_combining_mark_spelling_does_not_create_false_employer():
    assert resolve_employer("क़ादिर", candidates("क़ादिर")).status == "exact"
    result = parse("आज श्री राम प्रसाद शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी", today=TODAY)
    assert result.spoken_employer == "श्री राम प्रसाद शर्मा जी"
