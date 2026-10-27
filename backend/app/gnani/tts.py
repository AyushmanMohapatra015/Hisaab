import asyncio
import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.config import Settings

from .errors import SpeechError
from .mock import mock_wav
from .transport import Transport


@dataclass(frozen=True)
class Speech:
    path: Path
    cached: bool
    mock: bool


class TTS:
    def __init__(self, settings: Settings, transport: Transport):
        self.settings, self.transport = settings, transport
        self.lock = asyncio.Lock()

    async def synthesize(self, text: str, cache_dir: Path | None = None) -> Speech:
        if not text.strip() or re.search(r"\d", text):
            raise ValueError("TTS text must be nonempty with numbers written as Hindi words")
        cfg = self.settings
        container = "wav" if cfg.gnani_mock else cfg.tts_container
        payload = dict(
            text=text,
            model=cfg.tts_model,
            voice=cfg.tts_voice,
            language=cfg.tts_language,
            audio_config={"container": container},
        )
        if container == "mp3":
            payload["audio_config"]["bitrate"] = "96k"
        key = hashlib.sha256(
            json.dumps([cfg.gnani_mock, payload], sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()
        directory = cache_dir or cfg.data_dir / "tts"
        path = directory / f"{key}.{container}"
        async with self.lock:
            # Leave enough generation TTL for the full five-minute signed URL.
            # A cache hit never refreshes age or extends retention indefinitely.
            if path.is_file() and path.stat().st_mtime > (
                time.time() + 300 - cfg.audio_retention_days * 86400
            ):
                return Speech(path, True, cfg.gnani_mock)
            if cfg.gnani_mock:
                content = mock_wav()
            else:
                response = await self.transport.post("/api/v1/tts/inference", json=payload)
                content = response.content
                if not content or not response.headers.get("content-type", "").startswith("audio/"):
                    raise SpeechError("invalid_tts_response")
            directory.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
            try:
                tmp.write_bytes(content)
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
            return Speech(path, False, cfg.gnani_mock)
