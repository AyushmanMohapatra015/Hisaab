"""Evaluate isolated labelled utterances. No live calls without --live and a local cap."""

import argparse
import asyncio
import hashlib
import json
import time
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
from app.audio.convert import convert_to_wav
from app.config import Settings
from app.evaluation.corpus import preflight_evaluation_plan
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
)
from app.gnani.errors import SpeechError
from app.gnani.stt import STT
from app.gnani.stt_contract import (
    ALLOWED_STT_MODELS,
    DEFAULT_STT_MODEL,
)
from app.nlu.parse import parse

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values, fraction):
    values = sorted(values)
    return values[min(len(values) - 1, round((len(values) - 1) * fraction))] if values else None


def signature(ops, fields):
    return [tuple(op.get(field) for field in fields) for op in ops]


def _validate_positive_cap(value: int, name: str, upper: int = 5000) -> int:
    if type(value) is not int or isinstance(value, bool) or not 1 <= value <= upper:
        raise ValueError(f"{name} must be an integer between 1 and {upper}")
    return value


async def run(args, *, settings: Settings | None = None, http_client: httpx.AsyncClient | None = None):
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
        target_model = getattr(args, "model", None) or base_cfg.stt_model
        cli_topic = getattr(args, "topic", None)
        cfg = base_cfg.model_copy_for_stt(target_model, topic=cli_topic)
        if args.live and (cfg.gnani_mock or not cfg.gnani_api_key or cfg.credit_call_budget <= 0):
            raise ValueError("--live requires GNANI_MOCK=0, credentials and an explicit HTTP-attempt budget")
        cfg.gnani_mock = cache_is_mock
        labels, selected_variants, plan_items = preflight_evaluation_plan(
            args.corpus,
            args.variants,
            (cfg.stt_model,),
            cfg,
            cli_topic=cli_topic,
        )
    except ValueError as exc:
        raise SystemExit(f"{exc}; no provider calls made.") from None

    cache = Path(getattr(args, "cache_dir", None) or Path("eval/cache"))
    cache.mkdir(parents=True, exist_ok=True)
    checkpoint_path = args.out.with_suffix(".checkpoint.json")
    resume_requested = bool(getattr(args, "resume", False))

    rows: list[dict] = []
    failures: list[dict] = []
    live_misses = 0
    cache_hits = 0
    successful_clips = 0
    attempted_clips = 0
    failed_clips = 0
    source_hashes = {
        name: file_hash(ROOT / name)
        for name in (
            "eval/run_eval.py",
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
    plan_signature = dict(
        schema=3,
        run_mode=run_mode,
        cache_source=cache_source,
        requested_model=cfg.stt_model,
        variants=selected_variants,
        labels=label_hashes,
        source_hashes=source_hashes,
        endpoint_hash=hashlib.sha256(cfg.gnani_base_url.encode()).hexdigest(),
        topic=cfg.stt_topic or None,
    )
    completed_by_unit: dict[str, dict] = {}
    prior_transport_attempts = 0
    plan_signature["request_fields"] = [plan["requests_by_model"] for plan in plan_items]
    plan_signature["audio_hashes"] = {
        str(plan["source_path"].relative_to(args.corpus.resolve())): file_hash(plan["source_path"])
        for plan in plan_items
    }
    plan_signature["mock_manifest_hash"] = (
        file_hash(cfg.mock_manifest) if cache_is_mock and cfg.mock_manifest.exists() else None
    )

    if resume_requested and checkpoint_path.exists():
        try:
            ckpt = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            if ckpt.get("plan_signature") != plan_signature:
                raise ValueError("Checkpoint plan_signature does not match current source/labels/config")
            for saved_row in ckpt.get("rows", []):
                unit_id = f"{saved_row['id']}::{saved_row['variant']}"
                completed_by_unit[unit_id] = saved_row
            rows = list(completed_by_unit.values())
            live_misses = int(ckpt.get("live_cache_misses", 0))
            cache_hits = int(ckpt.get("cache_hits", 0))
            successful_clips = int(ckpt.get("successful_clips", 0))
            attempted_clips = int(ckpt.get("attempted_clips", 0))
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
            httpx.AsyncClient(base_url=cfg.gnani_base_url, headers={"X-API-Key-ID": cfg.gnani_api_key})
            if owns_client
            else http_client
        )
        transport, bounded_budget, initial_remaining = make_live_transport(
            client,
            cfg,
            max_run_attempts=max_attempts,
            initial_run_attempts=prior_transport_attempts,
        )
        stt = STT(cfg, transport)
    else:
        stt = STT(cfg, OfflineBlockedTransport())

    run_status = "completed"
    abort_reason: str | None = None

    def current_transport_attempts() -> int:
        if bounded_budget is not None:
            return bounded_budget.run_attempts_used
        return prior_transport_attempts

    def save_checkpoint(status: str) -> None:
        atomic_write_json(
            checkpoint_path,
            dict(
                schema=3,
                updated_at=datetime.now(UTC).isoformat(),
                status=status,
                plan_signature=plan_signature,
                live_cache_misses=live_misses,
                cache_hits=cache_hits,
                successful_clips=successful_clips,
                attempted_clips=attempted_clips,
                failed_clips=failed_clips,
                transport_attempts_used=current_transport_attempts(),
                rows=rows,
                failures=failures,
            ),
        )

    def emit_metadata(status: str, reason: str | None = None) -> None:
        observed_models = sorted({r["observed_model"] for r in rows if r.get("observed_model")})
        all_verified = (
            status == "completed"
            and bool(rows)
            and len(rows) == len(plan_items)
            and all(r.get("model_provenance") == "verified_match" for r in rows)
            and not cache_is_mock
        )
        metadata = dict(
            schema=3,
            created_at=datetime.now(UTC).isoformat(),
            status=status,
            abort_reason=reason,
            run_mode=run_mode,
            cache_source=cache_source,
            mock=cache_is_mock,
            cache_only=cache_only,
            requested_model=cfg.stt_model,
            observed_models=observed_models,
            provider_model_verified=all_verified,
            planned_clips=len(plan_items),
            completed_rows=len(rows),
            attempted_clips=attempted_clips,
            successful_clips=successful_clips,
            failed_clips=failed_clips,
            cache_hits=cache_hits,
            live_cache_misses=live_misses,
            transport_attempts_used=current_transport_attempts(),
            persistent_budget_used=(
                max(0, initial_remaining - bounded_budget.underlying.remaining)
                if bounded_budget is not None
                else 0
            ),
            timing_scope=(
                "mock_fixture_zero_ms_excluded_from_provider_latency"
                if cache_is_mock
                else "http_post_round_trip_including_upload_retries_and_waits"
            ),
            labels=label_hashes,
            source_hashes=source_hashes,
            variants=selected_variants,
            local_miss_limit=max_calls,
            local_attempt_limit=max_attempts,
            failures=failures,
            note=(
                "Provider response verified requested model across all planned clips."
                if all_verified
                else "Configured model recorded; provider model identity unverified or run incomplete."
            ),
        )
        atomic_write_json(args.out.with_suffix(".meta.json"), metadata)
        atomic_write_json(args.out.with_suffix(".json"), rows)

    try:
        for plan in plan_items:
            item = plan["item"]
            ctx = plan["context"]
            variant = plan["variant"]
            unit_id = f"{item['id']}::{variant}"
            if unit_id in completed_by_unit:
                continue
            source = plan["source_path"]
            employers_list = list(ctx["employers"])
            speaker_names = ctx["speaker_names"]
            previous_text = ctx["previous_text"]
            outbound_fields = plan["requests_by_model"][cfg.stt_model]
            effective_topic = outbound_fields.get("topic", "")
            audio_bytes = source.read_bytes()
            audio_sha256 = hashlib.sha256(audio_bytes).hexdigest()
            config = build_cache_config(
                source_hashes=source_hashes,
                audio_sha256=audio_sha256,
                source_filename=source.name,
                base_url=cfg.gnani_base_url,
                requested_model=cfg.stt_model,
                outbound_fields=outbound_fields,
                cache_is_mock=cache_is_mock,
                language=cfg.stt_language,
                boost_score=(cfg.effective_v25_boost_score() if cfg.stt_model == DEFAULT_STT_MODEL else None),
                employers=employers_list,
                topic=effective_topic,
                speaker_names=speaker_names,
                previous_text=previous_text,
                mock_manifest=cfg.mock_manifest,
            )
            key = compute_cache_key(audio_bytes, config)
            cached = cache / f"{key}.json"
            if cached.exists():
                try:
                    speech = json.loads(cached.read_text(encoding="utf-8"))
                except (ValueError, json.JSONDecodeError, EvaluationCacheError) as exc:
                    failed_clips += 1
                    reason_code = exc.args[0] if exc.args else "invalid_cache_record"
                    failures.append(dict(id=item["id"], variant=variant, error=str(reason_code)))
                    run_status = "failed"
                    abort_reason = f"Invalid cached record for {item['id']} ({variant}): {reason_code}"
                    save_checkpoint(run_status)
                    emit_metadata(run_status, abort_reason)
                    raise SystemExit(abort_reason) from None
                cache_hit = True
                cache_hits += 1
            else:
                if cache_only:
                    failed_clips += 1
                    failures.append(dict(id=item["id"], variant=variant, error="cache_miss"))
                    run_status = "failed"
                    abort_reason = "Cache miss in --cache-only mode; no provider or fixture calls made"
                    save_checkpoint(run_status)
                    emit_metadata(run_status, abort_reason)
                    raise SystemExit(abort_reason)
                if args.live and live_misses >= max_calls:
                    run_status = "cap_exhausted"
                    abort_reason = "Local evaluation call limit reached; cached work preserved"
                    save_checkpoint(run_status)
                    emit_metadata(run_status, abort_reason)
                    raise SystemExit(abort_reason)
                converted = cache / f"{key}.wav"
                await convert_to_wav(source, converted)
                attempted_clips += 1
                try:
                    result = await stt.transcribe(
                        converted.read_bytes(),
                        source.name,
                        employers=tuple(employers_list),
                        topic=effective_topic,
                        speaker_names=speaker_names,
                        previous_text=previous_text,
                    )
                except (SpeechError, RunAttemptLimitReached) as exc:
                    failed_clips += 1
                    failures.append(dict(id=item["id"], variant=variant, error=exc.code))
                    run_status = (
                        "cap_exhausted"
                        if exc.code in {"eval_attempt_limit_reached", "call_budget_exhausted"}
                        else "failed"
                    )
                    abort_reason = f"STT failed on {item['id']} ({variant}): {exc.code}"
                    save_checkpoint(run_status)
                    emit_metadata(run_status, abort_reason)
                    raise SystemExit(abort_reason) from None
                live_misses += int(bool(args.live))
                successful_clips += 1
                speech = dict(
                    transcript=result.text,
                    stt_latency_ms=result.latency_ms,
                    request_id=result.request_id,
                    requested_model=result.requested_model,
                    observed_model=result.observed_model,
                    model_provenance=result.model_provenance,
                    detected_language_code=result.detected_language_code,
                )
                atomic_write_json(cached, speech)
                cache_hit = False
            start = time.monotonic()
            parsed = parse(
                speech["transcript"],
                employers_list,
                today=date.fromisoformat(item["reference_date"]),
            )
            truth = item["truth"]
            amounts = signature(parsed.ops, ["kind", "days", "rate_inr", "amount_inr"])
            amounts_truth = signature(truth["ops"], ["kind", "days", "rate_inr", "amount_inr"])
            employer_ok = signature(parsed.ops, ["employer"]) == signature(truth["ops"], ["employer"])
            full = (
                parsed.intent == truth["intent"]
                and parsed.ops == truth["ops"]
                and parsed.query == truth.get("query")
            )
            flagged = bool(parsed.flags or parsed.missing or parsed.intent == "UNKNOWN")
            timing_origin = (
                "mock_excluded" if cache_is_mock else ("cached_historical" if cache_hit else "live_measured")
            )
            rows.append(
                dict(
                    id=item["id"],
                    cache_key=key,
                    audio_sha256=audio_sha256,
                    cache_source=cache_source,
                    requested_model=speech["requested_model"],
                    observed_model=speech["observed_model"],
                    model_provenance=speech["model_provenance"],
                    timing_origin=timing_origin,
                    evaluation_config=config,
                    variant=variant,
                    intent=parsed.intent == truth["intent"],
                    amounts=amounts == amounts_truth,
                    employer=employer_ok,
                    readback=full,
                    unflagged=not full and not flagged,
                    clarification=flagged,
                    stt_ms=None if cache_is_mock else speech["stt_latency_ms"],
                    raw_stt_ms=speech["stt_latency_ms"],
                    cache_hit=cache_hit,
                    parse_ms=round((time.monotonic() - start) * 1000, 2),
                    transcript=speech["transcript"],
                )
            )
            save_checkpoint("in_progress")
    except (KeyboardInterrupt, asyncio.CancelledError):
        run_status = "cancelled"
        abort_reason = "interrupted"
        save_checkpoint(run_status)
        emit_metadata(run_status, abort_reason)
        raise
    finally:
        if owns_client and client is not None:
            await client.aclose()
    observed_models = sorted({r["observed_model"] for r in rows if r.get("observed_model")})
    lines = [
        "# Isolated-utterance evaluation",
        "",
        f"Mode: {'CACHE_ONLY (' + cache_source.upper() + ')' if cache_only else ('LIVE' if args.live else 'MOCK — fixtures only')}.",  # noqa: E501 -- report text kept as a contiguous literal
        f"Requested model: `{cfg.stt_model}` "
        f"(observed response model: `{', '.join(observed_models) if observed_models else 'unreported'}`).",
        "Diagnostic parse equality only: does not prove spoken read-back or production financial gate execution.",  # noqa: E501 -- report text kept as a contiguous literal
        "Live STT timing wraps the HTTP POST call (including upload transfer, retries and waits); "
        "cached timings are historical and mock timings are excluded (N/A).",
        "",
        "| Variant | N | Intent % | Amounts % | Employer % | Read-back % | "
        "Wrong/unflagged % | Clarify % | STT p50/p95 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for variant in sorted({r["variant"] for r in rows}):
        group = [r for r in rows if r["variant"] == variant]
        percentages = [
            f"{100 * sum(r[k] for r in group) / len(group):.1f}"
            for k in ("intent", "amounts", "employer", "readback", "unflagged", "clarification")
        ]
        live_times = [r["stt_ms"] for r in group if r.get("stt_ms") is not None]
        latency_cell = (
            f"{percentile(live_times, 0.5)}/{percentile(live_times, 0.95)}" if live_times else "N/A (mock)"
        )
        lines.append(f"| {variant} | {len(group)} | " + " | ".join(percentages) + f" | {latency_cell} |")
    lines += ["", "## Up to fifteen parse failures", ""]
    for row in sorted((r for r in rows if not r["readback"]), key=lambda r: not r["unflagged"])[:15]:
        # Reports contain only synthetic/consented transcripts and must be reviewed before publishing.
        lines.append(
            f"- {row['id']} ({row['variant']}), unflagged={row['unflagged']}: "
            + row["transcript"].replace("\n", " ")
        )
    lines += [
        "",
        "Boosting/language comparisons need separate labelled runs. "
        "Dual-pass and conversation evaluation remain pending.",
    ]
    atomic_write_text(args.out, "\n".join(lines) + "\n")
    save_checkpoint("completed")
    emit_metadata("completed", None)
    print(f"Wrote {args.out}; {len(rows)} utterance variants; live cache misses {live_misses}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("eval/corpus"))
    parser.add_argument("--variants", default="clean,noise10,noise5,tel8k")
    parser.add_argument("--out", type=Path, default=Path("eval/report.md"))
    parser.add_argument("--cache-dir", type=Path, default=Path("eval/cache"))
    parser.add_argument("--max-calls", type=int, default=75, choices=range(1, 501))
    parser.add_argument("--max-attempts", type=int, default=None)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--cache-only", action="store_true")
    parser.add_argument("--cache-source", choices=sorted(ALLOWED_CACHE_SOURCES), default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--model", choices=sorted(ALLOWED_STT_MODELS), default=None)
    parser.add_argument("--topic", default=None)
    asyncio.run(run(parser.parse_args()))
