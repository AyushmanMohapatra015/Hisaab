import asyncio
import io
import shutil
import wave
from pathlib import Path


class AudioError(ValueError):
    pass


def validate_wav(content: bytes) -> int:
    try:
        with wave.open(io.BytesIO(content)) as wav:
            if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) != (1, 16000, 2):
                raise AudioError("wav_format")
            duration = wav.getnframes() * 1000 // wav.getframerate()
            if not 400 <= duration <= 25000:
                raise AudioError("audio_duration")
            if len(wav.readframes(wav.getnframes())) != wav.getnframes() * 2:
                raise AudioError("truncated_wav")
            return duration
    except (wave.Error, EOFError) as exc:
        raise AudioError("invalid_wav") from exc


async def convert_to_wav(source: Path, destination: Path) -> int:
    content = source.read_bytes()
    try:
        duration = validate_wav(content)
    except AudioError:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise AudioError("ffmpeg_missing") from None
        process = await asyncio.create_subprocess_exec(
            ffmpeg,
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(source),
            "-t",
            "26",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(destination),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            await asyncio.wait_for(process.communicate(), timeout=20)
        except TimeoutError:
            process.kill()
            await process.communicate()
            raise AudioError("conversion_timeout") from None
        if process.returncode:
            raise AudioError("conversion_failed") from None
        return validate_wav(destination.read_bytes())
    destination.write_bytes(content)
    return duration
