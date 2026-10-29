"""Evaluation caches, bounded budgets and atomic output."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings
from app.gnani.credits import CallBudget
from app.gnani.errors import SpeechError
from app.gnani.stt_contract import (
    ALLOWED_STT_MODELS,
    DEFAULT_STT_MODEL,
    MAX_METADATA_CHARS,
    validate_stt_model,
)
from app.gnani.transport import Transport

ALLOWED_CACHE_SOURCES = frozenset({"mock", "live"})
ALLOWED_LIVE_PROVENANCE = frozenset({"verified_match", "unknown_response_model"})


class EvaluationCacheError(ValueError):
    """Raised when an evaluation cache entry is missing, malformed, tampered, or provenance-mismatched."""


class RunAttemptLimitReached(SpeechError):
    """Raised when the per-run HTTP attempt ceiling is reached before a new transport attempt."""

    def __init__(self):
        super().__init__("eval_attempt_limit_reached")


class OfflineBlockedTransport:
    """Fails closed if any offline/mock/cache-only code path attempts a network call."""

    async def post(self, path: str, **kwargs) -> httpx.Response:
        raise AssertionError(f"Network transport call forbidden in offline evaluation mode ({path})")


class BoundedEvalBudget:
    """
    Wraps persistent CallBudget with a strict per-run HTTP attempt ceiling.
    Checks the per-run limit BEFORE reserving against the persistent production budget so retries
    stop immediately at the run ceiling without resetting or bypassing CallBudget.
    """

    def __init__(self, underlying: CallBudget, max_run_attempts: int, initial_used: int = 0):
        if type(max_run_attempts) is not int or max_run_attempts < 1:
            raise ValueError("max_run_attempts must be a positive integer")
        if type(initial_used) is not int or initial_used < 0:
            raise ValueError("initial_used must be a non-negative integer")
        self.underlying = underlying
        self.max_run_attempts = max_run_attempts
        self.run_attempts_used = initial_used

    def reserve(self) -> None:
        if self.run_attempts_used >= self.max_run_attempts:
            raise RunAttemptLimitReached()
        self.underlying.reserve()
        self.run_attempts_used += 1

    @property
    def remaining(self) -> int:
        run_rem = max(0, self.max_run_attempts - self.run_attempts_used)
        return min(run_rem, self.underlying.remaining)


def atomic_write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically via a sibling temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically via a sibling temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def resolve_cache_source(
    *,
    live: bool,
    cache_only: bool,
    cache_source_arg: str | None,
    default_mock: bool,
) -> tuple[str, str, bool]:
    """
    Separate execution mode ('mock', 'live', 'cache_only') from cache identity ('mock' vs 'live').
    Returns (run_mode, cache_source, cache_is_mock).
    """
    if live and cache_only:
        raise ValueError("--live and --cache-only cannot be combined")
    if cache_source_arg is not None and cache_source_arg not in ALLOWED_CACHE_SOURCES:
        raise ValueError(f"Unsupported --cache-source {cache_source_arg!r}; allowed: mock, live")
    if live:
        if cache_source_arg == "mock":
            raise ValueError("--live cannot use --cache-source mock")
        return "live", "live", False
    if cache_only:
        source_kind = cache_source_arg or ("mock" if default_mock else "live")
        return "cache_only", source_kind, (source_kind == "mock")
    if cache_source_arg == "live":
        raise ValueError("Reading or writing live cache keys without --live requires --cache-only")
    return "mock", "mock", True


def build_cache_config(
    *,
    source_hashes: dict[str, str],
    audio_sha256: str,
    source_filename: str,
    base_url: str,
    requested_model: str,
    outbound_fields: dict[str, str],
    cache_is_mock: bool,
    language: str,
    boost_score: float | None,
    employers: list[str],
    topic: str,
    speaker_names: tuple[str, ...],
    previous_text: str,
    mock_manifest: Path,
) -> dict[str, Any]:
    """Build deterministic cache key config separating mock and live cache identities."""
    validated_model = validate_stt_model(requested_model)
    manifest_hash = None
    if cache_is_mock:
        if not mock_manifest.exists():
            raise ValueError(f"Mock manifest {mock_manifest} does not exist")
        manifest_hash = hashlib.sha256(mock_manifest.read_bytes()).hexdigest()
    return dict(
        schema=3,
        source_hashes=source_hashes,
        audio_sha256=audio_sha256,
        filename=source_filename if cache_is_mock else None,
        endpoint_hash=hashlib.sha256(base_url.encode()).hexdigest(),
        requested_model=validated_model,
        request_fields=outbound_fields,
        mock=cache_is_mock,
        language=language,
        format="verbatim",
        boost=boost_score if validated_model == DEFAULT_STT_MODEL else None,
        employers=list(employers),
        topic=topic or None,
        speaker_names=list(speaker_names) if speaker_names else None,
        previous_text=previous_text or None,
        mock_manifest_hash=manifest_hash,
    )


def compute_cache_key(audio_bytes: bytes, config: dict[str, Any]) -> str:
    return hashlib.sha256(audio_bytes + json.dumps(config, sort_keys=True).encode()).hexdigest()


def _valid_meta_str(value: object, *, max_len: int = MAX_METADATA_CHARS) -> bool:
    return (
        type(value) is str
        and bool(value.strip())
        and value == value.strip()
        and len(value) <= max_len
        and not any(ord(c) < 32 or ord(c) == 127 for c in value)
    )


def validate_cached_speech_record(
    record: object,
    *,
    expected_model: str,
    cache_is_mock: bool,
) -> dict[str, Any]:
    """
    Validate cached STT JSON schema, requested/observed model identity, and provenance.
    Raises EvaluationCacheError if tampered, malformed, or mismatched.
    """
    validated_expected = validate_stt_model(expected_model)
    if type(record) is not dict:
        raise EvaluationCacheError("invalid_cache_record_type")

    transcript = record.get("transcript")
    if type(transcript) is not str:
        raise EvaluationCacheError("invalid_cache_transcript")

    latency_ms = record.get("stt_latency_ms")
    if type(latency_ms) is not int or isinstance(latency_ms, bool) or latency_ms < 0:
        raise EvaluationCacheError("invalid_cache_latency")

    request_id = record.get("request_id")
    if (
        type(request_id) is not str
        or len(request_id) > MAX_METADATA_CHARS
        or any(ord(c) < 32 or ord(c) == 127 for c in request_id)
    ):
        raise EvaluationCacheError("invalid_cache_request_id")

    req_model = record.get("requested_model")
    if req_model != validated_expected:
        raise EvaluationCacheError("cache_requested_model_mismatch")

    observed_model = record.get("observed_model")
    provenance = record.get("model_provenance")
    detected_lang = record.get("detected_language_code")

    if detected_lang is not None and not _valid_meta_str(detected_lang, max_len=32):
        raise EvaluationCacheError("invalid_cache_detected_language")

    if cache_is_mock:
        if observed_model is not None or provenance != "mock_unverified":
            raise EvaluationCacheError("invalid_mock_cache_provenance")
    else:
        if provenance not in ALLOWED_LIVE_PROVENANCE:
            raise EvaluationCacheError("invalid_live_cache_provenance")
        if provenance == "verified_match":
            if observed_model != validated_expected or observed_model not in ALLOWED_STT_MODELS:
                raise EvaluationCacheError("cache_observed_model_mismatch")
        else:
            if observed_model is not None:
                raise EvaluationCacheError("cache_unverified_has_observed_model")

    return {
        "transcript": transcript,
        "stt_latency_ms": latency_ms,
        "request_id": request_id,
        "requested_model": req_model,
        "observed_model": observed_model,
        "model_provenance": provenance,
        "detected_language_code": detected_lang,
    }


def make_live_transport(
    client: httpx.AsyncClient,
    settings: Settings,
    *,
    max_run_attempts: int,
    initial_run_attempts: int = 0,
) -> tuple[Transport, BoundedEvalBudget, int]:
    """Construct persistent CallBudget and bounded evaluation transport for live mode only."""
    raw_budget = CallBudget(settings.data_dir / "usage.db", settings.credit_call_budget)
    initial_remaining = raw_budget.remaining
    bounded = BoundedEvalBudget(raw_budget, max_run_attempts, initial_used=initial_run_attempts)
    return Transport(client, bounded), bounded, initial_remaining
