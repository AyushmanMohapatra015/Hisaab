import hashlib
import json


def entry_hash(row: dict) -> str:
    fields = {k: v for k, v in row.items() if k not in {"seq", "entry_hash", "prev_hash", "audio_sha256"}}
    canonical = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256((row["prev_hash"] + canonical + row["audio_sha256"]).encode()).hexdigest()
