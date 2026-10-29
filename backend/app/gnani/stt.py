import time
from dataclasses import dataclass

from app.config import Settings

from .errors import SpeechError
from .mock import fixture_transcript
from .stt_contract import (
    DEFAULT_STT_MODEL,
    build_stt_form_data,
    resolve_response_provenance,
    validate_stt_model,
)
from .transport import Transport


@dataclass(frozen=True)
class Transcript:
    text: str
    request_id: str
    latency_ms: int
    mock: bool
    requested_model: str = DEFAULT_STT_MODEL
    observed_model: str | None = None
    model_provenance: str = "unknown_response_model"
    detected_language_code: str | None = None


class STT:
    def __init__(self, settings: Settings, transport: Transport):
        self.settings, self.transport = settings, transport

    async def transcribe(
        self,
        audio: bytes,
        filename: str,
        mode: str = "verbatim",
        employers: tuple[str, ...] = (),
        *,
        topic: str | None = None,
        speaker_names: tuple[str, ...] = (),
        previous_text: str = "",
    ) -> Transcript:
        requested_model = validate_stt_model(self.settings.stt_model)
        effective_topic = self.settings.stt_topic if topic is None else topic
        boost_explicit = (
            "stt_boost_score" in self.settings.model_fields_set and self.settings.stt_boost_score is not None
        )
        effective_boost = (
            self.settings.effective_v25_boost_score() if requested_model == DEFAULT_STT_MODEL else None
        )
        data = build_stt_form_data(
            model=requested_model,
            language_code=self.settings.stt_language,
            mode=mode,
            boost_score=effective_boost,
            boost_score_explicit=boost_explicit,
            employers=employers,
            topic=effective_topic,
            speaker_names=speaker_names,
            previous_text=previous_text,
        )
        start = time.monotonic()
        if self.settings.gnani_mock:
            return Transcript(
                fixture_transcript(self.settings.mock_manifest, audio, filename, mode),
                "mock-fixture",
                0,
                True,
                requested_model=requested_model,
                observed_model=None,
                model_provenance="mock_unverified",
                detected_language_code=None,
            )
        response = await self.transport.post(
            "/stt/v3", data=data, files={"audio_file": ("clip.wav", audio, "audio/wav")}
        )
        try:
            payload = response.json()
        except (ValueError, TypeError, AttributeError) as exc:
            raise SpeechError("invalid_stt_response") from exc
        text, request_id, observed_model, provenance, detected_lang = resolve_response_provenance(
            payload,
            requested_model=requested_model,
        )
        return Transcript(
            text,
            request_id,
            round((time.monotonic() - start) * 1000),
            False,
            requested_model=requested_model,
            observed_model=observed_model,
            model_provenance=provenance,
            detected_language_code=detected_lang,
        )
