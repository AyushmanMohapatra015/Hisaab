import re
import unicodedata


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
    }
    for source, target in replacements.items():
        text = re.sub(rf"(?<!\w){re.escape(source)}(?!\w)", target, text)
    return re.sub(r"\s+", " ", text).strip()
