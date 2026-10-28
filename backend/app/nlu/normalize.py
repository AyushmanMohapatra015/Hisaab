import re
import unicodedata

_TOKEN_LEFT = r"(?<![\w\u0900-\u097f])"
_TOKEN_RIGHT = r"(?![\w\u0900-\u097f])"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    # NFD decomposes nukta forms consistently (precomposed ड़ and ड + nukta).
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFD", text).replace("़", ""))
    replacements = {
        "पांच": "पाँच",
        "हज़ार": "हजार",
        "अढाई": "ढाई",
        "दिहाडि": "दिहाडी",
        "दिहाड़ी": "दिहाडी",
        "रुपए": "रुपये",
        "रूपये": "रुपये",
        "रुपया": "रुपये",
        "site": "साइट",
        "advance": "एडवांस",
        "payment": "पेमेंट",
        "rate": "रेट",
        "dihadi": "दिहाडी",
        "majduri": "मजदूरी",
        "rupaye": "रुपये",
        "rupees": "रुपये",
        "thekedar": "ठेकेदार",
        "hisaab": "हिसाब",
        "hisab": "हिसाब",
        "baaki": "बाकी",
        "baki": "बाकी",
        "cancel": "कैंसिल",
        "ji": "जी",
    }
    for source, target in replacements.items():
        text = re.sub(rf"{_TOKEN_LEFT}{re.escape(source)}{_TOKEN_RIGHT}", target, text)
    return re.sub(r"\s+", " ", text).strip()
