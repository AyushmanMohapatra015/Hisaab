import hashlib
import json
from unittest.mock import AsyncMock

import httpx
import pytest
import respx

from app.config import Settings
from app.gnani.credits import CallBudget
from app.gnani.errors import SpeechError
from app.gnani.stt import STT
from app.gnani.transport import Transport
from app.gnani.tts import TTS


@pytest.fixture
def settings(tmp_path):
    return Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="synthetic-test-key",
        data_dir=tmp_path,
        credit_call_budget=20,
    )


@respx.mock
async def test_stt_contract_retry_and_attempt_accounting(settings, tmp_path):
    route = respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(503),
            httpx.Response(200, json={"success": True, "request_id": "synthetic", "transcript": "पाँच सौ"}),
        ]
    )
    budget = CallBudget(tmp_path / "usage.db", 20)
    async with httpx.AsyncClient(
        base_url=settings.gnani_base_url, headers={"X-API-Key-ID": settings.gnani_api_key}
    ) as client:
        sleep = AsyncMock()
        result = await STT(settings, Transport(client, budget, sleep)).transcribe(b"wav", "x.wav")
    assert result.text == "पाँच सौ"
    assert route.call_count == 3
    assert sleep.await_count == 2
    assert budget.remaining == 17
    request = route.calls.last.request
    assert request.headers["X-API-Key-ID"] == "synthetic-test-key"
    assert b'name="audio_file"' in request.content
    assert b"hi-IN" in request.content and b"verbatim" in request.content


@pytest.mark.parametrize("status", [400, 401, 403])
@respx.mock
async def test_no_retries_on_auth_or_bad_request(settings, tmp_path, status):
    route = respx.post("https://api.vachana.ai/stt/v3").respond(status)
    async with httpx.AsyncClient(base_url=settings.gnani_base_url) as client:
        transport = Transport(client, CallBudget(tmp_path / "usage.db", 20), AsyncMock())
        with pytest.raises(SpeechError):
            await STT(settings, transport).transcribe(b"wav", "x.wav")
    assert route.call_count == 1


@respx.mock
async def test_tts_cache_separates_config_and_mock(settings, tmp_path):
    route = respx.post("https://api.vachana.ai/api/v1/tts/inference").respond(
        200, content=b"RIFF-test", headers={"Content-Type": "audio/wav"}
    )
    async with httpx.AsyncClient(base_url=settings.gnani_base_url) as client:
        tts = TTS(settings, Transport(client, CallBudget(tmp_path / "usage.db", 20)))
        first = await tts.synthesize("पाँच सौ रुपये")
        second = await tts.synthesize("पाँच सौ रुपये")
        assert first.path == second.path and second.cached
        assert route.call_count == 1
        payload = json.loads(route.calls.last.request.content)
        assert payload["model"] == "timbre-v3.0" and payload["voice"] == "Shivani"
        assert payload["audio_config"] == {"container": "wav"}
        with pytest.raises(ValueError):
            await tts.synthesize("500 रुपये")


async def test_mock_requires_known_hash_or_filename_and_never_calls_network(tmp_path):
    manifest = tmp_path / "fixtures.json"
    manifest.write_text(
        json.dumps({hashlib.sha256(b"known").hexdigest(): {"verbatim": "पाँच सौ", "transcribe": "500"}}),
        encoding="utf-8",
    )
    cfg = Settings(_env_file=None, gnani_mock=True, data_dir=tmp_path, mock_manifest=manifest)
    async with httpx.AsyncClient() as client:
        budget = CallBudget(tmp_path / "usage.db", 0)
        stt = STT(cfg, Transport(client, budget))
        assert (await stt.transcribe(b"known", "anything.wav")).mock
        with pytest.raises(SpeechError, match="mock_fixture_missing"):
            await stt.transcribe(b"unknown", "anything.wav")
        speech = await TTS(cfg, Transport(client, budget)).synthesize("नमस्ते")
        assert speech.path.read_bytes().startswith(b"RIFF")
        assert speech.mock and budget.remaining == 0


def test_budget_is_persistent_and_fail_closed(tmp_path):
    budget = CallBudget(tmp_path / "usage.db", 1)
    budget.reserve()
    again = CallBudget(tmp_path / "usage.db", 1)
    with pytest.raises(SpeechError, match="call_budget_exhausted"):
        again.reserve()
