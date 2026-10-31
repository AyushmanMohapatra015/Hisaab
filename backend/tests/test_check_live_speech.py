"""Offline and fake-HTTP regressions for bounded speech acceptance checks."""

from __future__ import annotations

import asyncio
import json
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import respx

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.check_live_speech import (  # noqa: E402
    TTS_SPECIMENS,
    build_arg_parser,
    execute_check,
    inspect_wav_bytes,
)

from app.config import Settings  # noqa: E402
from app.gnani.credits import CallBudget  # noqa: E402
from app.gnani.mock import mock_wav  # noqa: E402


@pytest.fixture(autouse=True)
def block_unmocked_http():
    with respx.mock(assert_all_mocked=True, assert_all_called=False):
        yield


@pytest.mark.parametrize("url", ["https://example.com", "https://api.vachana.ai:444"])
async def test_credentials_never_go_to_another_origin(tmp_path, url):
    cfg = Settings(_env_file=None, gnani_api_key="private-key", gnani_base_url=url)
    args = build_arg_parser().parse_args(
        ["--live", "--service", "tts", "--max-attempts", "1", "--total-cap", "1"]
    )
    code, report = await execute_check(args, root=tmp_path, settings=cfg)
    assert code == 1 and report["error_code"] == "unsafe_base_url"
    assert not (tmp_path / "data").exists()


async def test_live_total_cap_must_be_explicit_even_with_environment_budget(tmp_path):
    cfg = Settings(_env_file=None, gnani_api_key="k", credit_call_budget=10)
    args = build_arg_parser().parse_args(["--live", "--service", "tts", "--max-attempts", "1"])
    code, report = await execute_check(args, root=tmp_path, settings=cfg)
    assert code == 1 and report["error_code"] == "total_cap_required_for_live"
    assert not (tmp_path / "data").exists()


def test_ordinary_truncated_wav_is_not_a_valid_streaming_header():
    content = make_pcm_wav_with_chunks(num_frames=16000, data_size_override=33000)
    assert inspect_wav_bytes(content)["diagnostic_status"] == "truncated_data_chunk"


@pytest.mark.parametrize("chunk", [b"fmt ", b"data"])
def test_duplicate_wav_chunks_are_rejected(chunk):
    content = make_pcm_wav_with_chunks(num_frames=16000)
    extra = content[12:36] if chunk == b"fmt " else content[36:]
    duplicate = content + extra
    duplicate = duplicate[:4] + struct.pack("<I", len(duplicate) - 8) + duplicate[8:]
    assert inspect_wav_bytes(duplicate)["diagnostic_status"] == "duplicate_pcm_chunk"


def test_unparsed_tail_is_not_valid_pcm():
    content = make_pcm_wav_with_chunks() + b"xyz"
    content = content[:4] + struct.pack("<I", len(content) - 8) + content[8:]
    assert inspect_wav_bytes(content)["diagnostic_status"] == "trailing_unparsed_bytes"


def make_pcm_wav_with_chunks(
    *,
    num_frames: int = 16000,
    sample_rate: int = 16000,
    channels: int = 1,
    riff_size_override: int | None = None,
    data_size_override: int | None = None,
    extra_chunk: tuple[bytes, bytes] | None = None,
) -> bytes:
    """Build synthetic PCM16 WAV bytes with optional extra metadata chunks or sentinel sizes."""
    pcm_bytes = b"\x00\x00" * (num_frames * channels)
    fmt_payload = struct.pack(
        "<HHIIHH",
        1,
        channels,
        sample_rate,
        sample_rate * channels * 2,
        channels * 2,
        16,
    )
    chunks = [b"fmt " + struct.pack("<I", len(fmt_payload)) + fmt_payload]
    if extra_chunk is not None:
        cid, cpayload = extra_chunk
        pad = b"\x00" if (len(cpayload) & 1) else b""
        chunks.append(cid + struct.pack("<I", len(cpayload)) + cpayload + pad)
    declared_data_len = len(pcm_bytes) if data_size_override is None else data_size_override
    chunks.append(b"data" + struct.pack("<I", declared_data_len) + pcm_bytes)
    body = b"WAVE" + b"".join(chunks)
    declared_riff_len = len(body) if riff_size_override is None else riff_size_override
    return b"RIFF" + struct.pack("<I", declared_riff_len) + body


