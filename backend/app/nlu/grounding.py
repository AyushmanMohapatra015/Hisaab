"""Reconstruct supported numeric proposals from stored STT, not parse metadata."""

from datetime import datetime
from zoneinfo import ZoneInfo

from .parse import fill_field, parse


def source_time(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("invalid_source_timestamp") from None
    if result.tzinfo is None:
        raise ValueError("invalid_source_timestamp")
    return result.astimezone(ZoneInfo("Asia/Kolkata"))


def validate_grounded_operations(ops, recordings, known_employers):
    if not recordings:
        raise ValueError("missing_speech_sources")
    first = recordings[0]
    anchor = source_time(first["created_at"]).date()
    for recording in recordings:
        if not isinstance(recording["stt_verbatim"], str) or not recording["stt_verbatim"].strip():
            raise ValueError("missing_source_transcript")
    result = parse(first["stt_verbatim"], employers=known_employers, today=anchor)
    for recording in recordings[1:]:
        if result.intent != "ADD_ENTRIES" or result.flags or not result.missing:
            raise ValueError("invalid_clarification_sources")
        result = fill_field(result, result.missing[0], recording["stt_verbatim"], employers=known_employers)
    if result.intent != "ADD_ENTRIES" or result.flags or result.missing:
        raise ValueError("ungrounded_operations")

    # Kind/order/date are part of numeric meaning. Employer identity is handled
    # separately; never use a proof dictionary or a numeric value elsewhere in
    # the conversation as permission to substitute one financial field for another.
    expected = [{key: value for key, value in op.items() if key != "employer"} for op in result.ops]
    proposed = [{key: value for key, value in op.items() if key != "employer"} for op in ops]
    if proposed != expected:
        raise ValueError("ungrounded_operations")
