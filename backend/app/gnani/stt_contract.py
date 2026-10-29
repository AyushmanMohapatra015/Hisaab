"""Pure version-aware Gnani STT request builder and response provenance validator."""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass

from .errors import SpeechError

DEFAULT_STT_MODEL = "prisma-v2.5"
EXPERIMENTAL_STT_MODEL = "prisma-v3.0"
ALLOWED_STT_MODELS = frozenset({DEFAULT_STT_MODEL, EXPERIMENTAL_STT_MODEL})
ALLOWED_STT_FORMATS = frozenset({"verbatim", "transcribe"})
ALLOWED_V25_BOOST_SCORES = frozenset({0.0, 0.5, 1.0, 1.5, 2.0})

MAX_METADATA_CHARS = 64
MAX_TOPIC_CHARS = 1600
MAX_PREVIOUS_TEXT_CHARS = 600
MAX_SPEAKER_NAMES = 4


@dataclass(frozen=True)
class STTContext:
    employers: tuple[str, ...] = ()
    topic: str = ""
    speaker_names: tuple[str, ...] = ()
    previous_text: str = ""


def validate_stt_model(model: object) -> str:
    if type(model) is not str:
        raise ValueError("Unsupported STT_MODEL; allowed: prisma-v2.5, prisma-v3.0")
    cleaned = model.strip()
    if cleaned not in ALLOWED_STT_MODELS:
        raise ValueError("Unsupported STT_MODEL; allowed: prisma-v2.5, prisma-v3.0")
    return cleaned


def validate_stt_language(language: object) -> str:
    if type(language) is not str:
        raise ValueError("Unsupported STT_LANGUAGE")
    cleaned = language.strip()
    if not cleaned or "," in cleaned or cleaned.lower() == "indic-auto":
        raise ValueError("Automatic or multi-language STT detection is not enabled without parser evidence")
    if cleaned != "hi-IN":
        raise ValueError("Unsupported STT_LANGUAGE; Hisaab parser requires explicit hi-IN")
    return cleaned


def _is_valid_token(word: str) -> bool:
    return bool(word) and all(unicodedata.category(c)[0] in {"L", "M"} for c in word)


def extract_v25_bias_words(employers: tuple[str, ...]) -> list[str]:
    return list(dict.fromkeys(word for name in employers for word in name.split() if _is_valid_token(word)))[
        :100
    ]


def extract_v30_keyterms(employers: tuple[str, ...]) -> list[str]:
    terms: list[str] = []
    for raw_name in employers:
        if type(raw_name) is not str:
            continue
        words = [w for w in raw_name.split() if _is_valid_token(w)]
        if not words:
            continue
        phrase = " ".join(words)
        if len(words) <= 4 and phrase not in terms:
            terms.append(phrase)
        for word in words:
            if word not in terms:
                terms.append(word)
    return terms[:200]