def write_valid_stt_inputs(live_dir: Path) -> tuple[Path, Path]:
    rec_dir = live_dir / "recordings"
    rec_dir.mkdir(parents=True, exist_ok=True)
    clip = rec_dir / "query.wav"
    clip.write_bytes(mock_wav())
    ref = rec_dir / "query.json"
    ref.write_text(
        json.dumps(
            {
                "id": "phone-query-1",
                "reference_date": "2026-10-30",
                "human_transcript": "शर्मा जी का कितना पैसा बाकी है",
                "employers": ["शर्मा जी"],
                "speaker_id": "spk-01",
                "device_label": "android-budget",
                "speech_type": "scripted",
                "consent_recorded": True,
                "truth": {
                    "intent": "QUERY_BALANCE",
                    "ops": [],
                    "query": "शर्मा जी",
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return clip, ref


# ==============================================================================
# 1. Offline Plan / Preflight: Zero Network, Zero Budget DB Creation, Specimens
# ==============================================================================


async def test_offline_preflight_creates_no_usage_db_or_network_and_preserves_settings(tmp_path):
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="",
        credit_call_budget=0,
        data_dir=tmp_path / "data",
    )
    args = build_arg_parser().parse_args(["--service", "tts", "--specimen", "readback_half_day_500_200"])
    code, report = await execute_check(args, root=tmp_path, settings=cfg)

    assert code == 0
    assert report["mode"] == "offline_preflight"
    assert report["network_used"] is False
    assert report["provider_calls"] == 0
    assert report["configuration"]["api_key_present"] is False
    assert report["budget"]["usage_db_exists"] is False
    assert report["budget"]["prior_cumulative_attempts_used"] == 0
    assert not (tmp_path / "data" / "live-check" / "usage.db").exists()
    assert not (tmp_path / "data").exists()
    assert cfg.gnani_mock is True
    assert cfg.credit_call_budget == 0

    # Verify named deterministic specimens cover 500/200/300 balance and half-day readback
    assert "आधा दिन" in report["tts_plan"]["text"]
    assert "पाँच सौ" in report["tts_plan"]["text"]
    assert "दो सौ" in report["tts_plan"]["text"]
    bal_text = TTS_SPECIMENS["balance_500_200_300"]["text"]
    assert "पाँच सौ" in bal_text and "दो सौ" in bal_text and "तीन सौ" in bal_text


# ==============================================================================
# 2. WAV Inspection: Standard vs Valid Extra Chunks vs Sentinel Streaming Sizes
# ==============================================================================


def test_wav_inspector_distinguishes_extra_chunks_from_sentinel_lengths_and_malformed_pcm():
    # 1. Standard 1-second 16kHz mono WAV
    std_wav = make_pcm_wav_with_chunks(num_frames=16000)
    std_info = inspect_wav_bytes(std_wav)
    assert std_info["diagnostic_status"] == "valid_standard_wav"
    assert std_info["actual_duration_ms"] == 1000
    assert std_info["declared_duration_ms"] == 1000
    assert std_info["sentinel_or_mismatched_length"] is False
    assert std_info["remux_recommended"] is False

    # 2. Valid WAV with non-44-byte header (LIST/INFO chunk before data)
    extra_wav = make_pcm_wav_with_chunks(
        num_frames=24000,
        extra_chunk=(b"LIST", b"INFOISFT\x0e\x00\x00\x00Lavf60.16.100\x00"),
    )
    extra_info = inspect_wav_bytes(extra_wav)
    assert extra_info["diagnostic_status"] == "valid_standard_wav"
    assert extra_info["header_bytes_before_data"] > 44
    assert extra_info["extra_chunks"] == ["LIST"]
    assert extra_info["actual_duration_ms"] == 1500
    assert extra_info["sentinel_or_mismatched_length"] is False

    # 3. Provider streaming WAV with 0x7FFFFFFF sentinel length in RIFF and data chunks
    sentinel_wav = make_pcm_wav_with_chunks(
        num_frames=122880,  # 7680 ms at 16 kHz
        riff_size_override=0x7FFFFFFF,
        data_size_override=0x7FFFFFFF,
    )
    sen_info = inspect_wav_bytes(sentinel_wav)
    assert sen_info["diagnostic_status"] == "valid_pcm_with_sentinel_or_mismatched_header"
    assert sen_info["sentinel_or_mismatched_length"] is True
    assert sen_info["remux_recommended"] is True
    assert sen_info["actual_duration_ms"] == 7680
    assert sen_info["declared_duration_ms"] is None  # Never reports absurd sentinel frames as duration

    # 4. Malformed / non-WAV bytes
    bad_info = inspect_wav_bytes(b"not a wav file at all")
    assert bad_info["is_riff_wave"] is False
    assert bad_info["diagnostic_status"] == "invalid_not_riff_wave"


# ==============================================================================
# 3. Cap Exhaustion & Single Failure With Zero Extra HTTP Attempts
# ==============================================================================


@respx.mock
async def test_live_stt_one_attempt_cap_stops_immediately_on_503_without_retry_and_saves_report(tmp_path):
    live_dir = tmp_path / "data" / "live-check"
    clip, ref = write_valid_stt_inputs(live_dir)

    route = respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(503, text="upstream failure with X-API-Key-ID=top-secret-key"),
            httpx.Response(200, json={"success": True, "transcript": "शर्मा जी का कितना बाकी है"}),
        ]
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="top-secret-key",
        credit_call_budget=0,
        data_dir=tmp_path / "data",
    )
    args = build_arg_parser().parse_args(
        [
            "--live",
            "--service",
            "stt",
            "--max-attempts",
            "1",
            "--total-cap",
            "2",
            "--run-id",
            "stt-fail-once",
            "--clip",
            str(clip),
            "--reference",
            str(ref),
        ]
    )
    async with httpx.AsyncClient(base_url="https://api.vachana.ai") as client:
        code, report = await execute_check(args, root=tmp_path, settings=cfg, http_client=client)

    # Transport normally retries 503 up to 3 times, but --max-attempts 1 stops after 1 HTTP call
    assert code == 1
    assert route.call_count == 1
    assert report["status"] == "cap_exhausted"
    assert report["error_code"] == "eval_attempt_limit_reached"
    assert report["budget"]["prior_cumulative_attempts_used"] == 0
    assert report["budget"]["run_attempts_used"] == 1
    assert report["budget"]["cumulative_attempts_used"] == 1
    assert report["budget"]["remaining_cumulative_allowance"] == 1

    saved_report = live_dir / "runs" / "stt-fail-once" / "report.json"
    assert saved_report.is_file()
    assert "top-secret-key" not in saved_report.read_text(encoding="utf-8")

    # Rerunning with the same run-id refuses output collision before making any HTTP call
    async with httpx.AsyncClient(base_url="https://api.vachana.ai") as client:
        code2, report2 = await execute_check(args, root=tmp_path, settings=cfg, http_client=client)
    assert code2 == 1
    assert report2["error_code"] == "output_collision"
    assert route.call_count == 1


@respx.mock
async def test_cumulative_usage_db_cap_exhaustion_blocks_before_any_http_call(tmp_path):
    live_dir = tmp_path / "data" / "live-check"
    clip, ref = write_valid_stt_inputs(live_dir)
    # Pre-populate 2 used calls in usage.db
    budget = CallBudget(live_dir / "usage.db", 2)
    budget.reserve()
    budget.reserve()

    route = respx.post("https://api.vachana.ai/stt/v3").mock(
        return_value=httpx.Response(200, json={"success": True, "transcript": "हाँ"})
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="top-secret-key",
        data_dir=tmp_path / "data",
    )
    args = build_arg_parser().parse_args(
        [
            "--live",
            "--service",
            "stt",
            "--max-attempts",
            "1",
            "--total-cap",
            "2",
            "--run-id",
            "stt-cap-full",
            "--clip",
            str(clip),
            "--reference",
            str(ref),
        ]
    )
    async with httpx.AsyncClient(base_url="https://api.vachana.ai") as client:
        code, report = await execute_check(args, root=tmp_path, settings=cfg, http_client=client)

    assert code == 1
    assert route.call_count == 0
    assert report["status"] == "cap_exhausted"
    assert report["error_code"] == "call_budget_exhausted"
    assert report["budget"]["prior_cumulative_attempts_used"] == 2
    assert report["budget"]["run_attempts_used"] == 0
    assert report["budget"]["cumulative_attempts_used"] == 2


# ==============================================================================
# 4. Live STT & TTS Success, Provenance Honesty, Sentinel WAV & Remux Copy
# ==============================================================================


@respx.mock
async def test_live_stt_and_tts_record_honest_provenance_and_remux_sentinel_wav(tmp_path, monkeypatch):
    live_dir = tmp_path / "data" / "live-check"
    clip, ref = write_valid_stt_inputs(live_dir)

    stt_route = respx.post("https://api.vachana.ai/stt/v3").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "request_id": "req-stt-1",
                "model": "prisma-v2.5",
                "transcript": "शर्मा जी का कितना बाकी है",
            },
        )
    )
    sentinel_wav = make_pcm_wav_with_chunks(
        num_frames=32000,
        riff_size_override=0x7FFFFFFF,
        data_size_override=0x7FFFFFFF,
    )
    tts_route = respx.post("https://api.vachana.ai/api/v1/tts/inference").mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "audio/wav"},
            content=sentinel_wav,
        )
    )

    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="secret-live-key",
        data_dir=tmp_path / "data",
    )

    # 1. Run STT check (attempt 1 of 2)
    stt_args = build_arg_parser().parse_args(
        [
            "--live",
            "--service",
            "stt",
            "--max-attempts",
            "1",
            "--total-cap",
            "2",
            "--run-id",
            "run-stt-ok",
            "--clip",
            str(clip),
            "--reference",
            str(ref),
        ]
    )
    async with httpx.AsyncClient(base_url="https://api.vachana.ai") as client:
        code_stt, rep_stt = await execute_check(stt_args, root=tmp_path, settings=cfg, http_client=client)

    assert code_stt == 0
    assert stt_route.call_count == 1
    assert rep_stt["stt_result"]["observed_model"] == "prisma-v2.5"
    assert rep_stt["stt_result"]["model_provenance"] == "verified_match"
    assert rep_stt["stt_result"]["provider_parse"]["intent"] == "QUERY_BALANCE"
    assert rep_stt["stt_result"]["provider_parse"]["query"] == "शर्मा जी"
    assert rep_stt["stt_result"]["provider_parse_vs_truth"]["exact_unflagged_match"] is True

    # 2. Stub bounded ffmpeg remux and run TTS check (attempt 2 of 2)
    monkeypatch.setattr("scripts.check_live_speech.shutil.which", lambda name: "/usr/bin/ffmpeg")

    async def fake_subprocess_exec(*cmd, **kwargs):
        dest = Path(cmd[-1])
        dest.write_bytes(make_pcm_wav_with_chunks(num_frames=32000))

        class FakeProc:
            returncode = 0

            async def communicate(self):
                return b"", b""

            async def wait(self):
                return 0

            def kill(self):
                pass

        return FakeProc()

    monkeypatch.setattr("scripts.check_live_speech.asyncio.create_subprocess_exec", fake_subprocess_exec)

    tts_args = build_arg_parser().parse_args(
        [
            "--live",
            "--service",
            "tts",
            "--max-attempts",
            "1",
            "--total-cap",
            "2",
            "--run-id",
            "run-tts-ok",
            "--specimen",
            "balance_500_200_300",
            "--remux-wav",
        ]
    )
    async with httpx.AsyncClient(base_url="https://api.vachana.ai") as client:
        code_tts, rep_tts = await execute_check(tts_args, root=tmp_path, settings=cfg, http_client=client)

    assert code_tts == 0
    assert tts_route.call_count == 1
    assert rep_tts["budget"]["prior_cumulative_attempts_used"] == 1
    assert rep_tts["budget"]["cumulative_attempts_used"] == 2
    tts_res = rep_tts["tts_result"]
    # Binary TTS response never claims verified model identity
    assert tts_res["provider_model_verified"] is False
    assert tts_res["model_provenance"] == "unverified_binary_audio_response"
    # Original sentinel WAV is preserved untouched alongside normalized listening copy
    orig_file = tmp_path / tts_res["original_artifact_path"]
    listen_file = tmp_path / tts_res["remuxed_listening_copy"]["listening_copy_path"]
    assert orig_file.read_bytes() == sentinel_wav
    assert tts_res["original_audio_validation"]["sentinel_or_mismatched_length"] is True
    assert tts_res["original_audio_validation"]["actual_duration_ms"] == 2000
    assert tts_res["remuxed_listening_copy"]["listening_copy_duration_ms"] == 2000
    assert listen_file.read_bytes() != sentinel_wav


