"""Conversion must release its child process and preserve source evidence."""

import asyncio
import io
import wave

import pytest

from app.audio import convert


def wav_bytes():
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x01\x00" * 16000)
    return output.getvalue()


class Process:
    def __init__(self, destination, *, exit_code=None, output=b"partial"):
        self.destination = destination
        self.exit_code = exit_code
        self.output = output
        self.returncode = None
        self.started = asyncio.Event()
        self.reaped = False
        self.killed = False
        self.release_wait = asyncio.Event()
        self.release_wait.set()

    async def communicate(self):
        self.destination.write_bytes(self.output)
        self.started.set()
        if self.exit_code is None:
            await asyncio.Event().wait()
        self.returncode = self.exit_code

    def kill(self):
        self.killed = True
        self.returncode = -9

    async def wait(self):
        await self.release_wait.wait()
        self.reaped = True
        return self.returncode


def setup_process(tmp_path, monkeypatch, **kwargs):
    source = tmp_path / "clip.original"
    source.write_bytes(b"encoded-original")
    destination = tmp_path / "clip.wav"
    process = Process(destination, **kwargs)
    monkeypatch.setattr(convert.shutil, "which", lambda _: "ffmpeg")

    async def spawn(*args, **options):
        return process

    monkeypatch.setattr(convert.asyncio, "create_subprocess_exec", spawn)
    return source, destination, process


@pytest.mark.asyncio
async def test_cancellation_kills_reaps_and_removes_partial_output(tmp_path, monkeypatch):
    source, destination, process = setup_process(tmp_path, monkeypatch)
    task = asyncio.create_task(convert.convert_to_wav(source, destination))
    await process.started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert process.killed and process.reaped
    assert not destination.exists()
    assert source.read_bytes() == b"encoded-original"


@pytest.mark.asyncio
async def test_repeated_cancellation_still_waits_for_child_cleanup(tmp_path, monkeypatch):
    source, destination, process = setup_process(tmp_path, monkeypatch)
    process.release_wait.clear()
    task = asyncio.create_task(convert.convert_to_wav(source, destination))
    await process.started.wait()
    task.cancel()
    for _ in range(10):
        await asyncio.sleep(0)
        if process.killed:
            break
    task.cancel()
    await asyncio.sleep(0)
    assert not task.done()
    process.release_wait.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert process.reaped and not destination.exists()


@pytest.mark.asyncio
async def test_timeout_kills_reaps_and_removes_partial_output(tmp_path, monkeypatch):
    source, destination, process = setup_process(tmp_path, monkeypatch)
    monkeypatch.setattr(convert, "CONVERSION_TIMEOUT_SECONDS", 0.01, raising=False)
    with pytest.raises(convert.AudioError, match="conversion_timeout"):
        await convert.convert_to_wav(source, destination)
    assert process.killed and process.reaped
    assert not destination.exists() and source.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exit_code,output,error", [(1, b"partial", "conversion_failed"), (0, b"invalid", "invalid_wav")]
)
async def test_failed_or_invalid_conversion_discards_output(tmp_path, monkeypatch, exit_code, output, error):
    source, destination, process = setup_process(tmp_path, monkeypatch, exit_code=exit_code, output=output)
    with pytest.raises(convert.AudioError, match=error):
        await convert.convert_to_wav(source, destination)
    assert process.reaped and not destination.exists()
    assert source.read_bytes() == b"encoded-original"


@pytest.mark.asyncio
async def test_success_retains_valid_output_and_reaps_child(tmp_path, monkeypatch):
    source, destination, process = setup_process(tmp_path, monkeypatch, exit_code=0, output=wav_bytes())
    assert await convert.convert_to_wav(source, destination) == 1000
    assert process.reaped and not process.killed
    assert convert.validate_wav(destination.read_bytes()) == 1000


@pytest.mark.asyncio
async def test_valid_wav_copy_needs_no_ffmpeg(tmp_path, monkeypatch):
    source = tmp_path / "source.original"
    source.write_bytes(wav_bytes())
    monkeypatch.setattr(convert.shutil, "which", lambda _: None)
    destination = tmp_path / "copy.wav"
    assert await convert.convert_to_wav(source, destination) == 1000
    assert destination.read_bytes() == source.read_bytes()


@pytest.mark.asyncio
async def test_in_place_conversion_cannot_overwrite_original(tmp_path):
    source = tmp_path / "source.wav"
    source.write_bytes(b"encoded-original")
    with pytest.raises(convert.AudioError, match="conversion_paths"):
        await convert.convert_to_wav(source, source)
    assert source.read_bytes() == b"encoded-original"
