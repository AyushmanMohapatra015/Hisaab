"""Check first live-speech prerequisites without constructing a provider client."""

import argparse
import json
import shutil
from pathlib import Path

from app.audio.convert import AudioError, validate_wav
from app.config import Settings

ROOT = Path(__file__).resolve().parents[1]


def check(clip: Path | None = None) -> dict:
    report = {"network_used": False, "provider_calls": 0, "dashboard_balance": "HUMAN_CHECK_REQUIRED"}
    try:
        settings = Settings()
    except ValueError:
        # Do not print ValidationError: it can include secret input values.
        return {**report, "configuration_valid": False, "action": "review local settings privately"}
    report.update(
        configuration_valid=True,
        api_key_present=bool(settings.gnani_api_key.strip()),
        development_mock=settings.gnani_mock,
        configured_attempt_budget=settings.credit_call_budget,
        stt_model=settings.stt_model,
        tts_model=settings.tts_model,
        tts_voice=settings.tts_voice,
        host_ffmpeg_available=bool(shutil.which("ffmpeg")),
    )
    if clip is None:
        report["recording"] = "HUMAN_RECORDING_REQUIRED"
    else:
        allowed = (ROOT / "data" / "live-check").resolve()
        if clip.is_symlink() or not clip.resolve().is_relative_to(allowed) or not clip.is_file():
            raise ValueError("Use a regular recording under data/live-check")
        if not 1 <= clip.stat().st_size <= 8 * 1024 * 1024:
            raise ValueError("Recording must be between 1 byte and 8 MiB")
        try:
            report["validated_wav_duration_ms"] = validate_wav(clip.read_bytes())
            report["recording"] = "VALID_MONO_16KHZ_16BIT_WAV"
        except AudioError:
            report["recording"] = "CONVERSION_AND_DURATION_CHECK_REQUIRED"
            report["host_ffmpeg_available"] = bool(shutil.which("ffmpeg"))
    report["live_execution"] = "NOT_AUTHORIZED_BY_THIS_CHECK"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clip", type=Path)
    args = parser.parse_args()
    try:
        report = check(args.clip)
    except (ValueError, OSError):
        report = {"network_used": False, "provider_calls": 0, "recording": "INVALID_OR_UNREADABLE"}
    print(json.dumps(report, indent=2))
    return int(
        report.get("configuration_valid") is False or report.get("recording") == "INVALID_OR_UNREADABLE"
    )


if __name__ == "__main__":
    raise SystemExit(main())