def build_stt_form_data(
    *,
    model: str = DEFAULT_STT_MODEL,
    language_code: str = "hi-IN",
    mode: str = "verbatim",
    boost_score: float | None = 1.0,
    boost_score_explicit: bool = False,
    employers: tuple[str, ...] = (),
    topic: str = "",
    speaker_names: tuple[str, ...] = (),
    previous_text: str = "",
) -> dict[str, str]:
    validated_model = validate_stt_model(model)
    validated_lang = validate_stt_language(language_code)

    if type(mode) is not str or mode not in ALLOWED_STT_FORMATS:
        raise ValueError("Unsupported STT format")

    clean_topic = topic.strip() if type(topic) is str else ""
    if type(topic) is not str or len(clean_topic) > MAX_TOPIC_CHARS:
        raise ValueError("Invalid STT topic")

    clean_prev = previous_text.strip() if type(previous_text) is str else ""
    if type(previous_text) is not str or len(clean_prev) > MAX_PREVIOUS_TEXT_CHARS:
        raise ValueError("Invalid STT previous_text")

    if type(speaker_names) not in {tuple, list} or len(speaker_names) > MAX_SPEAKER_NAMES:
        raise ValueError("Invalid STT speaker_names")
    cleaned_speakers: list[str] = []
    for spk in speaker_names:
        if type(spk) is not str or not spk.strip() or len(spk.strip()) > MAX_METADATA_CHARS:
            raise ValueError("Invalid STT speaker_names entry")
        cleaned_speakers.append(spk.strip())

    if validated_model == DEFAULT_STT_MODEL:
        if clean_topic or cleaned_speakers or clean_prev:
            raise ValueError(
                "Prisma v2.5 does not support v3.0 context fields (topic, speaker_names, previous_text)"
            )
        if (
            boost_score is None
            or isinstance(boost_score, bool)
            or boost_score not in ALLOWED_V25_BOOST_SCORES
        ):
            raise ValueError("Unsupported STT_BOOST_SCORE")
        data: dict[str, str] = {
            "language_code": validated_lang,
            "format": mode,
            "itn_native_numerals": "false",
        }
        words = extract_v25_bias_words(employers)
        if mode == "verbatim" and words and boost_score:
            data["bias_list"] = json.dumps(words, ensure_ascii=False)
            score_str = str(
                int(boost_score)
                if float(boost_score).is_integer() and boost_score in {0, 1, 2} and type(boost_score) is int
                else boost_score
            )
            data["bias_score"] = score_str
        return data

    # prisma-v3.0
    if boost_score_explicit:
        raise ValueError("Prisma v3.0 ignores bias_score; do not configure STT_BOOST_SCORE with prisma-v3.0")
    if mode != "verbatim":
        raise ValueError("Prisma v3.0 requires explicit verbatim format for Hisaab numeric parsing")

    data = {
        "model": EXPERIMENTAL_STT_MODEL,
        "language_code": validated_lang,
        "format": "verbatim",
    }
    keyterms = extract_v30_keyterms(employers)
    if keyterms:
        data["keyterms"] = json.dumps(keyterms, ensure_ascii=False)
    if clean_topic:
        data["topic"] = clean_topic
    if cleaned_speakers:
        data["speaker_names"] = json.dumps(cleaned_speakers, ensure_ascii=False)
    if clean_prev:
        data["previous_text"] = clean_prev
    return data


def _sanitize_meta_token(value: object, *, max_len: int = MAX_METADATA_CHARS) -> str:
    if type(value) is not str:
        raise ValueError("invalid_meta_token")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > max_len or any(ord(c) < 32 or ord(c) == 127 for c in cleaned):
        raise ValueError("invalid_meta_token")
    return cleaned


def resolve_response_provenance(
    payload: object,
    *,
    requested_model: str,
) -> tuple[str, str, str | None, str, str | None]:
    """Validate response text, request identity, model provenance and detected language."""
    validated_req = validate_stt_model(requested_model)
    if not isinstance(payload, dict):
        raise SpeechError("invalid_stt_response")
    if payload.get("success") is not True or type(payload.get("transcript")) is not str:
        raise SpeechError("invalid_stt_response")

    raw_req_id = payload.get("request_id", "")
    if raw_req_id is None or raw_req_id == "":
        request_id = ""
    elif type(raw_req_id) is str:
        request_id = raw_req_id.strip()[:MAX_METADATA_CHARS]
        if any(ord(c) < 32 or ord(c) == 127 for c in request_id):
            raise SpeechError("invalid_stt_response")
    else:
        raise SpeechError("invalid_stt_response")

    detected_lang: str | None = None
    if "detected_language_code" in payload and payload["detected_language_code"] is not None:
        try:
            detected_lang = _sanitize_meta_token(payload["detected_language_code"], max_len=32)
        except ValueError as exc:
            raise SpeechError("invalid_stt_response") from exc

    raw_model = payload.get("model")
    if raw_model is None:
        return payload["transcript"], request_id, None, "unknown_response_model", detected_lang

    try:
        observed_model = _sanitize_meta_token(raw_model, max_len=MAX_METADATA_CHARS)
    except ValueError as exc:
        raise SpeechError("stt_model_mismatch") from exc

    if observed_model != validated_req:
        raise SpeechError("stt_model_mismatch")

    return payload["transcript"], request_id, observed_model, "verified_match", detected_lang
