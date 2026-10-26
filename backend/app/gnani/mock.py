import hashlib
import io
import json
import math
import struct
import wave
from pathlib import Path

from .errors import SpeechError


def fixture_transcript(manifest: Path, audio: bytes, filename: str, mode: str) -> str:
    fixtures = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    item = fixtures.get(hashlib.sha256(audio).hexdigest(), fixtures.get(Path(filename).name))
    if item is None:
        raise SpeechError("mock_fixture_missing")
    return item[mode]


def mock_wav() -> bytes:
    """A clearly synthetic tone, NOT synthesized speech or a model measurement."""
    result = io.BytesIO()
    with wave.open(result, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(
            b"".join(
                struct.pack("<h", int(1200 * math.sin(2 * math.pi * 440 * i / 16000))) for i in range(8000)
            )
        )
    return result.getvalue()
