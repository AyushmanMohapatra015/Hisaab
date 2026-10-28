"""Shape validation for ordered sources, separate from financial/hash payloads."""


def source(utterance_id, audio_sha256, role="STATEMENT"):
    return dict(utterance_id=utterance_id, audio_sha256=audio_sha256, role=role)


def pending_sources(utterance_id, audio_sha256, sources=None):
    if sources is None:
        sources = [source(utterance_id, audio_sha256)] if utterance_id is not None else []
    if type(sources) is not list:
        raise ValueError("invalid_sources")
    seen = set()
    result = []
    identity_seen = False
    for index, item in enumerate(sources):
        if (
            type(item) is not dict
            or set(item) != {"utterance_id", "audio_sha256", "role"}
            or type(item["utterance_id"]) is not str
            or not item["utterance_id"]
            or type(item["audio_sha256"]) is not str
            or type(item["role"]) is not str
            or type(item["role"]) is not str
            or (index == 0 and item["role"] != "STATEMENT")
            or (index > 0 and item["role"] not in {"CLARIFICATION", "IDENTITY_CONFIRMATION"})
            or (identity_seen and item["role"] == "CLARIFICATION")
            or (identity_seen and item["role"] == "IDENTITY_CONFIRMATION")
            or item["utterance_id"] in seen
        ):
            raise ValueError("invalid_sources")
        seen.add(item["utterance_id"])
        identity_seen = identity_seen or item["role"] == "IDENTITY_CONFIRMATION"
        result.append(dict(item))
    if utterance_id is None:
        if result:
            raise ValueError("unexpected_primary_source")
    elif not result or result[0] != source(utterance_id, audio_sha256):
        raise ValueError("primary_source_mismatch")
    return result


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
