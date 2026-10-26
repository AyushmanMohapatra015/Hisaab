import re
from decimal import Decimal

from .normalize import normalize

SMALL = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह "
    "अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस "
    "इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस "
    "तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन "
    "चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ "
    "सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर "
    "उनासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सतासी अट्ठासी नवासी नब्बे "
    "इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()
VALUES = {normalize(word): Decimal(i) for i, word in enumerate(SMALL)}
VALUES.update(
    {
        normalize(k): Decimal(v)
        for k, v in {"जीरो": 0, "पन्द्रह": 15, "छः": 6, "छे": 6, "अट्ठाइस": 28, "इकत्तीस": 31, "चौंसठ": 64}.items()
    }
)
MULTIPLIERS = {"सौ": Decimal(100), "हजार": Decimal(1000), "लाख": Decimal(100000), "करोड": Decimal(10000000)}
FRACTIONS = {"आधा": Decimal("0.5"), "आधे": Decimal("0.5"), "डेढ": Decimal("1.5"), "ढाई": Decimal("2.5")}
MODIFIERS = {"सवा": Decimal("0.25"), "साढे": Decimal("0.5"), "पौने": Decimal("-0.25")}
NUMBER_TOKENS = set(VALUES) | set(MULTIPLIERS) | set(FRACTIONS) | set(MODIFIERS)


class AmbiguousNumber(ValueError):
    pass


def _base(tokens: list[str], implicit: bool = False) -> Decimal:
    if not tokens:
        if implicit:
            return Decimal(1)
        raise ValueError("missing number")
    if tokens[0] in MODIFIERS:
        adjustment = MODIFIERS[tokens[0]]
        base = _base(tokens[1:], implicit=tokens[0] == "सवा")
        if base != base.to_integral_value() or base < 1:
            raise ValueError("invalid fraction")
        return base + adjustment
    if len(tokens) != 1:
        raise AmbiguousNumber("multiple numbers without a multiplier")
    token = tokens[0]
    if token in FRACTIONS:
        return FRACTIONS[token]
    if token in VALUES:
        return VALUES[token]
    if re.fullmatch(r"\d+(?:\.\d+)?", token):
        return Decimal(token)
    if re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})", token):
        return Decimal(token.replace(",", ""))
    raise ValueError("unrecognized number")


def _parse(tokens: list[str]) -> Decimal:
    positions = [(MULTIPLIERS[t], i) for i, t in enumerate(tokens) if t in MULTIPLIERS]
    if not positions:
        return _base(tokens)
    scale, index = max(positions)
    if sum(1 for t in tokens if MULTIPLIERS.get(t) == scale) > 1:
        raise AmbiguousNumber("repeated multiplier")
    left = _parse(tokens[:index]) if index else Decimal(1)
    right = _parse(tokens[index + 1 :]) if index + 1 < len(tokens) else Decimal(0)
    if left <= 0 or right >= scale or right < 0:
        raise AmbiguousNumber("invalid number grouping")
    return left * scale + right


def parse_number(text: str) -> Decimal:
    text = normalize(text)
    if any(marker in text for marker in ("-", "–", "—", " या ", "/")):
        raise AmbiguousNumber("range or negative amount")
    tokens = text.split()
    if tokens and tokens[-1] in {"दिन", "रुपये"}:
        tokens.pop()
    if not tokens:
        raise ValueError("empty number")
    result = _parse(tokens)
    if not result.is_finite() or result < 0 or result > 999999999:
        raise ValueError("number out of supported bounds")
    return result
