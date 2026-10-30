"""Shape validation for ordered sources, separate from financial/hash payloads."""

import hashlib
import json

from app.nlu.parse import MAX_KEYPAD_RUPEES

STAGE_CONFIRMATION_ORDER = {
    "CLARIFICATION": 0,
    "IDENTITY_CONFIRMATION": 1,
    "PLAUSIBILITY_CONFIRMATION": 2,
    "DUPLICATE_CONFIRMATION": 3,
}

KEYPAD_ALLOWED_FIELDS = ("rate", "amount")


def source(utterance_id, audio_sha256, role="STATEMENT"):
    return dict(utterance_id=utterance_id, audio_sha256=audio_sha256, role=role)


def clarification_source(utterance_id, audio_sha256, step_index: int):
    if type(step_index) is not int or step_index < 0:
        raise ValueError("invalid_clarification_step")
    return dict(
        utterance_id=utterance_id,
        audio_sha256=audio_sha256,
        role="CLARIFICATION",
        step_index=step_index,
    )


def keypad_record_digest(
    *,
    worker_id: str,
    utterance_id: str,
    revision: str,
    step_index: int,
    field: str,
    value_inr: int,
) -> str:
    canonical = json.dumps(
        dict(
            worker_id=worker_id,
            utterance_id=utterance_id,
            revision=revision,
            step_index=step_index,
            field=field,
            value_inr=value_inr,
        ),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def keypad_source(
    keypad_id: str,
    *,
    utterance_id: str,
    revision: str,
    step_index: int,
    field: str,
    value_inr: int,
    record_sha256: str,
) -> dict:
    return dict(
        keypad_id=keypad_id,
        utterance_id=utterance_id,
        revision=revision,
        step_index=step_index,
        field=field,
        value_inr=value_inr,
        record_sha256=record_sha256,
    )


def pending_sources(utterance_id, audio_sha256, sources=None):
    if sources is None:
        sources = [source(utterance_id, audio_sha256)] if utterance_id is not None else []
    if type(sources) is not list:
        raise ValueError("invalid_sources")
    seen = set()
    result = []
    max_stage_order = 0
    last_clarification_step = -1
    for index, item in enumerate(sources):
        if type(item) is not dict:
            raise ValueError("invalid_sources")
        keys = set(item)
        has_step = "step_index" in keys
        expected_keys = {"utterance_id", "audio_sha256", "role"} | ({"step_index"} if has_step else set())
        if (
            keys != expected_keys
            or type(item["utterance_id"]) is not str
            or not item["utterance_id"]
            or type(item["audio_sha256"]) is not str
            or type(item["role"]) is not str
            or (index == 0 and (item["role"] != "STATEMENT" or has_step))
            or (index > 0 and item["role"] not in STAGE_CONFIRMATION_ORDER)
            or (has_step and item["role"] != "CLARIFICATION")
            or item["utterance_id"] in seen
        ):
            raise ValueError("invalid_sources")
        if index > 0:
            role_order = STAGE_CONFIRMATION_ORDER[item["role"]]
            if role_order < max_stage_order or (role_order > 0 and role_order == max_stage_order):
                raise ValueError("invalid_sources")
            max_stage_order = role_order
            if has_step:
                step_idx = item["step_index"]
                if type(step_idx) is not int or step_idx < 0 or step_idx <= last_clarification_step:
                    raise ValueError("invalid_sources")
                last_clarification_step = step_idx
        seen.add(item["utterance_id"])
        result.append(dict(item))
    if utterance_id is None:
        if result:
            raise ValueError("unexpected_primary_source")
    elif not result or result[0] != source(utterance_id, audio_sha256):
        raise ValueError("primary_source_mismatch")
    return result


def pending_keypad_inputs(utterance_id, keypad_items=None):
    if keypad_items is None:
        return []
    if type(keypad_items) is not list:
        raise ValueError("invalid_keypad_sources")
    if utterance_id is None and keypad_items:
        raise ValueError("unexpected_keypad_sources")
    seen_ids = set()
    seen_revisions = set()
    seen_steps = set()
    result = []
    last_step = -1
    for item in keypad_items:
        if (
            type(item) is not dict
            or set(item)
            != {
                "keypad_id",
                "utterance_id",
                "revision",
                "step_index",
                "field",
                "value_inr",
                "record_sha256",
            }
            or type(item["keypad_id"]) is not str
            or not item["keypad_id"]
            or item["keypad_id"] != item["keypad_id"].strip()
            or type(item["utterance_id"]) is not str
            or item["utterance_id"] != utterance_id
            or type(item["revision"]) is not str
            or not item["revision"]
            or item["revision"] != item["revision"].strip()
            or type(item["step_index"]) is not int
            or item["step_index"] < 0
            or item["step_index"] <= last_step
            or type(item["field"]) is not str
            or item["field"] not in KEYPAD_ALLOWED_FIELDS
            or type(item["value_inr"]) is not int
            or not 1 <= item["value_inr"] <= MAX_KEYPAD_RUPEES
            or type(item["record_sha256"]) is not str
            or len(item["record_sha256"]) != 64
            or item["keypad_id"] in seen_ids
            or item["revision"] in seen_revisions
            or item["step_index"] in seen_steps
        ):
            raise ValueError("invalid_keypad_sources")
        seen_ids.add(item["keypad_id"])
        seen_revisions.add(item["revision"])
        seen_steps.add(item["step_index"])
        last_step = item["step_index"]
        result.append(dict(item))
    return result


def entry_source_item(item: dict) -> dict:
    """Strip step_index when writing to entry_sources table."""
    return dict(
        utterance_id=item["utterance_id"],
        audio_sha256=item["audio_sha256"],
        role=item["role"],
    )


def numeric_sources(sources):
    """Stage acknowledgements are evidence but never numeric clarification."""
    return [item for item in sources if item["role"] in {"STATEMENT", "CLARIFICATION"}]


def source_ids(payload):
    if type(payload) is not dict:
        return []
    items = payload.get("sources", [])
    ids = [item.get("utterance_id") for item in items if type(item) is dict] if type(items) is list else []
    ids.append(payload.get("utterance_id"))
    return list(dict.fromkeys(identity for identity in ids if type(identity) is str and identity))


def keypad_ids(payload):
    if type(payload) is not dict:
        return []
    items = payload.get("keypad_inputs", [])
    if type(items) is not list:
        return []
    ids = [item.get("keypad_id") for item in items if type(item) is dict]
    return list(dict.fromkeys(identity for identity in ids if type(identity) is str and identity))