# ==============================================================================
# 5. Path Traversal, Symlink/Reparse Guards, Unsafe URLs, Missing Key & Caps
# ==============================================================================


@pytest.mark.parametrize(
    "cli_argv,expected_code",
    [
        (["--live", "--max-attempts", "1", "--total-cap", "1"], "service_required_for_live"),
        (["--live", "--service", "tts", "--total-cap", "1"], "max_attempts_required_for_live"),
        (["--live", "--service", "tts", "--max-attempts", "0", "--total-cap", "1"], "invalid_cli_cap"),
        (["--live", "--service", "tts", "--max-attempts", "6", "--total-cap", "1"], "invalid_cli_cap"),
        (["--live", "--service", "tts", "--max-attempts", "1", "--total-cap", "true"], "invalid_cli_cap"),
        (["--service", "tts", "--run-dir", "data/outside"], "path_outside_live_check_root"),
        (["--service", "tts", "--run-dir", "data/live-check/../escape"], "path_traversal_rejected"),
        (["--service", "tts", "--clip", "data/live-check/a.wav"], "incompatible_service_options"),
        (["--service", "stt", "--specimen", "balance_500_200_300"], "incompatible_service_options"),
    ],
)
async def test_input_and_path_guards_fail_before_any_call(tmp_path, cli_argv, expected_code):
    cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="test-key",
        credit_call_budget=1,
        data_dir=tmp_path / "data",
    )
    args = build_arg_parser().parse_args(cli_argv)
    code, report = await execute_check(args, root=tmp_path, settings=cfg)
    assert code == 1
    assert report["error_code"] == expected_code
    assert report["network_used"] is False


