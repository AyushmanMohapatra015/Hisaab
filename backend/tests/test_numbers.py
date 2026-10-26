from decimal import Decimal

import pytest

from app.nlu.numbers_hi import AmbiguousNumber, parse_number
from app.nlu.words_hi import to_words


@pytest.mark.parametrize(
    ("spoken", "value"),
    [
        ("सौ", 100),
        ("पाँच सौ", 500),
        ("दो सौ पचास", 250),
        ("सवा सौ", 125),
        ("डेढ़ सौ", 150),
        ("ढाई सौ", 250),
        ("पौने दो सौ", 175),
        ("सवा दो सौ", 225),
        ("पौने तीन सौ", 275),
        ("साढ़े तीन सौ", 350),
        ("सवा पाँच सौ", 525),
        ("पौने पाँच सौ", 475),
        ("साढ़े सात सौ", 750),
        ("बारह सौ", 1200),
        ("अठारह सौ", 1800),
        ("एक हज़ार", 1000),
        ("डेढ़ हज़ार", 1500),
        ("ढाई हज़ार", 2500),
        ("साढ़े तीन हज़ार", 3500),
        ("दो हज़ार पाँच सौ", 2500),
        ("तीन हज़ार दो सौ पचास", 3250),
        ("पच्चीस", 25),
        ("पचहत्तर", 75),
        ("निन्यानवे", 99),
        ("एक लाख", 100000),
        ("सवा लाख", 125000),
        ("डेढ़ लाख", 150000),
        ("500", 500),
        ("५००", 500),
        ("1,00,000", 100000),
        ("आधा दिन", Decimal("0.5")),
        ("डेढ़ दिन", Decimal("1.5")),
        ("डेढ हजार", 1500),
        ("अढ़ाई सौ", 250),
    ],
)
def test_appendix_b(spoken, value):
    assert parse_number(spoken) == value


@pytest.mark.parametrize("spoken", ["दो-तीन सौ", "दो तीन सौ", "500 600", "पाँच या छह सौ"])
def test_ambiguous_ranges_are_not_guessed(spoken):
    with pytest.raises(AmbiguousNumber):
        parse_number(spoken)


def test_round_trip_all_100000_amounts():
    for amount in range(100000):
        assert parse_number(to_words(amount)) == amount


@pytest.mark.parametrize("spoken", ["", "कुछ पैसे", "पाँच बिल्ली", "-500", "1,2,3", "nan"])
def test_invalid_number_is_rejected(spoken):
    with pytest.raises(ValueError):
        parse_number(spoken)
