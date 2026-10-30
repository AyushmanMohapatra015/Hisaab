"""Reconstruct supported numeric proposals from stored STT, not parse metadata."""

from collections.abc import Mapping
from datetime import datetime
from zoneinfo import ZoneInfo

from .parse import ParseResult, fill_field, fill_keypad_field, parse


def source_time(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("invalid_source_timestamp") from None
    if result.tzinfo is None:
        raise ValueError("invalid_source_timestamp")
    return result.astimezone(ZoneInfo("Asia/Kolkata"))


def replay_grounded_parse(
    recordings,
    known_employers,
    *,
    clarification_steps=None,
) -> ParseResult:
    if not recordings:
        raise ValueError("missing_speech_sources")
    first = recordings[0]
    anchor = source_time(first["created_at"]).date()
    for recording in recordings:
        if not isinstance(recording["stt_verbatim"], str) or not recording["stt_verbatim"].strip():
            raise ValueError("missing_source_transcript")
    result = parse(first["stt_verbatim"], employers=known_employers, today=anchor)
    if clarification_steps is None:
        for recording in recordings[1:]:
            if result.intent != "ADD_ENTRIES" or result.flags or not result.missing:
                raise ValueError("invalid_clarification_sources")
            result = fill_field(
                result, result.missing[0], recording["stt_verbatim"], employers=known_employers
            )
    else:
        if type(clarification_steps) is not list or any(
            type(step) is not dict for step in clarification_steps
        ):
            raise ValueError("invalid_clarification_sources")
        if len(recordings) - 1 != sum(1 for step in clarification_steps if step.get("kind") == "speech"):
            raise ValueError("invalid_clarification_sources")
        for expected_idx, step in enumerate(clarification_steps):
            if type(step.get("step_index")) is not int or step["step_index"] != expected_idx:
                raise ValueError("invalid_clarification_sources")
            if result.intent != "ADD_ENTRIES" or result.flags or not result.missing:
                raise ValueError("invalid_clarification_sources")
            current_field = result.missing[0]
            kind = step.get("kind")
            if kind == "speech":
                rec = step.get("recording")
                if (
                    not isinstance(rec, Mapping)
                    or not isinstance(rec.get("stt_verbatim"), str)
                    or not rec["stt_verbatim"].strip()
                ):
                    raise ValueError("missing_source_transcript")
                result = fill_field(result, current_field, rec["stt_verbatim"], employers=known_employers)
            elif kind == "keypad":
                if step.get("field") != current_field:
                    raise ValueError("invalid_clarification_sources")
                value_inr = step.get("value_inr")
                if type(value_inr) is not int:
                    raise ValueError("invalid_clarification_sources")
                result = fill_keypad_field(result, current_field, str(value_inr))
            else:
                raise ValueError("invalid_clarification_sources")
    if result.intent != "ADD_ENTRIES" or result.flags or result.missing:
        raise ValueError("ungrounded_operations")
    return result


def validate_grounded_operations(ops, recordings, known_employers, *, clarification_steps=None):
    result = replay_grounded_parse(
        recordings,
        known_employers,
        clarification_steps=clarification_steps,
    )

    # Kind/order/date are part of numeric meaning. Employer identity is handled
    # separately; never use a proof dictionary or a numeric value elsewhere in
    # the conversation as permission to substitute one financial field for another.
    expected = [{key: value for key, value in op.items() if key != "employer"} for op in result.ops]
    proposed = [{key: value for key, value in op.items() if key != "employer"} for op in ops]
    if proposed != expected:
        raise ValueError("ungrounded_operations")
    return result
