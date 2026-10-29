"""Validate labelled evaluation inputs before any provider work begins."""

import json
from datetime import date
from pathlib import Path

from app.audio.convert import validate_wav
from app.config import Settings
from app.gnani.stt_contract import (
    DEFAULT_STT_MODEL,
    MAX_METADATA_CHARS,
    MAX_PREVIOUS_TEXT_CHARS,
    MAX_SPEAKER_NAMES,
    MAX_TOPIC_CHARS,
    build_stt_form_data,
    validate_stt_model,
)
from app.ledger.validation import validate_operations

ALLOWED_SPEECH_TYPES = frozenset({"worker", "scripted"})


def _validate_bounded_token(value: object, field_name: str, *, max_len: int = MAX_METADATA_CHARS) -> str:
    if type(value) is not str:
        raise ValueError(f"invalid_{field_name}")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > max_len or any(ord(c) < 32 or ord(c) == 127 for c in cleaned):
        raise ValueError(f"invalid_{field_name}")
    return cleaned


def validate_corpus_item_context(item: dict) -> dict:
    """Validate STT context and optional anonymous corpus metadata before any tuple conversion."""
    if type(item) is not dict:
        raise ValueError("invalid_label_object")

    employers = item.get("employers", [])
    if type(employers) is not list or any(
        type(name) is not str or not name.strip() or len(name.strip()) > MAX_METADATA_CHARS
        for name in employers
    ):
        raise ValueError("invalid_employers")

    topic = item.get("topic", "")
    if type(topic) is not str or len(topic.strip()) > MAX_TOPIC_CHARS:
        raise ValueError("invalid_topic")

    previous_text = item.get("previous_text", "")
    if type(previous_text) is not str or len(previous_text.strip()) > MAX_PREVIOUS_TEXT_CHARS:
        raise ValueError("invalid_previous_text")

    speaker_names = item.get("speaker_names", [])
    if type(speaker_names) is not list or len(speaker_names) > MAX_SPEAKER_NAMES:
        raise ValueError("invalid_speaker_names")
    for spk in speaker_names:
        _validate_bounded_token(spk, "speaker_names", max_len=MAX_METADATA_CHARS)

    speaker_id = item.get("speaker_id")
    if speaker_id is not None:
        speaker_id = _validate_bounded_token(speaker_id, "speaker_id", max_len=32)

    device_label = item.get("device_label")
    if device_label is not None:
        device_label = _validate_bounded_token(device_label, "device_label", max_len=32)

    speech_type = item.get("speech_type")
    if speech_type is not None:
        if type(speech_type) is not str or speech_type not in ALLOWED_SPEECH_TYPES:
            raise ValueError("invalid_speech_type")

    consent_recorded = item.get("consent_recorded")
    if consent_recorded is not None and type(consent_recorded) is not bool:
        raise ValueError("invalid_consent_recorded")

    notes = item.get("notes")
    if notes is not None:
        if type(notes) is not str or len(notes) > 280 or any(ord(c) < 32 or ord(c) == 127 for c in notes):
            raise ValueError("invalid_notes")

    return {
        "employers": tuple(name.strip() for name in employers),
        "topic": topic.strip(),
        "previous_text": previous_text.strip(),
        "speaker_names": tuple(spk.strip() for spk in speaker_names),
        "speaker_id": speaker_id,
        "device_label": device_label,
        "speech_type": speech_type,
        "consent_recorded": consent_recorded,
    }


def validate_corpus(directory: Path) -> list[Path]:
    root = directory.resolve()
    labels = sorted(directory.glob("*.json"))
    if not labels:
        raise ValueError("no_corpus_labels")
    if len(labels) > 1000:
        raise ValueError("corpus_label_limit")
    seen = set()
    for label in labels:
        try:
            if label.is_symlink() or not label.resolve().is_relative_to(root) or label.stat().st_size > 65536:
                raise ValueError("unsafe_label")
            item = json.loads(label.read_text(encoding="utf-8"))
            identity = item["id"]
            if type(identity) is not str or not identity.strip() or identity in seen:
                raise ValueError("invalid_or_duplicate_id")
            seen.add(identity)
            reference = date.fromisoformat(item["reference_date"])
            if reference.isoformat() != item["reference_date"]:
                raise ValueError("invalid_reference_date")
            validate_corpus_item_context(item)
            variants = item["variants"]
            if type(variants) is not dict or not variants:
                raise ValueError("missing_variants")
            for name, relative in variants.items():
                if not name or type(relative) is not str or Path(relative).is_absolute():
                    raise ValueError("invalid_variant")
                audio = label.parent / relative
                if audio.is_symlink() or not audio.resolve().is_relative_to(root) or not audio.is_file():
                    raise ValueError("unsafe_or_missing_audio")
                if not 1 <= audio.stat().st_size <= 8 * 1024 * 1024:
                    raise ValueError("audio_size")
                if audio.suffix.lower() == ".wav":
                    validate_wav(audio.read_bytes())
            truth = item["truth"]
            intent = truth["intent"]
            if intent not in {
                "ADD_ENTRIES",
                "QUERY_ALL",
                "QUERY_BALANCE",
                "CONFIRM_YES",
                "CONFIRM_NO",
                "UNDO_LAST",
                "UNKNOWN",
            }:
                raise ValueError("invalid_truth_intent")
            ops = truth["ops"]
            if intent == "ADD_ENTRIES":
                validate_operations(ops, today=reference)
            elif ops != []:
                raise ValueError("unexpected_truth_operations")
        except (ValueError, TypeError, KeyError, OSError) as exc:
            raise ValueError(
                f"Invalid corpus label {label.name}; check schema, dates, audio and financial truth"
            ) from exc
    return labels


