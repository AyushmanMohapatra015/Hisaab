import re
from datetime import date, timedelta
from decimal import Decimal

from pydantic import BaseModel, Field

from .normalize import normalize
from .numbers_hi import NUMBER_TOKENS, parse_number


class ParseResult(BaseModel):
    intent: str = "UNKNOWN"
    ops: list[dict] = Field(default_factory=list)
    query: str | None = None
    missing: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    source: str = "rules"


def negated(text: str) -> bool:
    return bool(re.search(r"(?:^|\s)(?:नहीं|नही|ना|मत|not|no|nahi|nahin)(?=\s|[।,!?]|$)", text))


def numbers_in(text):
    # Apply this before token extraction: dropping a range token can leave a valid
    # multiplier behind (दो-तीन सौ used to become सौ -> 100 during clarification).
    if re.search(r"[-–—−/]|(?:^|\s)(?:या|लगभग|करीब)(?=\s|[।,!?]|$)", text):
        raise ValueError("ambiguous_number")
    tokens = list(re.finditer(r"\S+", text))
    runs, current = [], []
    unsupported = set(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty "
        "ninety hundred thousand lakh crore nan inf infinity ek do teen char chaar panch paanch "
        "chhe saat aath nau das sau hazar hazaar minus माइनस ऋणात्मक approximately approx तकरीबन".split()
    )
    for token in tokens:
        word = token.group().strip(",।?!₹")
        recognized = word in NUMBER_TOKENS or bool(re.fullmatch(r"[\d,]+(?:\.\d+)?", word))
        if word in unsupported or (any(character.isdecimal() for character in word) and not recognized):
            raise ValueError("unsupported_number_fragment")
        if recognized:
            current.append((word, token.start(), token.end()))
        else:
            if current:
                runs.append(current)
                current = []
    if current:
        runs.append(current)
    return [(parse_number(" ".join(w[0] for w in run)), run[0][1], run[-1][2]) for run in runs]


def _employer(text, known):
    found = [name for name in known if normalize(name) in text]
    pattern = r"([\u0900-\u097fA-Za-z]+(?:\s+जी)?)\s+(?:के यहाँ|के यहां|की साइट|ठेकेदार|के साथ|से)"
    found += [m.group(1) for m in re.finditer(pattern, text)]
    found = list(dict.fromkeys(found))
    # A known spelling takes precedence over the same normalized extracted name.
    unique = {normalize(name): name for name in found}
    if len(unique) > 1:
        return None, ["multiple_employers"]
    return next(iter(unique.values()), known[0] if len(known) == 1 else None), []


def parse(transcript: str, employers=(), today: date | None = None) -> ParseResult:
    from app.ledger.service import now

    today = today or now().date()
    text = normalize(transcript)
    if text in {"हाँ", "हां", "जी", "सही", "सही है", "ठीक है", "बिल्कुल"}:
        return ParseResult(intent="CONFIRM_YES")
    if text in {"नहीं", "ना", "रुको", "फिर से"}:
        return ParseResult(intent="CONFIRM_NO")
    if any(cue in text for cue in ("हटाओ", "मिटा दो", "कैंसिल", "आखिरी वाला", "गलत")):
        return ParseResult(intent="UNDO_LAST")
    if len(text.split()) < 2:
        return ParseResult()
    if any(cue in text for cue in ("सबका हिसाब", "सभी का हिसाब")):
        return ParseResult(intent="QUERY_ALL")
    employer, flags = _employer(text, employers)
    if any(cue in text for cue in ("कितना बाकी", "कितना देना", "बाकी कितना", "हिसाब बताओ")):
        return ParseResult(
            intent="QUERY_BALANCE", query=employer, missing=[] if employer else ["employer"], flags=flags
        )
    if any(cue in text for cue in ("घंटे", "घंटा", "hours")):
        return ParseResult(flags=["hours_unsupported"])
    work = any(cue in text for cue in ("काम किया", "काम पर गया", "काम हुआ", "गया था", "दिहाडी", "मजदूरी"))
    advance = any(cue in text for cue in ("एडवांस", "पेशगी"))
    paid = advance or any(cue in text for cue in ("मिले", "मिला", "दिए", "दिया", "पेमेंट"))
    if not work and not paid:
        return ParseResult()
    if negated(text):
        # Conservative until clause-level negation is supported: ask again rather
        # than saving a receipt or work statement whose meaning was reversed.
        return ParseResult(flags=["negated_statement"])
    result = ParseResult(intent="ADD_ENTRIES", flags=flags)
    if re.search(r"(?:[\d\u0900-\u097f]+)[-–—](?:[\d\u0900-\u097f]+)", text):
        result.flags.append("ambiguous_number")
    if "कल करूँ" in text or "कल करू" in text or "कल काम करू" in text or "कल जाएगा" in text:
        result.flags.append("future_date")
    when = today
    if "परसों" in text:
        when -= timedelta(days=2)
    elif re.search(r"(?:^|\s)कल(?:\s|$)", text):
        when -= timedelta(days=1)
    weekdays = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
    for index, name in enumerate(weekdays):
        if name in text:
            when = today - timedelta(days=(today.weekday() - index) % 7)
    try:
        values = numbers_in(text)
    except ValueError:
        values = []
        result.flags.append("ambiguous_number")
    days = 1.0 if "आज" in text and work else None
    explicit_days = 0
    rate, amount = None, None
    cues = {
        "rate": list(re.finditer(r"दिहाडी|मजदूरी|रेट|रोज का|के हिसाब से", text)),
        "amount": list(re.finditer(r"मिले|मिला|दिए|दिया|पेमेंट|एडवांस|पेशगी", text)),
    }
    for value, start, end in values:
        if re.match(r"\s*दिन(?=\s|[।,!?]|$)", text[end:]):
            explicit_days += 1
            if explicit_days > 1:
                result.flags.append("ambiguous_days")
            days = float(value)
            continue
        scores = [
            (min(abs(cue.start() - end), abs(start - cue.end())), field)
            for field, matches in cues.items()
            for cue in matches
        ]
        field = min(scores)[1] if scores else ("rate" if work and not paid else "amount")
        if value != value.to_integral_value():
            result.flags.append("fractional_rupees")
            continue
        if field == "rate":
            if rate is not None:
                result.flags.append("ambiguous_rate")
            rate = int(value)
        else:
            if amount is not None:
                result.flags.append("ambiguous_amount")
            amount = int(value)
    if work:
        result.ops.append(
            dict(kind="WORK", employer=employer, date=when.isoformat(), days=days, rate_inr=rate)
        )
    if paid:
        result.ops.append(
            dict(
                kind="ADVANCE" if advance else "PAYMENT",
                employer=employer,
                date=when.isoformat(),
                amount_inr=amount,
            )
        )
    result.missing = missing_fields(result.ops)
    return result