async def test_missing_api_key_and_unsafe_base_url_rejected_offline(tmp_path):
    no_key_cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="   ",
        credit_call_budget=2,
        data_dir=tmp_path / "data",
    )
    args = build_arg_parser().parse_args(
        ["--live", "--service", "tts", "--max-attempts", "1", "--total-cap", "2"]
    )
    code, report = await execute_check(args, root=tmp_path, settings=no_key_cfg)
    assert code == 1
    assert report["error_code"] == "missing_api_key"

    bad_url_cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="valid-key",
        gnani_base_url="http://api.vachana.ai?token=leak",
        credit_call_budget=2,
        data_dir=tmp_path / "data",
    )
    code2, report2 = await execute_check(args, root=tmp_path, settings=bad_url_cfg)
    assert code2 == 1
    assert report2["error_code"] == "unsafe_base_url"
    assert "leak" not in json.dumps(report2)


async def test_reparse_point_on_clip_is_rejected_without_symlink_privilege(tmp_path, monkeypatch):
    live_dir = tmp_path / "data" / "live-check"
    clip, ref = write_valid_stt_inputs(live_dir)
    orig_lstat = type(clip).lstat

    def fake_lstat(self):
        st = orig_lstat(self)
        if self == clip:
            return SimpleNamespace(st_mode=st.st_mode, st_size=st.st_size, st_file_attributes=0x400)
        return st

    monkeypatch.setattr(type(clip), "lstat", fake_lstat)
    cfg = Settings(_env_file=None, gnani_mock=True, gnani_api_key="k", data_dir=tmp_path / "data")
    args = build_arg_parser().parse_args(["--service", "stt", "--clip", str(clip), "--reference", str(ref)])
    code, report = await execute_check(args, root=tmp_path, settings=cfg)
    assert code == 1
    assert report["error_code"] == "symlink_rejected"


