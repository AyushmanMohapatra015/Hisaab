"""Bounded paired evaluation CLI comparing prisma-v2.5 and prisma-v3.0 on identical corpus pairs."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from app.audio.convert import convert_to_wav
from app.config import Settings
from app.evaluation.compare import (
    COMPARE_MODELS,
    evaluate_transcript_against_truth,
    format_comparison_markdown,
    summarize_paired_comparison,
)
from app.evaluation.corpus import parse_variant_selection, validate_corpus, validate_corpus_item_context
from app.evaluation.runtime import (
    ALLOWED_CACHE_SOURCES,
    EvaluationCacheError,
    OfflineBlockedTransport,
    RunAttemptLimitReached,
    atomic_write_json,
    atomic_write_text,
    build_cache_config,
    compute_cache_key,
    make_live_transport,
    resolve_cache_source,
    validate_cached_speech_record,
)
from app.gnani.errors import SpeechError
from app.gnani.stt import STT
from app.gnani.stt_contract import DEFAULT_STT_MODEL, build_stt_form_data

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_positive_cap(value: int, name: str, upper: int = 5000) -> int:
    if type(value) is not int or isinstance(value, bool) or not 1 <= value <= upper:
        raise ValueError(f"{name} must be an integer between 1 and {upper}")
    return value


def preflight_paired_plan(
    corpus_dir: Path,
    variants_arg: str,
    base_cfg: Settings,
    *,
    v3_topic: str | None = None,
) -> tuple[list[Path], list[str], dict[str, Settings], list[dict[str, Any]]]:
    """
    Validate every label, variant, and both models' final outbound request contexts before any work begins.
    Never silently clears an explicitly configured STT_BOOST_SCORE.
    """
    labels = validate_corpus(corpus_dir)
    selected_variants = parse_variant_selection(variants_arg)
    boost_explicit = "stt_boost_score" in base_cfg.model_fields_set and base_cfg.stt_boost_score is not None
    if boost_explicit:
        raise ValueError(
            "Explicit STT_BOOST_SCORE cannot be applied to prisma-v3.0 in paired comparison; "
            "configure STT_V25_BOOST_SCORE for prisma-v2.5 instead of setting STT_BOOST_SCORE"
        )
    if base_cfg.stt_topic:
        raise ValueError(
            "Global STT_TOPIC is unsupported on prisma-v2.5; use --v3-topic or label context selectively"
        )

    cfgs = {
        DEFAULT_STT_MODEL: base_cfg.model_copy_for_stt(DEFAULT_STT_MODEL),
        COMPARE_MODELS[1]: base_cfg.model_copy_for_stt(COMPARE_MODELS[1], topic=v3_topic),
    }

    root = corpus_dir.resolve()
    plan_pairs: list[dict[str, Any]] = []
    for label_path in labels:
        raw = json.loads(label_path.read_text(encoding="utf-8"))
        ctx = validate_corpus_item_context(raw)
        variants_map = raw["variants"]
        for variant in selected_variants:
            if variant not in variants_map:
                raise ValueError(
                    f"Requested variant {variant!r} is missing in corpus label {label_path.name}"
                )
            source_path = (label_path.parent / variants_map[variant]).resolve()
            if not source_path.is_relative_to(root):
                raise ValueError("Corpus audio must stay inside its directory")

            requests_by_model: dict[str, dict[str, str]] = {}
            context_summary_by_model: dict[str, dict[str, Any]] = {}
            for model in COMPARE_MODELS:
                m_cfg = cfgs[model]
                eff_topic = (
                    v3_topic
                    if (model != DEFAULT_STT_MODEL and v3_topic is not None)
                    else (ctx["topic"] if model != DEFAULT_STT_MODEL else ctx["topic"])
                )
                outbound = build_stt_form_data(
                    model=model,
                    language_code=m_cfg.stt_language,
                    mode="verbatim",
                    boost_score=(m_cfg.effective_v25_boost_score() if model == DEFAULT_STT_MODEL else None),
                    boost_score_explicit=boost_explicit,
                    employers=ctx["employers"],
                    topic=eff_topic,
                    speaker_names=ctx["speaker_names"],
                    previous_text=ctx["previous_text"],
                )
                requests_by_model[model] = outbound
                context_summary_by_model[model] = {
                    "employers": list(ctx["employers"]),
                    "boost_score": (
                        m_cfg.effective_v25_boost_score() if model == DEFAULT_STT_MODEL else None
                    ),
                    "topic": eff_topic or None,
                    "speaker_names": list(ctx["speaker_names"]) if ctx["speaker_names"] else None,
                    "previous_text": ctx["previous_text"] or None,
                    "outbound_fields": outbound,
                }

            plan_pairs.append(
                {
                    "label_path": label_path,
                    "label_name": label_path.name,
                    "item": raw,
                    "context": ctx,
                    "variant": variant,
                    "source_path": source_path,
                    "requests_by_model": requests_by_model,
                    "context_summary_by_model": context_summary_by_model,
                }
            )
    return labels, selected_variants, cfgs, plan_pairs


async def run_comparison(
    args,
    *,
    settings: Settings | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    base_cfg = settings.model_copy(deep=True) if settings is not None else Settings()
    try:
        max_calls = _validate_positive_cap(int(getattr(args, "max_calls", 75)), "--max-calls", 500)
        max_attempts_raw = getattr(args, "max_attempts", None)
        max_attempts = (
            _validate_positive_cap(int(max_attempts_raw), "--max-attempts", 1500)
            if max_attempts_raw is not None
            else max_calls * 3
        )
        cache_only = bool(getattr(args, "cache_only", False))
        cache_source_arg = getattr(args, "cache_source", None)
        run_mode, cache_source, cache_is_mock = resolve_cache_source(
            live=bool(args.live),
            cache_only=cache_only,
            cache_source_arg=cache_source_arg,
            default_mock=base_cfg.gnani_mock,
        )
        if args.live and (
            base_cfg.gnani_mock or not base_cfg.gnani_api_key or base_cfg.credit_call_budget <= 0
        ):
            raise ValueError("--live requires GNANI_MOCK=0, credentials and an explicit HTTP-attempt budget")
        v3_topic = getattr(args, "v3_topic", None)
        labels, selected_variants, cfgs, plan_pairs = preflight_paired_plan(
            args.corpus,
            args.variants,
            base_cfg,
            v3_topic=v3_topic,
        )
        for m_cfg in cfgs.values():
            m_cfg.gnani_mock = cache_is_mock
    except ValueError as exc:
        raise SystemExit(f"{exc}; no provider calls made.") from None

    cache = Path(getattr(args, "cache_dir", None) or Path("eval/cache"))
    cache.mkdir(parents=True, exist_ok=True)
    checkpoint_path = args.out.with_suffix(".checkpoint.json")
    resume_requested = bool(getattr(args, "resume", False))

    source_hashes = {
        name: file_hash(ROOT / name)
        for name in (
            "eval/compare_models.py",
            "backend/app/evaluation/compare.py",
            "backend/app/evaluation/corpus.py",
            "backend/app/evaluation/runtime.py",
            "backend/app/gnani/stt.py",
            "backend/app/gnani/stt_contract.py",
            "backend/app/audio/convert.py",
            "backend/app/config.py",
            "backend/app/nlu/parse.py",
            "backend/app/nlu/normalize.py",
            "backend/app/nlu/numbers_hi.py",
            "backend/app/nlu/employers.py",
        )
    }
    label_hashes = {label.name: file_hash(label) for label in labels}
    plan_signature = {
        "schema": 1,
        "models": list(COMPARE_MODELS),
        "run_mode": run_mode,
        "cache_source": cache_source,
        "variants": selected_variants,
        "v3_topic": v3_topic,
        "v25_boost": cfgs[DEFAULT_STT_MODEL].effective_v25_boost_score(),
        "labels": label_hashes,
        "source_hashes": source_hashes,
        "endpoint_hash": hashlib.sha256(base_cfg.gnani_base_url.encode()).hexdigest(),
    }

    pair_rows_by_key: dict[str, dict[str, Any]] = {}
    live_misses = 0
    cache_hits = 0
    successful_clips = 0
    attempted_clips = 0
    failed_clips = 0
    prior_transport_attempts = 0

    plan_signature["audio_hashes"] = {
        str(plan["source_path"].relative_to(args.corpus.resolve())): file_hash(plan["source_path"])
        for plan in plan_pairs
    }
    plan_signature["mock_manifest_hash"] = (
        file_hash(base_cfg.mock_manifest) if cache_is_mock and base_cfg.mock_manifest.exists() else None
    )

    if resume_requested and checkpoint_path.exists():
        try:
            ckpt = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            if ckpt.get("plan_signature") != plan_signature:
                raise ValueError("Checkpoint plan_signature does not match current source/labels/config")
            for saved in ckpt.get("pair_rows", []):
                pair_rows_by_key[f"{saved['id']}::{saved['variant']}"] = saved
            live_misses = int(ckpt.get("live_cache_misses", 0))
            cache_hits = int(ckpt.get("cache_hits", 0))
            successful_clips = int(ckpt.get("successful_clips", 0))
            attempted_clips = int(ckpt.get("attempted_clips", 0))
            failed_clips = int(ckpt.get("failed_clips", 0))
            prior_transport_attempts = int(ckpt.get("transport_attempts_used", 0))
        except (ValueError, KeyError, TypeError) as exc:
            raise SystemExit(f"Incompatible resume checkpoint: {exc}") from None

    owns_client = False
    client: httpx.AsyncClient | None = None
    bounded_budget = None
    initial_remaining = 0
    if run_mode == "live":
        owns_client = http_client is None
        client = (
            httpx.AsyncClient(
                base_url=base_cfg.gnani_base_url,
                headers={"X-API-Key-ID": base_cfg.gnani_api_key},
            )
            if owns_client
            else http_client
        )
        transport, bounded_budget, initial_remaining = make_live_transport(
            client,
            base_cfg,
            max_run_attempts=max_attempts,
            initial_run_attempts=prior_transport_attempts,
        )
        stt_by_model = {m: STT(cfgs[m], transport) for m in COMPARE_MODELS}
    else:
        stt_by_model = {m: STT(cfgs[m], OfflineBlockedTransport()) for m in COMPARE_MODELS}

    def current_transport_attempts() -> int:
        if bounded_budget is not None:
            return bounded_budget.run_attempts_used
        return prior_transport_attempts

    def ordered_pair_rows() -> list[dict[str, Any]]:
        result = []
        for plan in plan_pairs:
            unit_key = f"{plan['item']['id']}::{plan['variant']}"
            if unit_key in pair_rows_by_key:
                result.append(pair_rows_by_key[unit_key])
            else:
                ctx = plan["context"]
                result.append(
                    {
                        "id": plan["item"]["id"],
                        "variant": plan["variant"],
                        "reference_date": plan["item"]["reference_date"],
                        "audio_sha256": file_hash(plan["source_path"]),
                        "speaker_id": ctx["speaker_id"],
                        "device_label": ctx["device_label"],
                        "speech_type": ctx["speech_type"],
                        "consent_recorded": ctx["consent_recorded"],
                        "request_context": plan["context_summary_by_model"],
                        "models": {m: {"status": "not_run", "requested_model": m} for m in COMPARE_MODELS},
                    }
                )
        return result

    def persist_state(status: str, abort_reason: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        current_rows = ordered_pair_rows()
        summary = summarize_paired_comparison(current_rows)
        metadata = {
            "schema": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "status": status,
            "abort_reason": abort_reason,
            "run_mode": run_mode,
            "cache_source": cache_source,
            "mock": cache_is_mock,
            "cache_only": cache_only,
            "models": list(COMPARE_MODELS),
            "expected_pairs": len(plan_pairs),
            "complete_pairs": summary["overall"]["complete_pairs"],
            "attempted_clips": attempted_clips,
            "successful_clips": successful_clips,
            "failed_clips": failed_clips,
            "cache_hits": cache_hits,
            "live_cache_misses": live_misses,
            "transport_attempts_used": current_transport_attempts(),
            "persistent_budget_used": (
                max(0, initial_remaining - bounded_budget.underlying.remaining)
                if bounded_budget is not None
                else 0
            ),
            "local_miss_limit": max_calls,
            "local_attempt_limit": max_attempts,
            "variants": selected_variants,
            "labels": label_hashes,
            "source_hashes": source_hashes,
            "timing_scope": (
                "mock_fixture_zero_ms_excluded_from_provider_latency"
                if cache_is_mock
                else "http_post_round_trip_including_upload_retries_and_waits"
            ),
        }
        atomic_write_json(
            checkpoint_path,
            {
                "schema": 1,
                "status": status,
                "plan_signature": plan_signature,
                "live_cache_misses": live_misses,
                "cache_hits": cache_hits,
                "successful_clips": successful_clips,
                "attempted_clips": attempted_clips,
                "failed_clips": failed_clips,
                "transport_attempts_used": current_transport_attempts(),
                "pair_rows": list(pair_rows_by_key.values()),
            },
        )
        atomic_write_json(
            args.out.with_suffix(".json"),
            {"metadata": metadata, "summary": summary, "pairs": current_rows},
        )
        atomic_write_json(args.out.with_suffix(".meta.json"), metadata)
        atomic_write_text(args.out, format_comparison_markdown(summary, metadata))
        return metadata, summary

    run_status = "completed"
    abort_reason: str | None = None

    try:
        for plan in plan_pairs:
            item = plan["item"]
            ctx = plan["context"]
            variant = plan["variant"]
            unit_key = f"{item['id']}::{variant}"
            source_path = plan["source_path"]
            audio_bytes = source_path.read_bytes()
            audio_sha256 = hashlib.sha256(audio_bytes).hexdigest()

            pair_entry = pair_rows_by_key.get(
                unit_key,
                {
                    "id": item["id"],
                    "variant": variant,
                    "reference_date": item["reference_date"],
                    "audio_sha256": audio_sha256,
                    "speaker_id": ctx["speaker_id"],
                    "device_label": ctx["device_label"],
                    "speech_type": ctx["speech_type"],
                    "consent_recorded": ctx["consent_recorded"],
                    "request_context": plan["context_summary_by_model"],
                    "models": {},
                },
            )
            pair_rows_by_key[unit_key] = pair_entry

            for model in COMPARE_MODELS:
                existing_leg = pair_entry["models"].get(model)
                if existing_leg and existing_leg.get("status") == "ok":
                    continue

                m_cfg = cfgs[model]
                outbound_fields = plan["requests_by_model"][model]
                eff_topic = outbound_fields.get("topic", "")
                config = build_cache_config(
                    source_hashes=source_hashes,
                    audio_sha256=audio_sha256,
                    source_filename=source_path.name,
                    base_url=m_cfg.gnani_base_url,
                    requested_model=model,
                    outbound_fields=outbound_fields,
                    cache_is_mock=cache_is_mock,
                    language=m_cfg.stt_language,
                    boost_score=(m_cfg.effective_v25_boost_score() if model == DEFAULT_STT_MODEL else None),
                    employers=list(ctx["employers"]),
                    topic=eff_topic,
                    speaker_names=ctx["speaker_names"],
                    previous_text=ctx["previous_text"],
                    mock_manifest=m_cfg.mock_manifest,
                )
                key = compute_cache_key(audio_bytes, config)
                cached = cache / f"{key}.json"

                if cached.exists():
                    try:
                        speech = validate_cached_speech_record(
                            json.loads(cached.read_text(encoding="utf-8")),
                            expected_model=model,
                            cache_is_mock=cache_is_mock,
                        )
                    except (ValueError, json.JSONDecodeError, EvaluationCacheError) as exc:
                        failed_clips += 1
                        code = str(exc.args[0]) if exc.args else "invalid_cache_record"
                        pair_entry["models"][model] = {
                            "status": ("stt_model_mismatch" if "mismatch" in code else "provider_error"),
                            "error_code": code,
                            "cache_key": key,
                            "requested_model": model,
                        }
                        run_status = "failed"
                        abort_reason = f"Invalid cache record for {item['id']} ({variant}, {model}): {code}"
                        persist_state(run_status, abort_reason)
                        raise SystemExit(abort_reason) from None
                    cache_hit = True
                    cache_hits += 1
                else:
                    if cache_only:
                        failed_clips += 1
                        pair_entry["models"][model] = {
                            "status": "missing_cache",
                            "error_code": "cache_miss",
                            "cache_key": key,
                            "requested_model": model,
                        }
                        continue
                    if args.live and live_misses >= max_calls:
                        run_status = "cap_exhausted"
                        abort_reason = "Shared evaluation call limit reached; partial progress preserved"
                        persist_state(run_status, abort_reason)
                        raise SystemExit(abort_reason)

                    converted = cache / f"{key}.wav"
                    await convert_to_wav(source_path, converted)
                    attempted_clips += 1
                    try:
                        res = await stt_by_model[model].transcribe(
                            converted.read_bytes(),
                            source_path.name,
                            employers=ctx["employers"],
                            topic=eff_topic,
                            speaker_names=ctx["speaker_names"],
                            previous_text=ctx["previous_text"],
                        )
                    except (SpeechError, RunAttemptLimitReached) as exc:
                        failed_clips += 1
                        leg_status = (
                            "stt_model_mismatch" if exc.code == "stt_model_mismatch" else "provider_error"
                        )
                        pair_entry["models"][model] = {
                            "status": leg_status,
                            "error_code": exc.code,
                            "cache_key": key,
                            "requested_model": model,
                        }
                        if exc.code in {"eval_attempt_limit_reached", "call_budget_exhausted"}:
                            run_status = "cap_exhausted"
                            abort_reason = (
                                f"Attempt budget exhausted on {item['id']} ({variant}, {model}): {exc.code}"
                            )
                            persist_state(run_status, abort_reason)
                            raise SystemExit(abort_reason) from None
                        continue

                    live_misses += int(bool(args.live))
                    successful_clips += 1
                    speech = {
                        "transcript": res.text,
                        "stt_latency_ms": res.latency_ms,
                        "request_id": res.request_id,
                        "requested_model": res.requested_model,
                        "observed_model": res.observed_model,
                        "model_provenance": res.model_provenance,
                        "detected_language_code": res.detected_language_code,
                    }
                    atomic_write_json(cached, speech)
                    cache_hit = False

                metrics = evaluate_transcript_against_truth(
                    speech["transcript"],
                    employers=list(ctx["employers"]),
                    reference_date=item["reference_date"],
                    truth=item["truth"],
                )
                timing_origin = (
                    "mock_excluded"
                    if cache_is_mock
                    else ("cached_historical" if cache_hit else "live_measured")
                )
                pair_entry["models"][model] = {
                    "status": "ok",
                    "cache_key": key,
                    "cache_hit": cache_hit,
                    "cache_source": cache_source,
                    "mock": cache_is_mock,
                    "requested_model": speech["requested_model"],
                    "observed_model": speech["observed_model"],
                    "model_provenance": speech["model_provenance"],
                    "detected_language_code": speech["detected_language_code"],
                    "timing_origin": timing_origin,
                    "stt_ms": None if cache_is_mock else speech["stt_latency_ms"],
                    "raw_stt_ms": speech["stt_latency_ms"],
                    "transcript": speech["transcript"],
                    "metrics": metrics,
                }
            persist_state("in_progress", None)
    except (KeyboardInterrupt, asyncio.CancelledError):
        persist_state("cancelled", "interrupted")
        raise
    finally:
        if owns_client and client is not None:
            await client.aclose()

    any_failures = any(
        leg.get("status") != "ok" for row in ordered_pair_rows() for leg in row["models"].values()
    )
    final_status = "completed_with_failures" if any_failures else "completed"
    metadata, summary = persist_state(final_status, None)
    if cache_only and any(
        leg.get("status") == "missing_cache" for row in ordered_pair_rows() for leg in row["models"].values()
    ):
        raise SystemExit("Cache miss in --cache-only paired comparison; partial report written")
    return {"metadata": metadata, "summary": summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("eval/corpus"))
    parser.add_argument("--variants", default="clean,noise10,noise5,tel8k")
    parser.add_argument("--out", type=Path, default=Path("eval/comparison.md"))
    parser.add_argument("--cache-dir", type=Path, default=Path("eval/cache"))
    parser.add_argument("--max-calls", type=int, default=75, choices=range(1, 501))
    parser.add_argument("--max-attempts", type=int, default=None)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--cache-only", action="store_true")
    parser.add_argument("--cache-source", choices=sorted(ALLOWED_CACHE_SOURCES), default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--v3-topic", default=None)
    asyncio.run(run_comparison(parser.parse_args()))