def missing_fields(ops):
    missing = []
    if any(not op.get("employer") for op in ops):
        missing.append("employer")
    if any(op["kind"] != "WORK" and op.get("amount_inr") is None for op in ops):
        missing.append("amount")
    if any(op["kind"] == "WORK" and op.get("days") is None for op in ops):
        missing.append("days")
    if any(op["kind"] == "WORK" and op.get("rate_inr") is None for op in ops):
        missing.append("rate")
    return missing


def query_employer_name(answer: str, employers) -> str:
    """Resolve only a complete worker-owned name; never infer a new employer."""
    text = normalize(answer).strip(" \t\n,।?!.\"'")
    names = [(name, normalize(name)) for name in employers]
    candidates = [text]
    without_suffix = re.sub(r"\s+(?:के यहाँ|के यहां|की साइट|के साथ|से|का|की|के)$", "", text)
    if without_suffix != text:
        candidates.append(without_suffix)
    # Exact names take priority over the optional honorific spelling.
    for candidate in candidates:
        matches = [name for name, norm in names if norm == candidate]
        if matches:
            if len(matches) == 1:
                return matches[0]
            raise ValueError("ambiguous_employer")
    matches = [
        name
        for name, norm in names
        if any(re.sub(r"\s+जी$", "", norm) == re.sub(r"\s+जी$", "", candidate) for candidate in candidates)
    ]
    if len(matches) != 1:
        raise ValueError("unknown_or_ambiguous_employer")
    return matches[0]


def fill_field(result: ParseResult, field: str, answer: str, employers=()) -> ParseResult:
    if negated(normalize(answer)):
        raise ValueError("negated_clarification")
    result = result.model_copy(deep=True)
    if result.intent == "QUERY_BALANCE":
        if field != "employer":
            raise ValueError("invalid_query_field")
        result.query = query_employer_name(answer, employers)
        result.missing = []
        result.flags = [flag for flag in result.flags if flag != "multiple_employers"]
        return result
    if field == "employer":
        text = normalize(answer)
        # Accept a short name only; a new full sentence must not mutate the pending intent.
        if (
            not 1 <= len(text.split()) <= 3
            or re.search(r"\d", text)
            or any(word in NUMBER_TOKENS for word in text.split())
            or parse(answer).intent != "UNKNOWN"
        ):
            raise ValueError("invalid_employer")
        for op in result.ops:
            op["employer"] = text
    else:
        values = numbers_in(normalize(answer))
        if len(values) != 1:
            raise ValueError("one_number_required")
        value: Decimal = values[0][0]
        if field != "days" and value != value.to_integral_value():
            raise ValueError("integer_rupees_required")
        for op in result.ops:
            if field in {"rate", "days"} and op["kind"] == "WORK":
                op["rate_inr" if field == "rate" else "days"] = (
                    int(value) if field == "rate" else float(value)
                )
            elif field == "amount" and op["kind"] != "WORK":
                op["amount_inr"] = int(value)
    result.missing = missing_fields(result.ops)
    return result