def tts_args(run_id="sample"):
    return build_arg_parser().parse_args(
        [
            "--live",
            "--service",
            "tts",
            "--max-attempts",
            "1",
            "--total-cap",
            "2",
            "--run-id",
            run_id,
        ]
    )


@respx.mock
async def test_same_run_id_cannot_issue_two_requests(tmp_path):
    cfg = Settings(_env_file=None, gnani_api_key="synthetic-only")
    route = respx.post("https://api.vachana.ai/api/v1/tts/inference").mock(
        return_value=httpx.Response(200, headers={"content-type": "audio/wav"}, content=mock_wav())
    )
    results = await asyncio.gather(
        *(execute_check(tts_args("same"), root=tmp_path, settings=cfg) for _ in range(2))
    )
    assert sorted(code for code, _ in results) == [0, 1]
    assert route.call_count == 1
    assert [r for code, r in results if code][0]["error_code"] == "output_collision"


async def test_symlink_in_input_ancestor_is_rejected(tmp_path):
    live = tmp_path / "data/live-check"
    clip, ref = write_valid_stt_inputs(live)
    link = live / "alias"
    try:
        link.symlink_to(live, target_is_directory=True)
    except OSError:
        pytest.skip("Windows symlink privilege unavailable")
    args = build_arg_parser().parse_args(
        [
            "--service",
            "stt",
            "--clip",
            str(link / clip.name),
            "--reference",
            str(ref),
        ]
    )
    code, report = await execute_check(args, root=tmp_path, settings=Settings(_env_file=None))
    assert code == 1 and report["error_code"] == "symlink_rejected"