def parse_variant_selection(variants_arg: str) -> list[str]:
    if type(variants_arg) is not str or not variants_arg.strip():
        raise ValueError("Invalid variant selection: must be a non-empty comma-separated list")
    parts = [part.strip() for part in variants_arg.split(",")]
    if any(not part for part in parts):
        raise ValueError("Invalid variant selection: empty variant name")
    if len(set(parts)) != len(parts):
        raise ValueError("Invalid variant selection: duplicate variant names are not allowed")
    return parts


def preflight_evaluation_plan(
    corpus_dir: Path,
    variants_arg: str,
    models: tuple[str, ...],
    settings: Settings,
    *,
    cli_topic: str | None = None,
    allow_model_specific_context: bool = False,
) -> tuple[list[Path], list[str], list[dict]]:
    """
    Validate every label, requested variant and model's final request context before any conversion or call.
    Raises ValueError on any invalid label, missing variant, or unsupported model/context combination.
    """
    labels = validate_corpus(corpus_dir)
    selected_variants = parse_variant_selection(variants_arg)
    if not models:
        raise ValueError("At least one STT model is required")
    validated_models = tuple(validate_stt_model(m) for m in models)
    if len(set(validated_models)) != len(validated_models):
        raise ValueError("Duplicate STT models in evaluation plan")

    boost_explicit = "stt_boost_score" in settings.model_fields_set and settings.stt_boost_score is not None
    plan_items: list[dict] = []
    root = corpus_dir.resolve()
    for label_path in labels:
        raw = json.loads(label_path.read_text(encoding="utf-8"))
        ctx = validate_corpus_item_context(raw)
        variants_map = raw["variants"]
        for variant in selected_variants:
            if variant not in variants_map:
                raise ValueError(
                    f"Requested variant {variant!r} is missing in corpus label {label_path.name}"
                )
            source_path = (label_path.parent / variants_map[variant]).resolve()
            if not source_path.is_relative_to(root):
                raise ValueError("Corpus audio must stay inside its directory")
            per_model_requests: dict[str, dict[str, str]] = {}
            for model in validated_models:
                cfg_for_model = settings.model_copy_for_stt(model, topic=cli_topic)
                raw_topic = raw.get("topic")
                effective_topic = (
                    cli_topic
                    if cli_topic is not None
                    else (
                        raw_topic.strip()
                        if type(raw_topic) is str and raw_topic.strip()
                        else cfg_for_model.stt_topic
                    )
                )
                speaker_names = ctx["speaker_names"]
                previous_text = ctx["previous_text"]
                if model == DEFAULT_STT_MODEL and allow_model_specific_context:
                    # Paired comparison only omits v3-only fields on the v2.5 leg when they were not
                    # forced via CLI/label onto v2.5; if label/CLI explicitly set v3-only fields without
                    # model-scoping, fail closed unless allow_model_specific_context is False.
                    pass
                outbound = build_stt_form_data(
                    model=model,
                    language_code=cfg_for_model.stt_language,
                    mode="verbatim",
                    boost_score=(
                        cfg_for_model.effective_v25_boost_score() if model == DEFAULT_STT_MODEL else None
                    ),
                    boost_score_explicit=boost_explicit,
                    employers=ctx["employers"],
                    topic=effective_topic,
                    speaker_names=speaker_names,
                    previous_text=previous_text,
                )
                per_model_requests[model] = outbound
            plan_items.append(
                {
                    "label_path": label_path,
                    "label_name": label_path.name,
                    "item": raw,
                    "context": ctx,
                    "variant": variant,
                    "source_path": source_path,
                    "requests_by_model": per_model_requests,
                }
            )
    if not plan_items:
        raise ValueError("No requested variants found in corpus")
    return labels, selected_variants, plan_items
