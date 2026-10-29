"""Validate labelled evaluation inputs before any provider work begins."""

import json
from datetime import date
from pathlib import Path

from app.audio.convert import validate_wav
from app.ledger.validation import validate_operations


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
            employers = item.get("employers", [])
            if type(employers) is not list or any(
                type(name) is not str or not name.strip() for name in employers
            ):
                raise ValueError("invalid_employers")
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
