"""Bounded first-speech acceptance CLI (offline preflight by default; explicit --live required)."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import sqlite3
import struct
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.audio.convert import AudioError, _finish_process, validate_wav  # noqa: E402
from app.config import Settings  # noqa: E402
from app.evaluation.corpus import _validate_bounded_token, validate_corpus_item_context  # noqa: E402
from app.evaluation.runtime import (  # noqa: E402
    BoundedEvalBudget,
    RunAttemptLimitReached,
    atomic_write_json,
)
from app.gnani.credits import CallBudget  # noqa: E402
from app.gnani.errors import SpeechError  # noqa: E402
from app.gnani.stt import STT  # noqa: E402
from app.gnani.stt_contract import (  # noqa: E402
    ALLOWED_STT_MODELS,
    DEFAULT_STT_MODEL,
    build_stt_form_data,
    validate_stt_model,
)
from app.gnani.transport import Transport  # noqa: E402
from app.gnani.tts import TTS  # noqa: E402
from app.ledger.validation import validate_operations  # noqa: E402
from app.nlu import templates_hi  # noqa: E402
from app.nlu.parse import parse  # noqa: E402

LIVE_CHECK_SUBDIR = Path("data") / "live-check"
MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_REFERENCE_BYTES = 64 * 1024
MAX_RUN_ATTEMPTS = 5
MAX_TOTAL_CAP = 500
REMUX_TIMEOUT_SECONDS = 20
RUN_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SENTINEL_SIZES = frozenset({0x7FFFFFFF, 0xFFFFFFFF, 0xFFFFFFFE, 0x7FFFFFF0})
ALLOWED_INTENTS = frozenset(
    {
        "ADD_ENTRIES",
        "QUERY_ALL",
        "QUERY_BALANCE",
        "CONFIRM_YES",
        "CONFIRM_NO",
        "UNDO_LAST",
        "UNKNOWN",
    }
)


class LiveCheckInputError(ValueError):
    """Sanitized input or preflight validation error before any provider work."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail or code


def build_tts_specimens() -> dict[str, dict[str, Any]]:
    """Build deterministic named TTS specimens from production Hindi template functions."""
    return {
        "balance_500_200_300": {
            "specimen_id": "balance_500_200_300",
            "template_fn": "templates_hi.balance",
            "description": "Balance summary: 1 day worked, 500 earned, 200 received, 300 remaining",
            "text": templates_hi.balance(
                [
                    {
                        "name": "शर्मा जी",
                        "days_total": 1,
                        "earned": 500,
                        "received": 200,
                        "balance_inr": 300,
                    }
                ]
            ),
            "expected_numbers_inr": {"earned": 500, "received": 200, "balance_inr": 300},
            "expected_days": 1.0,
        },
        "readback_half_day_500_200": {
            "specimen_id": "readback_half_day_500_200",
            "template_fn": "templates_hi.preview",
            "description": "Read-back confirmation: 0.5 days (आधा दिन) at 500 rate and 200 received",
            "text": templates_hi.preview(
                [
                    {
                        "kind": "WORK",
                        "employer": "शर्मा जी",
                        "date": "2026-10-30",
                        "days": 0.5,
                        "rate_inr": 500,
                    },
                    {
                        "kind": "PAYMENT",
                        "employer": "शर्मा जी",
                        "date": "2026-10-30",
                        "amount_inr": 200,
                    },
                ]
            ),
            "expected_numbers_inr": {"rate_inr": 500, "amount_inr": 200},
            "expected_days": 0.5,
        },
        "readback_one_and_half_days_600": {
            "specimen_id": "readback_one_and_half_days_600",
            "template_fn": "templates_hi.preview",
            "description": "Read-back confirmation: 1.5 days (डेढ़ दिन) at 600 rate",
            "text": templates_hi.preview(
                [
                    {
                        "kind": "WORK",
                        "employer": "शर्मा जी",
                        "date": "2026-10-30",
                        "days": 1.5,
                        "rate_inr": 600,
                    }
                ]
            ),
            "expected_numbers_inr": {"rate_inr": 600},
            "expected_days": 1.5,
        },
    }


TTS_SPECIMENS = build_tts_specimens()


def _is_reparse_or_symlink(path: Path) -> bool:
    try:
        st = path.lstat()
    except OSError:
        return False
    if path.is_symlink():
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    if isinstance(attrs, int) and (attrs & 0x400):
        return True
    return False


def _ensure_safe_subpath(
    candidate: Path,
    allowed_root: Path,
    *,
    must_exist: bool = False,
    expect_file: bool = False,
) -> Path:
    if _is_reparse_or_symlink(allowed_root):
        raise LiveCheckInputError("unsafe_root_symlink")
    allowed_root = allowed_root.absolute()
    resolved_root = allowed_root.resolve()
    raw = candidate if candidate.is_absolute() else (Path.cwd() / candidate)
    for part in raw.parts:
        if part == "..":
            raise LiveCheckInputError("path_traversal_rejected")
    # Inspect lexical ancestors before resolving away junctions or internal links.
    try:
        relative = raw.relative_to(allowed_root)
    except ValueError:
        raise LiveCheckInputError("path_outside_live_check_root") from None
    for parent in (allowed_root, *allowed_root.parents):
        if _is_reparse_or_symlink(parent):
            raise LiveCheckInputError("symlink_rejected")
    current = allowed_root
    for part in relative.parts:
        current = current / part
        if _is_reparse_or_symlink(current):
            raise LiveCheckInputError("symlink_rejected")
    resolved = raw.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise LiveCheckInputError("path_outside_live_check_root")
    current = resolved_root
    for rel_part in resolved.relative_to(resolved_root).parts:
        current = current / rel_part
        if _is_reparse_or_symlink(current):
            raise LiveCheckInputError("symlink_rejected")
    if _is_reparse_or_symlink(raw):
        raise LiveCheckInputError("symlink_rejected")
    if must_exist:
        if expect_file and not resolved.is_file():
            raise LiveCheckInputError("missing_or_non_regular_file")
        if not expect_file and not resolved.exists():
            raise LiveCheckInputError("missing_path")
    return resolved


