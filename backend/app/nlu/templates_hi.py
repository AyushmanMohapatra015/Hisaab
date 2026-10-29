from .words_hi import to_words

WELCOME = "नमस्ते। माइक दबाइए और अपने काम का हिसाब बोलिए।"
AGAIN = "समझ नहीं आया, फिर से बोलिए।"
FAILED = "थोड़ी देर बाद फिर कोशिश करें।"
AUDIO_EXPIRED = "यह रिकॉर्डिंग अब उपलब्ध नहीं है। कृपया फिर से बोलिए।"
REJECTED = "ठीक है, छोड़ दिया। फिर से बोलिए।"
UNDONE = "हटा दिया।"
EMPTY = "अभी कोई हिसाब नहीं लिखा है।"
SAVED = "लिख लिया।"
SAVED_TOTALS_ON_SCREEN = "लिख लिया। पूरा हिसाब स्क्रीन पर देखें।"
TOTALS_ON_SCREEN = "पूरा हिसाब स्क्रीन पर देखें।"
ASK_BALANCE_EMPLOYER = "किसका हिसाब बताऊँ?"
HOURS = "अभी हिसाब दिनों में लिख सकते हैं। कितने दिन काम किया?"
ASK = {
    "employer": "किसके यहाँ काम किया?",
    "rate": "दिहाड़ी कितनी थी?",
    "amount": "रकम फिर से बोलिए।",
    "days": "कितने दिन काम किया?",
}
REPLACED = "पिछला हिसाब अभी नहीं लिखा। नया हिसाब सुनिए। "
SAFETY = "रकम और दिन ध्यान से सुनिए। पक्का? "
DUPLICATE = "यह पहले ही लिखा है। फिर से जोड़ूँ? "
DUPLICATE_QUESTION = "यह पहले ही लिखा है। फिर से जोड़ूँ?"
UNDO_ASK = "यह एंट्री हटाऊँ? "


def employer_question(status, employer):
    if status == "new_name_question":
        return f"नया मालिक {employer} जोड़ूँ?"
    if status == "candidate_question":
        return f"{employer} ही?"
    raise ValueError("invalid_identity_question")


def plausibility_question(reasons):
    if not reasons:
        raise ValueError("invalid_plausibility_question")
    parts = []
    for reason in reasons:
        code = reason.get("code")
        if code == "rate_out_of_bounds":
            try:
                parts.append(f"{to_words(reason['rate_inr'])} रुपये की दिहाड़ी")
            except ValueError:
                parts.append("इतनी दिहाड़ी")
        elif code == "days_out_of_bounds":
            try:
                parts.append(f"{to_words(reason['days'])} दिन का काम")
            except ValueError:
                parts.append("इतने दिन का काम")
        elif code == "payment_exceeds_limit":
            try:
                parts.append(f"{to_words(reason['amount_inr'])} रुपये की रकम")
            except ValueError:
                parts.append("इतनी बड़ी रकम")
        elif code == "overpayment":
            try:
                parts.append(f"बाकी से ज़्यादा {to_words(reason['receipts_inr'])} रुपये मिले")
            except ValueError:
                parts.append("बाकी से ज़्यादा रकम")
    if not parts:
        raise ValueError("invalid_plausibility_question")
    return " और ".join(parts) + "? पक्का?"


def preview(ops):
    phrases = []
    for op in ops:
        employer = op["employer"]
        if op["kind"] == "WORK":
            phrases.append(
                f"{employer} के यहाँ {to_words(op['days'])} दिन का काम, दिहाड़ी {to_words(op['rate_inr'])} रुपये"
            )
        elif op["kind"] == "ADVANCE":
            phrases.append(f"{employer} से {to_words(op['amount_inr'])} रुपये एडवांस मिला")
        else:
            phrases.append(f"{employer} से {to_words(op['amount_inr'])} रुपये मिले")
    # Spoken dates expose the parser's relative-date interpretation before any save.
    dates = sorted({op["date"] for op in ops})
    months = "जनवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
    from datetime import date

    date_text = []
    for value in dates:
        d = date.fromisoformat(value)
        date_text.append(f"{to_words(d.day)} {months[d.month - 1]} {to_words(d.year)}")
    return "। ".join(phrases) + "। तारीख " + ", ".join(date_text) + "। सही है?"


def balance(employers):
    if not employers:
        return EMPTY
    return " ".join(
        f"{e['name']} के यहाँ {to_words(e['days_total'])} दिन का काम, "
        f"कुल कमाई {to_words(e['earned'])} रुपये, मिले {to_words(e['received'])} रुपये, "
        f"बाकी {to_words(e['balance_inr'])} रुपये।"
        for e in employers
    )
