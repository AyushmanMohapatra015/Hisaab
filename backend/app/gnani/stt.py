import json
import time
import unicodedata
from dataclasses import dataclass

from app.config import Settings

from .errors import SpeechError
from .mock import fixture_transcript
from .transport import Transport


@dataclass(frozen=True)
class Transcript:
    text: str
    request_id: str
    latency_ms: int
    mock: bool


class STT:
    def __init__(self, settings: Settings, transport: Transport):
        self.settings, self.transport = settings, transport

    async def transcribe(
        self, audio: bytes, filename: str, mode: str = "verbatim", employers: tuple[str, ...] = ()
    ) -> Transcript:
        if mode not in {"verbatim", "transcribe"}:
            raise ValueError("Unsupported STT format")
        start = time.monotonic()
        if self.settings.gnani_mock:
            return Transcript(
                fixture_transcript(self.settings.mock_manifest, audio, filename, mode),
                "mock-fixture",
                0,
                True,
            )
        data = {"language_code": self.settings.stt_language, "format": mode, "itn_native_numerals": "false"}
        # Unicode marks must be retained in Hindi. Acceptance by the provider is still a VERIFY item.
        words = list(
            dict.fromkeys(
                word
                for name in employers
                for word in name.split()
                if all(unicodedata.category(c)[0] in {"L", "M"} for c in word)
            )
        )[:100]
        if mode == "verbatim" and words and self.settings.stt_boost_score:
            data.update(
                bias_list=json.dumps(words, ensure_ascii=False), bias_score=str(self.settings.stt_boost_score)
            )
        response = await self.transport.post(
            "/stt/v3", data=data, files={"audio_file": ("clip.wav", audio, "audio/wav")}
        )
        try:
            payload = response.json()
            if payload.get("success") is not True or not isinstance(payload.get("transcript"), str):
                raise ValueError
            return Transcript(
                payload["transcript"],
                str(payload.get("request_id", "")),
                round((time.monotonic() - start) * 1000),
                False,
            )
        except (ValueError, TypeError, AttributeError) as exc:
            raise SpeechError("invalid_stt_response") from exc