def _rel_display(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def validate_base_url(url: str) -> str:
    if type(url) is not str or not url.strip():
        raise LiveCheckInputError("unsafe_base_url")
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise LiveCheckInputError("unsafe_base_url")
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.params:
        raise LiveCheckInputError("unsafe_base_url")
    if parsed.path not in {"", "/"}:
        raise LiveCheckInputError("unsafe_base_url")
    if parsed.netloc != "api.vachana.ai":
        raise LiveCheckInputError("unsafe_base_url")
    return "https://api.vachana.ai"


def _parse_strict_positive_int(raw: object, flag_name: str, *, maximum: int) -> int:
    if type(raw) is int and not isinstance(raw, bool):
        val = raw
    elif type(raw) is str:
        stripped = raw.strip()
        if not stripped.isascii() or not stripped.isdigit():
            raise LiveCheckInputError("invalid_cli_cap", f"Invalid integer for {flag_name}")
        val = int(stripped)
    else:
        raise LiveCheckInputError("invalid_cli_cap", f"Invalid integer for {flag_name}")
    if not 1 <= val <= maximum:
        raise LiveCheckInputError("invalid_cli_cap", f"{flag_name} must be between 1 and {maximum}")
    return val


def read_usage_db_without_side_effects(usage_db_path: Path) -> tuple[bool, int]:
    """Read cumulative usage count without creating directories, files, or tables."""
    if not usage_db_path.is_file() or _is_reparse_or_symlink(usage_db_path):
        return False, 0
    uri = f"{usage_db_path.resolve().as_uri()}?mode=ro"
    try:
        with sqlite3.connect(uri, uri=True, timeout=5) as db:
            row = db.execute("SELECT calls FROM usage WHERE id=1").fetchone()
            if row is None or type(row[0]) is not int or row[0] < 0:
                raise LiveCheckInputError("corrupt_usage_db")
            return True, int(row[0])
    except sqlite3.DatabaseError as exc:
        raise LiveCheckInputError("corrupt_usage_db") from exc


def inspect_wav_bytes(content: bytes) -> dict[str, Any]:
    """
    Inspect RIFF/WAVE structure, chunk boundaries, fmt metadata, and actual readable PCM bytes
    without trusting sentinel header lengths as real audio duration.
    """
    total_bytes = len(content)
    info: dict[str, Any] = {
        "byte_length": total_bytes,
        "sha256": hashlib.sha256(content).hexdigest(),
        "is_riff_wave": False,
        "format_valid_pcm": False,
        "channels": None,
        "sample_rate_hz": None,
        "sample_width_bytes": None,
        "bits_per_sample": None,
        "header_bytes_before_data": None,
        "riff_declared_size": None,
        "data_chunk_declared_size": None,
        "actual_data_bytes": 0,
        "actual_complete_frames": 0,
        "actual_duration_ms": None,
        "declared_duration_ms": None,
        "sentinel_or_mismatched_length": False,
        "riff_size_mismatch": False,
        "data_size_mismatch": False,
        "extra_chunks": [],
        "chunk_boundary_ok": True,
        "remux_recommended": False,
        "diagnostic_status": "invalid_not_riff_wave",
    }
    if total_bytes < 12 or content[:4] != b"RIFF" or content[8:12] != b"WAVE":
        return info

    riff_declared_size = struct.unpack_from("<I", content, 4)[0]
    info["is_riff_wave"] = True
    info["riff_declared_size"] = riff_declared_size
    riff_sentinel = riff_declared_size in SENTINEL_SIZES
    if not riff_sentinel and riff_declared_size != total_bytes - 8:
        info["diagnostic_status"] = "invalid_riff_length"
        return info
    info["riff_size_mismatch"] = riff_sentinel

    offset = 12
    fmt_seen = False
    data_seen = False
    extra_chunks: list[str] = []

    while offset + 8 <= total_bytes:
        raw_id = content[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", content, offset + 4)[0]
        payload_start = offset + 8
        chunk_id = "".join(chr(b) if 32 <= b <= 126 else "?" for b in raw_id)

        if raw_id == b"fmt ":
            if fmt_seen:
                info["diagnostic_status"] = "duplicate_pcm_chunk"
                return info
            if chunk_size < 16 or payload_start + chunk_size > total_bytes:
                info["chunk_boundary_ok"] = False
                info["diagnostic_status"] = "truncated_fmt_chunk"
                return info
            audio_format, channels, sample_rate, byte_rate, block_align, bits_per_sample = struct.unpack_from(
                "<HHIIHH", content, payload_start
            )
            info["channels"] = channels
            info["sample_rate_hz"] = sample_rate
            info["bits_per_sample"] = bits_per_sample
            info["sample_width_bytes"] = bits_per_sample // 8 if bits_per_sample % 8 == 0 else None
            if (
                audio_format == 1
                and channels in {1, 2}
                and 8000 <= sample_rate <= 48000
                and bits_per_sample in {16, 24, 32}
                and block_align == channels * (bits_per_sample // 8)
                and byte_rate == sample_rate * block_align
            ):
                info["format_valid_pcm"] = True
            fmt_seen = True
            padded = chunk_size + (chunk_size & 1)
            if payload_start + padded > total_bytes and payload_start + chunk_size <= total_bytes:
                offset = payload_start + chunk_size
            else:
                offset = payload_start + padded
            continue

        if raw_id == b"data":
            if data_seen:
                info["diagnostic_status"] = "duplicate_pcm_chunk"
                return info
            data_seen = True
            info["header_bytes_before_data"] = payload_start
            info["data_chunk_declared_size"] = chunk_size
            remaining_bytes = total_bytes - payload_start
            data_sentinel = chunk_size in SENTINEL_SIZES
            if chunk_size > remaining_bytes and not data_sentinel:
                info["diagnostic_status"] = "truncated_data_chunk"
                return info
            if data_sentinel:
                info["data_size_mismatch"] = True
                actual_data_bytes = remaining_bytes
                offset = total_bytes
            else:
                actual_data_bytes = chunk_size
                padded = chunk_size + (chunk_size & 1)
                next_offset = payload_start + min(padded, remaining_bytes)
                offset = next_offset
            info["actual_data_bytes"] = actual_data_bytes
            continue

        # Any non-fmt, non-data chunk (e.g., LIST, JUNK, fact, id3)
        extra_chunks.append(chunk_id)
        if chunk_size in SENTINEL_SIZES or payload_start + chunk_size > total_bytes:
            info["chunk_boundary_ok"] = False
            if data_seen:
                # Trailing malformed metadata after data
                break
            info["diagnostic_status"] = "invalid_chunk_boundary"
            return info
        padded = chunk_size + (chunk_size & 1)
        offset = payload_start + min(padded, total_bytes - payload_start)

    if offset < total_bytes:
        info["chunk_boundary_ok"] = False
        info["diagnostic_status"] = "trailing_unparsed_bytes"
        return info

    info["extra_chunks"] = extra_chunks
    if not fmt_seen or not data_seen or not info["format_valid_pcm"]:
        info["diagnostic_status"] = "missing_or_unsupported_pcm_chunks"
        return info

    frame_bytes = int(info["channels"]) * int(info["sample_width_bytes"])
    actual_frames = info["actual_data_bytes"] // frame_bytes if frame_bytes > 0 else 0
    info["actual_complete_frames"] = actual_frames
    if info["actual_data_bytes"] % frame_bytes != 0:
        info["chunk_boundary_ok"] = False

    sample_rate = int(info["sample_rate_hz"])
    info["actual_duration_ms"] = (actual_frames * 1000 // sample_rate) if sample_rate > 0 else None

    declared_data = int(info["data_chunk_declared_size"])
    if frame_bytes > 0 and sample_rate > 0 and declared_data not in SENTINEL_SIZES:
        info["declared_duration_ms"] = (declared_data // frame_bytes) * 1000 // sample_rate

    sentinel_or_mismatch = bool(
        info["riff_size_mismatch"]
        or info["data_size_mismatch"]
        or declared_data in SENTINEL_SIZES
        or riff_declared_size in SENTINEL_SIZES
    )
    info["sentinel_or_mismatched_length"] = sentinel_or_mismatch
    info["remux_recommended"] = sentinel_or_mismatch

    if actual_frames <= 0 or info["actual_duration_ms"] is None or info["actual_duration_ms"] <= 0:
        info["diagnostic_status"] = "empty_pcm_frames"
    elif not info["chunk_boundary_ok"]:
        info["diagnostic_status"] = "misaligned_pcm_frames"
    elif sentinel_or_mismatch:
        info["diagnostic_status"] = "valid_pcm_with_sentinel_or_mismatched_header"
    else:
        info["diagnostic_status"] = "valid_standard_wav"
    return info


async def remux_wav_copy(source: Path, destination: Path) -> dict[str, Any]:
    """Create a distinct normalized listening WAV copy via bounded ffmpeg subprocess."""
    if source.resolve() == destination.resolve():
        raise LiveCheckInputError("remux_collision", "Remux destination must differ from original")
    if destination.exists() or _is_reparse_or_symlink(destination):
        raise LiveCheckInputError("output_collision", "Remux destination already exists")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise LiveCheckInputError("ffmpeg_missing", "ffmpeg is required on PATH for --remux-wav")
    process = await asyncio.create_subprocess_exec(
        ffmpeg,
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-i",
        str(source),
        "-c:a",
        "pcm_s16le",
        str(destination),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    valid_output = False
    try:
        try:
            await asyncio.wait_for(process.communicate(), timeout=REMUX_TIMEOUT_SECONDS)
        except TimeoutError:
            raise LiveCheckInputError("remux_timeout", "ffmpeg remux timed out") from None
        if process.returncode != 0 or not destination.is_file():
            raise LiveCheckInputError("remux_failed", "ffmpeg remux exited with non-zero status")
        inspection = inspect_wav_bytes(destination.read_bytes())
        if inspection["diagnostic_status"] != "valid_standard_wav":
            raise LiveCheckInputError("remux_invalid_output", inspection["diagnostic_status"])
        valid_output = True
        return inspection
    finally:
        try:
            await _finish_process(process)
        finally:
            if not valid_output:
                destination.unlink(missing_ok=True)


def validate_stt_reference_file(ref_path: Path) -> dict[str, Any]:
    """Validate the human reference JSON for an STT check before any call."""
    if not 1 <= ref_path.stat().st_size <= MAX_REFERENCE_BYTES:
        raise LiveCheckInputError("invalid_reference_size")
    try:
        raw = json.loads(ref_path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise LiveCheckInputError("invalid_reference_json") from exc
    if type(raw) is not dict:
        raise LiveCheckInputError("invalid_reference_json")

    ref_id = _validate_bounded_token(raw.get("id", "live-stt-sample"), "id", max_len=64)
    ref_date_raw = raw.get("reference_date")
    if type(ref_date_raw) is not str:
        raise LiveCheckInputError("invalid_reference_date")
    try:
        ref_date = date.fromisoformat(ref_date_raw)
    except ValueError as exc:
        raise LiveCheckInputError("invalid_reference_date") from exc
    if ref_date.isoformat() != ref_date_raw:
        raise LiveCheckInputError("invalid_reference_date")

    human_transcript = raw.get("human_transcript")
    if (
        type(human_transcript) is not str
        or not human_transcript.strip()
        or len(human_transcript.strip()) > 500
    ):
        raise LiveCheckInputError("invalid_human_transcript")

    try:
        ctx = validate_corpus_item_context(raw)
    except ValueError as exc:
        raise LiveCheckInputError("invalid_reference_context", str(exc)) from exc

    truth = raw.get("truth")
    if type(truth) is not dict:
        raise LiveCheckInputError("invalid_reference_truth")
    intent = truth.get("intent")
    if intent not in ALLOWED_INTENTS:
        raise LiveCheckInputError("invalid_reference_truth")
    ops = truth.get("ops", [])
    if intent == "ADD_ENTRIES":
        try:
            validate_operations(ops, today=ref_date)
        except ValueError as exc:
            raise LiveCheckInputError("invalid_reference_truth_ops", str(exc)) from exc
    elif ops != []:
        raise LiveCheckInputError("invalid_reference_truth_ops")

    human_parsed = parse(
        human_transcript.strip(),
        list(ctx["employers"]),
        today=ref_date,
    )
    return {
        "id": ref_id,
        "reference_date": ref_date_raw,
        "human_transcript": human_transcript.strip(),
        "context": ctx,
        "truth": {
            "intent": intent,
            "ops": ops,
            "query": truth.get("query"),
        },
        "human_parse": human_parsed.model_dump(),
        "sha256": hashlib.sha256(ref_path.read_bytes()).hexdigest(),
    }


def _parse_matches_truth(parsed_dict: dict[str, Any], truth: dict[str, Any]) -> dict[str, bool]:
    intent_ok = parsed_dict.get("intent") == truth["intent"]
    ops_ok = parsed_dict.get("ops") == truth["ops"]
    query_ok = parsed_dict.get("query") == truth.get("query")
    flagged = bool(
        parsed_dict.get("flags") or parsed_dict.get("missing") or parsed_dict.get("intent") == "UNKNOWN"
    )
    exact = bool(intent_ok and ops_ok and query_ok and not flagged)
    return {
        "intent_match": bool(intent_ok),
        "ops_match": bool(ops_ok),
        "query_match": bool(query_ok),
        "flagged_or_missing": flagged,
        "exact_unflagged_match": exact,
    }


async def _execute_check(
    args: argparse.Namespace,
    *,
    root: Path = ROOT,
    settings: Settings | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> tuple[int, dict[str, Any]]:
    root = root.absolute()
    live_root_base = root / LIVE_CHECK_SUBDIR
    if _is_reparse_or_symlink(live_root_base.parent) or _is_reparse_or_symlink(live_root_base):
        return 1, {
            "schema": 1,
            "status": "preflight_failed",
            "error_code": "unsafe_live_check_root",
            "network_used": False,
            "provider_calls": 0,
        }

    # Load settings without mutating process env or .env files
    if settings is None:
        try:
            base_cfg = Settings()
        except ValueError:
            return 1, {
                "schema": 1,
                "status": "preflight_failed",
                "error_code": "invalid_local_settings",
                "network_used": False,
                "provider_calls": 0,
                "action": "review local settings privately",
            }
    else:
        base_cfg = settings.model_copy(deep=True)

    run_mode = "live" if getattr(args, "live", False) else "offline_preflight"
    service = getattr(args, "service", None)

    try:
        if service not in {"stt", "tts", None}:
            raise LiveCheckInputError("invalid_service")
        if run_mode == "live" and service not in {"stt", "tts"}:
            raise LiveCheckInputError("service_required_for_live")

        run_dir_arg = getattr(args, "run_dir", None)
        if run_dir_arg is not None:
            raw_run_dir = Path(run_dir_arg)
            if not raw_run_dir.is_absolute():
                raw_run_dir = root / raw_run_dir
            run_dir = _ensure_safe_subpath(raw_run_dir, live_root_base, must_exist=False)
            if run_dir == live_root_base.resolve():
                raise LiveCheckInputError("run_dir_must_be_subdirectory")
        else:
            run_name = getattr(args, "run_id", None) or "preflight"
            if type(run_name) is not str or not RUN_NAME_RE.fullmatch(run_name):
                raise LiveCheckInputError("invalid_run_id")
            run_dir = _ensure_safe_subpath(
                live_root_base / "runs" / run_name,
                live_root_base,
                must_exist=False,
            )

        usage_db_path = _ensure_safe_subpath(
            live_root_base / "usage.db",
            live_root_base,
            must_exist=False,
        )
        usage_db_exists, prior_cumulative_used = read_usage_db_without_side_effects(usage_db_path)

        max_attempts_raw = getattr(args, "max_attempts", None)
        total_cap_raw = getattr(args, "total_cap", None)
        max_attempts = (
            _parse_strict_positive_int(max_attempts_raw, "--max-attempts", maximum=MAX_RUN_ATTEMPTS)
            if max_attempts_raw is not None
            else None
        )
        total_cap = (
            _parse_strict_positive_int(total_cap_raw, "--total-cap", maximum=MAX_TOTAL_CAP)
            if total_cap_raw is not None
            else None
        )

        base_url = validate_base_url(base_cfg.gnani_base_url)
        api_key_present = bool(base_cfg.gnani_api_key.strip())
        target_stt_model = validate_stt_model(getattr(args, "model", None) or base_cfg.stt_model)
        cli_topic = getattr(args, "topic", None)

        # Validate model-specific STT configuration without mutating base_cfg
        stt_cfg = base_cfg.model_copy_for_stt(target_stt_model, topic=cli_topic)

        # Service-specific input checks
        clip_arg = getattr(args, "clip", None)
        ref_arg = getattr(args, "reference", None)
        specimen_arg = getattr(args, "specimen", None)
        remux_requested = bool(getattr(args, "remux_wav", False))

        if service == "stt" and (specimen_arg is not None or remux_requested):
            raise LiveCheckInputError("incompatible_service_options")
        if service == "tts" and (clip_arg is not None or ref_arg is not None or cli_topic is not None):
            raise LiveCheckInputError("incompatible_service_options")
        if service == "tts" and getattr(args, "model", None) is not None:
            raise LiveCheckInputError("incompatible_service_options")
        if remux_requested and base_cfg.tts_container != "wav":
            raise LiveCheckInputError("remux_requires_wav")

        stt_plan: dict[str, Any] | None = None
        if service in {"stt", None}:
            stt_clip_info: dict[str, Any] = {"status": "NOT_PROVIDED"}
            stt_ref_info: dict[str, Any] = {"status": "NOT_PROVIDED"}
            outbound_fields = build_stt_form_data(
                model=stt_cfg.stt_model,
                language_code=stt_cfg.stt_language,
                mode="verbatim",
                boost_score=(
                    stt_cfg.effective_v25_boost_score() if stt_cfg.stt_model == DEFAULT_STT_MODEL else None
                ),
                boost_score_explicit=(
                    "stt_boost_score" in stt_cfg.model_fields_set and stt_cfg.stt_boost_score is not None
                ),
            )
            if clip_arg is not None:
                raw_clip = Path(clip_arg)
                if not raw_clip.is_absolute():
                    raw_clip = root / raw_clip
                clip_path = _ensure_safe_subpath(
                    raw_clip,
                    live_root_base,
                    must_exist=True,
                    expect_file=True,
                )
                clip_size = clip_path.stat().st_size
                if not 1 <= clip_size <= MAX_AUDIO_BYTES:
                    raise LiveCheckInputError("invalid_audio_size")
                clip_bytes = clip_path.read_bytes()
                if inspect_wav_bytes(clip_bytes)["diagnostic_status"] != "valid_standard_wav":
                    raise LiveCheckInputError("invalid_stt_wav")
                try:
                    duration_ms = validate_wav(clip_bytes)
                except AudioError as exc:
                    raise LiveCheckInputError("invalid_stt_wav", str(exc)) from exc
                stt_clip_info = {
                    "status": "VALID_MONO_16KHZ_16BIT_WAV",
                    "path": _rel_display(clip_path, root),
                    "sha256": hashlib.sha256(clip_bytes).hexdigest(),
                    "byte_length": clip_size,
                    "duration_ms": duration_ms,
                }
            elif run_mode == "live" and service == "stt":
                raise LiveCheckInputError("clip_required_for_live_stt")

            if ref_arg is not None:
                raw_ref = Path(ref_arg)
                if not raw_ref.is_absolute():
                    raw_ref = root / raw_ref
                ref_path = _ensure_safe_subpath(
                    raw_ref,
                    live_root_base,
                    must_exist=True,
                    expect_file=True,
                )
                ref_validated = validate_stt_reference_file(ref_path)
                ctx = ref_validated["context"]
                effective_topic = cli_topic if cli_topic is not None else ctx["topic"]
                outbound_fields = build_stt_form_data(
                    model=stt_cfg.stt_model,
                    language_code=stt_cfg.stt_language,
                    mode="verbatim",
                    boost_score=(
                        stt_cfg.effective_v25_boost_score()
                        if stt_cfg.stt_model == DEFAULT_STT_MODEL
                        else None
                    ),
                    boost_score_explicit=(
                        "stt_boost_score" in stt_cfg.model_fields_set and stt_cfg.stt_boost_score is not None
                    ),
                    employers=ctx["employers"],
                    topic=effective_topic,
                    speaker_names=ctx["speaker_names"],
                    previous_text=ctx["previous_text"],
                )
                stt_ref_info = {
                    "status": "VALID_HUMAN_REFERENCE",
                    "path": _rel_display(ref_path, root),
                    "sha256": ref_validated["sha256"],
                    "id": ref_validated["id"],
                    "reference_date": ref_validated["reference_date"],
                    "human_transcript": ref_validated["human_transcript"],
                    "employers": list(ctx["employers"]),
                    "truth": ref_validated["truth"],
                    "human_parse": ref_validated["human_parse"],
                    "human_parse_vs_truth": _parse_matches_truth(
                        ref_validated["human_parse"], ref_validated["truth"]
                    ),
                    "_context": ctx,
                    "_effective_topic": effective_topic,
                }
            elif run_mode == "live" and service == "stt":
                raise LiveCheckInputError("reference_required_for_live_stt")

            stt_plan = {
                "requested_model": stt_cfg.stt_model,
                "language_code": stt_cfg.stt_language,
                "outbound_fields": outbound_fields,
                "clip": stt_clip_info,
                "reference": {k: v for k, v in stt_ref_info.items() if not k.startswith("_")},
                "_internal_ref": stt_ref_info
                if stt_ref_info.get("status") == "VALID_HUMAN_REFERENCE"
                else None,
            }

        tts_plan: dict[str, Any] | None = None
        if service in {"tts", None}:
            selected_specimen_id = specimen_arg or "balance_500_200_300"
            if selected_specimen_id not in TTS_SPECIMENS:
                raise LiveCheckInputError("unknown_tts_specimen")
            specimen = TTS_SPECIMENS[selected_specimen_id]
            tts_plan = {
                "requested_model": base_cfg.tts_model,
                "requested_voice": base_cfg.tts_voice,
                "language": base_cfg.tts_language,
                "container": base_cfg.tts_container,
                "specimen_id": specimen["specimen_id"],
                "template_fn": specimen["template_fn"],
                "description": specimen["description"],
                "text": specimen["text"],
                "expected_numbers_inr": specimen["expected_numbers_inr"],
                "expected_days": specimen["expected_days"],
                "remux_wav_requested": remux_requested,
            }

        # Check output collisions in run_dir
        report_path = _ensure_safe_subpath(run_dir / "report.json", live_root_base, must_exist=False)
        stt_obs_path = _ensure_safe_subpath(
            run_dir / "stt_observation.json", live_root_base, must_exist=False
        )
        tts_orig_path = _ensure_safe_subpath(
            run_dir / f"tts_original.{base_cfg.tts_container}",
            live_root_base,
            must_exist=False,
        )
        tts_listen_path = _ensure_safe_subpath(
            run_dir / "tts_listening.wav",
            live_root_base,
            must_exist=False,
        )

        existing_artifacts = [
            p.name
            for p in (report_path, stt_obs_path, tts_orig_path, tts_listen_path)
            if p.exists() or _is_reparse_or_symlink(p)
        ]
        if run_dir.exists():
            existing_artifacts.append("run_directory")

        if run_mode == "offline_preflight":
            remaining_cumulative = (
                max(0, total_cap - prior_cumulative_used) if total_cap is not None else None
            )
            ready_for_live = bool(
                api_key_present
                and service in {"stt", "tts"}
                and max_attempts is not None
                and total_cap is not None
                and remaining_cumulative is not None
                and remaining_cumulative >= 1
                and not existing_artifacts
                and (
                    service == "tts"
                    or (
                        stt_plan is not None
                        and stt_plan["clip"]["status"] == "VALID_MONO_16KHZ_16BIT_WAV"
                        and stt_plan["reference"]["status"] == "VALID_HUMAN_REFERENCE"
                    )
                )
            )
            preflight_report: dict[str, Any] = {
                "schema": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "mode": "offline_preflight",
                "status": "ready_for_live" if ready_for_live else "preflight_only",
                "network_used": False,
                "provider_calls": 0,
                "planned_service": service or "unspecified",
                "configuration": {
                    "configuration_valid": True,
                    "api_key_present": api_key_present,
                    "development_mock_default": base_cfg.gnani_mock,
                    "configured_env_budget": base_cfg.credit_call_budget,
                    "endpoint_origin": base_url,
                },
                "budget": {
                    "usage_db_path": _rel_display(usage_db_path, root),
                    "usage_db_exists": usage_db_exists,
                    "prior_cumulative_attempts_used": prior_cumulative_used,
                    "requested_total_cap": total_cap,
                    "remaining_cumulative_allowance": remaining_cumulative,
                    "requested_run_max_attempts": max_attempts,
                    "note": "HTTP attempt caps are not monetary credits.",
                },
                "run_directory": {
                    "path": _rel_display(run_dir, root),
                    "existing_artifacts": existing_artifacts,
                    "collision_free": not existing_artifacts,
                },
                "available_tts_specimens": sorted(TTS_SPECIMENS.keys()),
                "stt_plan": stt_plan,
                "tts_plan": tts_plan,
                "pending_human_checks": [
                    "Verify dashboard credit balance before and after any approved live attempt.",
                    "Confirm speaker consent and synthetic names/amounts before STT upload.",
                    "Listen to TTS audio on phone and verify Hindi number/date pronunciation.",
                ],
            }
            if getattr(args, "write_report", False):
                if existing_artifacts:
                    raise LiveCheckInputError("output_collision")
                atomic_write_json(report_path, preflight_report)
            return 0, preflight_report

        # Live mode preflight gates (all checked BEFORE creating CallBudget or HTTP client)
        if existing_artifacts:
            raise LiveCheckInputError("output_collision")
        if max_attempts is None:
            raise LiveCheckInputError("max_attempts_required_for_live")
        if total_cap is None:
            raise LiveCheckInputError("total_cap_required_for_live")
        if not api_key_present:
            raise LiveCheckInputError("missing_api_key")
        if http_client is not None and (
            validate_base_url(str(http_client.base_url)) != base_url or http_client.follow_redirects
        ):
            raise LiveCheckInputError("unsafe_injected_client")
        if remux_requested and not shutil.which("ffmpeg"):
            raise LiveCheckInputError("ffmpeg_missing")

        # Prepare isolated live settings copy without mutating caller's Settings
        live_cfg = stt_cfg.model_copy(deep=True)
        live_cfg.gnani_mock = False
        live_cfg.gnani_base_url = base_url
        live_cfg.credit_call_budget = total_cap
        live_cfg.data_dir = live_root_base
        live_cfg.validate_config()

    except LiveCheckInputError as exc:
        err_report = {
            "schema": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "mode": run_mode,
            "status": "preflight_failed",
            "error_code": exc.code,
            "network_used": False,
            "provider_calls": 0,
        }
        return 1, err_report

    # Exclusive run-directory creation claims the run ID before any paid work.
    run_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        run_dir.mkdir(exist_ok=False)
    except FileExistsError:
        raise LiveCheckInputError("output_collision") from None
    # Construct persistent monotonic CallBudget and bounded per-run budget
    raw_budget = CallBudget(usage_db_path, total_cap)
    initial_remaining = raw_budget.remaining
    prior_used_actual = total_cap - initial_remaining if initial_remaining > 0 else prior_cumulative_used
    bounded_budget = BoundedEvalBudget(raw_budget, max_attempts)

    owns_client = http_client is None
    client = (
        httpx.AsyncClient(
            base_url=base_url,
            headers={"X-API-Key-ID": live_cfg.gnani_api_key},
            follow_redirects=False,
        )
        if owns_client
        else http_client
    )
    transport = Transport(client, bounded_budget)

    # Per-run cache avoids trusting artifacts left by a different run or symlinks
    # in the former shared cache. Repeated run IDs are refused above.
    tts_cache_dir = run_dir / "tts-cache"

    status = "failed"
    error_code: str | None = None
    http_status_code: int | None = None
    stt_result_block: dict[str, Any] | None = None
    tts_result_block: dict[str, Any] | None = None
    started_iso = datetime.now(UTC).isoformat()
    wall_start = time.monotonic()

    cancelled = False
    try:
        if service == "stt":
            assert stt_plan is not None and stt_plan["_internal_ref"] is not None
            internal_ref = stt_plan["_internal_ref"]
            ctx = internal_ref["_context"]
            effective_topic = internal_ref["_effective_topic"]
            clip_full_path = _ensure_safe_subpath(
                root / stt_plan["clip"]["path"],
                live_root_base,
                must_exist=True,
                expect_file=True,
            )
            audio_bytes = clip_full_path.read_bytes()
            if hashlib.sha256(audio_bytes).hexdigest() != stt_plan["clip"]["sha256"]:
                raise LiveCheckInputError("input_changed_after_preflight")
            stt_client = STT(live_cfg, transport)
            transcript = await stt_client.transcribe(
                audio_bytes,
                clip_full_path.name,
                employers=ctx["employers"],
                topic=effective_topic,
                speaker_names=ctx["speaker_names"],
                previous_text=ctx["previous_text"],
            )
            parse_start = time.monotonic()
            provider_parsed = parse(
                transcript.text,
                list(ctx["employers"]),
                today=date.fromisoformat(internal_ref["reference_date"]),
            )
            parse_ms = round((time.monotonic() - parse_start) * 1000, 2)
            provider_parse_dict = provider_parsed.model_dump()
            comparison = _parse_matches_truth(provider_parse_dict, internal_ref["truth"])

            stt_result_block = {
                "requested_model": transcript.requested_model,
                "observed_model": transcript.observed_model,
                "model_provenance": transcript.model_provenance,
                "provider_model_verified": transcript.model_provenance == "verified_match",
                "detected_language_code": transcript.detected_language_code,
                "request_id": transcript.request_id,
                "client_stt_latency_ms": transcript.latency_ms,
                "timing_scope": "http_post_round_trip_including_upload_retries_and_waits",
                "parse_latency_ms": parse_ms,
                "provider_transcript": transcript.text,
                "provider_parse": provider_parse_dict,
                "provider_parse_vs_truth": comparison,
                "human_reference": stt_plan["reference"],
                "clip": stt_plan["clip"],
                "observation_artifact": _rel_display(stt_obs_path, root),
            }
            atomic_write_json(stt_obs_path, stt_result_block)
            status = "completed"

        elif service == "tts":
            assert tts_plan is not None
            tts_client = TTS(live_cfg, transport)
            synth_start = time.monotonic()
            speech = await tts_client.synthesize(tts_plan["text"], cache_dir=tts_cache_dir)
            synth_ms = round((time.monotonic() - synth_start) * 1000)
            raw_audio = speech.path.read_bytes()

            # Preserve exact response bytes in run_dir without overwriting
            tmp_orig = tts_orig_path.with_name(f".{tts_orig_path.name}.{os.getpid()}.tmp")
            tmp_orig.write_bytes(raw_audio)
            os.replace(tmp_orig, tts_orig_path)

            wav_diag = (
                inspect_wav_bytes(raw_audio)
                if live_cfg.tts_container == "wav"
                else {
                    "byte_length": len(raw_audio),
                    "sha256": hashlib.sha256(raw_audio).hexdigest(),
                    "diagnostic_status": "non_wav_container",
                }
            )
            if live_cfg.tts_container == "wav" and wav_diag["diagnostic_status"] not in {
                "valid_standard_wav",
                "valid_pcm_with_sentinel_or_mismatched_header",
            }:
                raise LiveCheckInputError("invalid_tts_wav")
            remux_info: dict[str, Any] | None = None
            if remux_requested and live_cfg.tts_container == "wav":
                remux_diag = await remux_wav_copy(tts_orig_path, tts_listen_path)
                remux_info = {
                    "listening_copy_path": _rel_display(tts_listen_path, root),
                    "listening_copy_sha256": remux_diag["sha256"],
                    "listening_copy_byte_length": remux_diag["byte_length"],
                    "listening_copy_duration_ms": remux_diag["actual_duration_ms"],
                    "diagnostic_status": remux_diag["diagnostic_status"],
                }

            tts_result_block = {
                "specimen_id": tts_plan["specimen_id"],
                "template_fn": tts_plan["template_fn"],
                "text": tts_plan["text"],
                "requested_model": live_cfg.tts_model,
                "requested_voice": live_cfg.tts_voice,
                "observed_model": None,
                "model_provenance": "unverified_binary_audio_response",
                "provider_model_verified": False,
                "cache_hit": speech.cached,
                "cache_path": _rel_display(speech.path, root),
                "client_tts_latency_ms": 0 if speech.cached else synth_ms,
                "original_artifact_path": _rel_display(tts_orig_path, root),
                "original_audio_validation": wav_diag,
                "remuxed_listening_copy": remux_info,
            }
            status = "completed"

    except RunAttemptLimitReached as exc:
        status = "cap_exhausted"
        error_code = exc.code
    except SpeechError as exc:
        status = "cap_exhausted" if exc.code == "call_budget_exhausted" else "provider_failed"
        error_code = exc.code
        http_status_code = exc.status_code
    except LiveCheckInputError as exc:
        status = "failed"
        error_code = exc.code
    except asyncio.CancelledError:
        status = "cancelled"
        error_code = "cancelled"
        cancelled = True
    except (OSError, ValueError, TypeError, sqlite3.DatabaseError, httpx.HTTPError):
        status = "failed"
        error_code = "local_or_transport_failure"
    finally:
        if owns_client:
            try:
                await client.aclose()
            except (OSError, httpx.HTTPError):
                status = "failed"
                error_code = error_code or "client_cleanup_failure"

    _, post_cumulative_used = read_usage_db_without_side_effects(usage_db_path)
    wall_elapsed_ms = round((time.monotonic() - wall_start) * 1000)

    final_report: dict[str, Any] = {
        "schema": 1,
        "started_at": started_iso,
        "completed_at": datetime.now(UTC).isoformat(),
        "wall_elapsed_ms": wall_elapsed_ms,
        "mode": "live",
        "service": service,
        "status": status,
        "error_code": error_code,
        "http_status_code": http_status_code,
        "network_used": bounded_budget.run_attempts_used > 0,
        "budget": {
            "usage_db_path": _rel_display(usage_db_path, root),
            "prior_cumulative_attempts_used": prior_used_actual,
            "run_attempts_used": bounded_budget.run_attempts_used,
            "run_max_attempts": max_attempts,
            "cumulative_attempts_used": post_cumulative_used,
            "total_cap": total_cap,
            "remaining_cumulative_allowance": max(0, total_cap - post_cumulative_used),
            "note": "HTTP attempt counts are transport attempts, not monetary provider credits.",
        },
        "stt_result": stt_result_block,
        "tts_result": tts_result_block,
        "pending_human_checks": [
            "Record dashboard credit balance difference (monetary deduction is not inferred by CLI).",
            "For STT: review transcript/amount accuracy and speaker consent record.",
            "For TTS: listen to original/remuxed audio on target phone and verify Hindi pronunciation.",
        ],
    }
    try:
        atomic_write_json(report_path, final_report)
    except OSError:
        # The terminal report retains attempt accounting even if the disk fails.
        final_report["status"] = "report_write_failed"
        final_report["error_code"] = "report_write_failed"
        status = "report_write_failed"
    if cancelled:
        raise asyncio.CancelledError
    return (0 if status == "completed" else 1), final_report


async def execute_check(args, *, root=ROOT, settings=None, http_client=None):
    """Sanitize setup/input errors without exposing settings or provider bodies."""
    try:
        return await _execute_check(args, root=root, settings=settings, http_client=http_client)
    except (
        LiveCheckInputError,
        OSError,
        ValueError,
        TypeError,
        sqlite3.DatabaseError,
        httpx.HTTPError,
    ) as exc:
        report = {
            "schema": 1,
            "status": "setup_failed",
            "error_code": exc.code if isinstance(exc, LiveCheckInputError) else "local_setup_failure",
            "network_used": False if isinstance(exc, LiveCheckInputError) else None,
            "provider_calls": 0 if isinstance(exc, LiveCheckInputError) else None,
        }
        return 1, report


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Authorize bounded live execution")
    parser.add_argument("--service", choices=["stt", "tts"], default=None)
    parser.add_argument("--max-attempts", default=None, help="Per-run HTTP attempt cap (1..5)")
    parser.add_argument("--total-cap", default=None, help="Monotonic cumulative usage.db cap (1..500)")
    parser.add_argument("--run-id", default=None, help="Subdirectory name under data/live-check/runs/")
    parser.add_argument(
        "--run-dir", type=Path, default=None, help="Explicit run directory under data/live-check/"
    )
    parser.add_argument(
        "--clip", type=Path, default=None, help="Mono 16kHz 16-bit PCM WAV under data/live-check/"
    )
    parser.add_argument(
        "--reference", type=Path, default=None, help="Human reference JSON under data/live-check/"
    )
    parser.add_argument("--model", choices=sorted(ALLOWED_STT_MODELS), default=None)
    parser.add_argument("--topic", default=None)
    parser.add_argument("--specimen", choices=sorted(TTS_SPECIMENS.keys()), default=None)
    parser.add_argument(
        "--remux-wav", action="store_true", help="Create normalized listening WAV copy via ffmpeg"
    )
    parser.add_argument(
        "--write-report", action="store_true", help="Write report.json during offline preflight"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    code, report = asyncio.run(execute_check(args))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