@respx.mock
async def test_invalid_tts_audio_preserves_original_and_reports_failure(tmp_path):
    cfg = Settings(_env_file=None, gnani_api_key="synthetic-only")
    respx.post("https://api.vachana.ai/api/v1/tts/inference").mock(
        return_value=httpx.Response(200, headers={"content-type": "audio/wav"}, content=b"invalid wav")
    )
    code, report = await execute_check(tts_args("bad"), root=tmp_path, settings=cfg)
    assert code == 1 and report["error_code"] == "invalid_tts_wav"
    assert report["budget"]["run_attempts_used"] == 1
    run = tmp_path / "data/live-check/runs/bad"
    assert (run / "tts_original.wav").read_bytes() == b"invalid wav"
    assert json.loads((run / "report.json").read_text())["status"] == "failed"


@respx.mock
async def test_cancelled_request_records_attempt_without_retry(tmp_path):
    cfg = Settings(_env_file=None, gnani_api_key="synthetic-only")
    started = 0

    async def cancelled_response(request):
        nonlocal started
        started += 1
        raise asyncio.CancelledError

    respx.post("https://api.vachana.ai/api/v1/tts/inference").mock(side_effect=cancelled_response)
    with pytest.raises(asyncio.CancelledError):
        await execute_check(tts_args("cancel"), root=tmp_path, settings=cfg)
    report = json.loads((tmp_path / "data/live-check/runs/cancel/report.json").read_text())
    assert report["status"] == "cancelled"
    assert report["budget"]["run_attempts_used"] == 1
    assert started == 1


@respx.mock
async def test_report_write_failure_retains_honest_attempt_count(tmp_path, monkeypatch):
    cfg = Settings(_env_file=None, gnani_api_key="synthetic-only")
    respx.post("https://api.vachana.ai/api/v1/tts/inference").mock(
        return_value=httpx.Response(200, headers={"content-type": "audio/wav"}, content=mock_wav())
    )

    def fail_write(*args):
        raise OSError("private failure detail")

    monkeypatch.setattr("scripts.check_live_speech.atomic_write_json", fail_write)
    code, report = await execute_check(tts_args("disk"), root=tmp_path, settings=cfg)
    assert code == 1 and report["status"] == "report_write_failed"
    assert report["budget"]["run_attempts_used"] == 1
    assert "private failure detail" not in json.dumps(report)
