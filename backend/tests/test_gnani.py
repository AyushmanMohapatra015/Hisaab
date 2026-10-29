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
from app.gnani.stt_contract import build_stt_form_data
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
    assert result.requested_model == "prisma-v2.5"
    assert result.observed_model is None
    assert result.model_provenance == "unknown_response_model"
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


def test_pure_request_builder_exact_v25_and_v30_payloads_and_rejections():
    v25 = build_stt_form_data(
        model="prisma-v2.5",
        language_code="hi-IN",
        mode="verbatim",
        boost_score=1.5,
        employers=("शर्मा जी", "वर्मा कंस्ट्रक्शन"),
    )
    assert "model" not in v25
    assert v25 == {
        "language_code": "hi-IN",
        "format": "verbatim",
        "itn_native_numerals": "false",
        "bias_list": json.dumps(["शर्मा", "जी", "वर्मा", "कंस्ट्रक्शन"], ensure_ascii=False),
        "bias_score": "1.5",
    }

    v30 = build_stt_form_data(
        model="prisma-v3.0",
        language_code="hi-IN",
        mode="verbatim",
        boost_score=None,
        employers=("शर्मा जी", "वर्मा"),
        topic="दिहाड़ी और मजदूरी का हिसाब",
        speaker_names=("रमेश",),
        previous_text="कल का काम",
    )
    assert v30 == {
        "model": "prisma-v3.0",
        "language_code": "hi-IN",
        "format": "verbatim",
        "keyterms": json.dumps(["शर्मा जी", "शर्मा", "जी", "वर्मा"], ensure_ascii=False),
        "topic": "दिहाड़ी और मजदूरी का हिसाब",
        "speaker_names": json.dumps(["रमेश"], ensure_ascii=False),
        "previous_text": "कल का काम",
    }
    assert "bias_list" not in v30 and "bias_score" not in v30 and "itn_native_numerals" not in v30


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(model="prisma-v4.0"),
        dict(model="v3"),
        dict(model=""),
        dict(model="prisma-v3.0", mode="transliterate"),
        dict(model="prisma-v3.0", mode="codemix"),
        dict(model="prisma-v3.0", mode="transcribe"),
        dict(model="prisma-v3.0", language_code="indic-auto"),
        dict(model="prisma-v3.0", language_code="hi-IN,en-IN"),
        dict(model="prisma-v3.0", boost_score=1.5, boost_score_explicit=True),
        dict(model="prisma-v2.5", topic="not allowed on v2.5"),
        dict(model="prisma-v2.5", speaker_names=("रमेश",)),
        dict(model="prisma-v2.5", previous_text="पूर्व पाठ"),
    ],
)
def test_invalid_models_and_unsupported_combinations_rejected(kwargs):
    with pytest.raises(ValueError):
        build_stt_form_data(**kwargs)


def test_settings_rejects_explicit_boost_score_with_v30_and_invalid_models(tmp_path):
    with pytest.raises(ValueError):
        Settings(_env_file=None, stt_model="prisma-v3.0", stt_boost_score=1.5, data_dir=tmp_path)
    with pytest.raises(ValueError):
        Settings(_env_file=None, stt_model="unknown-model", data_dir=tmp_path)
    valid_v3 = Settings(_env_file=None, stt_model="prisma-v3.0", stt_boost_score=None, data_dir=tmp_path)
    assert valid_v3.stt_model == "prisma-v3.0"


@respx.mock
async def test_stt_response_provenance_verified_mismatch_and_malformed_json(tmp_path):
    cfg_v3 = Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="synthetic-key",
        stt_model="prisma-v3.0",
        stt_boost_score=None,
        data_dir=tmp_path,
        credit_call_budget=10,
    )
    route = respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "req-v3",
                    "model": "prisma-v3.0",
                    "detected_language_code": "hi-IN",
                    "transcript": "पाँच सौ",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "req-mismatch",
                    "model": "prisma-v2.5",
                    "transcript": "पाँच सौ",
                },
            ),
            httpx.Response(200, content=b"{not-valid-json"),
        ]
    )
    budget = CallBudget(tmp_path / "usage.db", 10)
    async with httpx.AsyncClient(base_url=cfg_v3.gnani_base_url) as client:
        stt = STT(cfg_v3, Transport(client, budget, AsyncMock()))
        verified = await stt.transcribe(b"wav", "clip.wav", employers=("शर्मा जी",))
        assert verified.requested_model == "prisma-v3.0"
        assert verified.observed_model == "prisma-v3.0"
        assert verified.model_provenance == "verified_match"
        assert verified.detected_language_code == "hi-IN"

        with pytest.raises(SpeechError, match="stt_model_mismatch") as exc_info:
            await stt.transcribe(b"wav", "clip.wav")
        assert "synthetic-key" not in str(exc_info.value)

        with pytest.raises(SpeechError, match="invalid_stt_response"):
            await stt.transcribe(b"wav", "clip.wav")
    assert route.call_count == 3
    assert budget.remaining == 7
