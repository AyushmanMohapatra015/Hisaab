import asyncio
import io
import shutil
import wave
from pathlib import Path

CONVERSION_TIMEOUT_SECONDS = 20


async def _finish_process(process):
    """Retain the cleanup task through repeated request cancellation."""

    async def reap():
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass  # The child exited between the returncode check and kill.
        await process.wait()

    cleanup = asyncio.create_task(reap())
    interrupted = False
    while not cleanup.done():
        try:
            await asyncio.shield(cleanup)
        except asyncio.CancelledError:
            interrupted = True
    cleanup.result()
    if interrupted:
        raise asyncio.CancelledError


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
    if source.resolve() == destination.resolve():
        raise AudioError("conversion_paths")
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
        valid_output = False
        try:
            try:
                await asyncio.wait_for(process.communicate(), timeout=CONVERSION_TIMEOUT_SECONDS)
            except TimeoutError:
                raise AudioError("conversion_timeout") from None
            if process.returncode:
                raise AudioError("conversion_failed") from None
            duration = validate_wav(destination.read_bytes())
            valid_output = True
            return duration
        finally:
            try:
                await _finish_process(process)
            finally:
                if not valid_output:
                    destination.unlink(missing_ok=True)
    destination.write_bytes(content)
    return duration
