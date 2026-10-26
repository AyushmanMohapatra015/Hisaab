from decimal import Decimal

from .numbers_hi import SMALL


def to_words(value: int | float | Decimal) -> str:
    number = Decimal(str(value))
    if number < 0:
        return "ऋण " + to_words(-number)
    fractions = {Decimal("0.5"): "आधा", Decimal("1.5"): "डेढ़", Decimal("2.5"): "ढाई"}
    if number in fractions:
        return fractions[number]
    if number != number.to_integral_value():
        integer = int(number)
        if number - integer == Decimal("0.5"):
            return "साढ़े " + to_words(integer)
        raise ValueError("Only half-day fractions are supported")
    n = int(number)
    if n >= 1000000000:
        raise ValueError("number too large")
    if n < 100:
        return SMALL[n]
    for scale, word in [(10000000, "करोड़"), (100000, "लाख"), (1000, "हज़ार"), (100, "सौ")]:
        if n >= scale:
            prefix = to_words(n // scale) + " " + word
            return prefix + (" " + to_words(n % scale) if n % scale else "")
    raise AssertionError("unreachable")
