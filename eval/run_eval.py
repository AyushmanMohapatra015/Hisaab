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
from app.evaluation.corpus import validate_corpus
from app.gnani.credits import CallBudget
from app.gnani.stt import STT
from app.gnani.stt_contract import (
    ALLOWED_STT_MODELS,
    DEFAULT_STT_MODEL,
    build_stt_form_data,
)
from app.gnani.transport import Transport
from app.nlu.parse import parse

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values, fraction):
    values = sorted(values)
    return values[min(len(values) - 1, round((len(values) - 1) * fraction))] if values else None


def signature(ops, fields):
    return [tuple(op.get(field) for field in fields) for op in ops]


async def run(args, *, settings: Settings | None = None, http_client: httpx.AsyncClient | None = None):
    cfg = settings.model_copy(deep=True) if settings is not None else Settings()
    if getattr(args, "model", None):
        if args.model != DEFAULT_STT_MODEL:
            cfg.model_fields_set.discard("stt_boost_score")
            cfg.stt_boost_score = None
        cfg.stt_model = args.model
    if getattr(args, "topic", None) is not None:
        cfg.stt_topic = args.topic
    cfg.validate_config()
    cache_only = bool(getattr(args, "cache_only", False))
    if args.live and cache_only:
        raise SystemExit("--live and --cache-only cannot be combined")
    if args.live and cfg.gnani_mock:
        raise SystemExit("--live requires GNANI_MOCK=0, credentials and an explicit HTTP-attempt budget")
    if not args.live:
        cfg.gnani_mock = True
    run_mode = "cache_only" if cache_only else ("live" if args.live else "mock")
    try:
        labels = validate_corpus(args.corpus)
    except ValueError as exc:
        raise SystemExit(f"{exc}; no provider calls made.") from None
    cache = Path("eval/cache")
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    live_misses = 0
    cache_hits = 0
    successful_clips = 0
    source_hashes = {
        name: file_hash(ROOT / name)
        for name in (
            "eval/run_eval.py",
            "backend/app/gnani/stt.py",
            "backend/app/gnani/stt_contract.py",
            "backend/app/audio/convert.py",
        )
    }
    label_hashes = {label.name: file_hash(label) for label in labels}
    budget = CallBudget(cfg.data_dir / "usage.db", cfg.credit_call_budget)
    initial_remaining = budget.remaining
    owns_client = http_client is None
    client = (
        httpx.AsyncClient(base_url=cfg.gnani_base_url, headers={"X-API-Key-ID": cfg.gnani_api_key})
        if owns_client
        else http_client
    )
    try:
        stt = STT(cfg, Transport(client, budget))
        for label in labels:
            item = json.loads(label.read_text(encoding="utf-8"))
            for variant in args.variants.split(","):
                if variant not in item["variants"]:
                    continue
                source = (label.parent / item["variants"][variant]).resolve()
                if not source.is_relative_to(args.corpus.resolve()):
                    raise ValueError("Corpus audio must stay inside its directory")
                employers_list = item.get("employers", [])
                speaker_names = tuple(item.get("speaker_names", ()))
                previous_text = item.get("previous_text", "")
                topic = item.get("topic", cfg.stt_topic)
                boost_explicit = "stt_boost_score" in cfg.model_fields_set and cfg.stt_boost_score is not None
                outbound_fields = build_stt_form_data(
                    model=cfg.stt_model,
                    language_code=cfg.stt_language,
                    mode="verbatim",
                    boost_score=cfg.stt_boost_score if cfg.stt_model == DEFAULT_STT_MODEL else None,
                    boost_score_explicit=boost_explicit,
                    employers=tuple(employers_list),
                    topic=topic,
                    speaker_names=speaker_names,
                    previous_text=previous_text,
                )
                audio_bytes = source.read_bytes()
                audio_sha256 = hashlib.sha256(audio_bytes).hexdigest()
                config = dict(
                    schema=3,
                    source_hashes=source_hashes,
                    audio_sha256=audio_sha256,
                    filename=source.name if cfg.gnani_mock else None,
                    endpoint_hash=hashlib.sha256(cfg.gnani_base_url.encode()).hexdigest(),
                    requested_model=cfg.stt_model,
                    request_fields=outbound_fields,
                    mock=cfg.gnani_mock,
                    language=cfg.stt_language,
                    format="verbatim",
                    boost=cfg.stt_boost_score if cfg.stt_model == DEFAULT_STT_MODEL else None,
                    employers=employers_list,
                    topic=topic or None,
                    speaker_names=list(speaker_names) if speaker_names else None,
                    previous_text=previous_text or None,
                    mock_manifest_hash=hashlib.sha256(cfg.mock_manifest.read_bytes()).hexdigest()
                    if cfg.gnani_mock and cfg.mock_manifest.exists()
                    else None,
                )
                key = hashlib.sha256(audio_bytes + json.dumps(config, sort_keys=True).encode()).hexdigest()
                cached = cache / f"{key}.json"
                if cached.exists():
                    speech = json.loads(cached.read_text(encoding="utf-8"))
                    cache_hit = True
                    cache_hits += 1
                else:
                    if cache_only:
                        raise SystemExit("Cache miss in --cache-only mode; no provider or fixture calls made")
                    if args.live and live_misses >= args.max_calls:
                        raise SystemExit("Local evaluation call limit reached; cached work preserved")
                    converted = cache / f"{key}.wav"
                    await convert_to_wav(source, converted)
                    result = await stt.transcribe(
                        converted.read_bytes(),
                        source.name,
                        employers=tuple(employers_list),
                        topic=topic,
                        speaker_names=speaker_names,
                        previous_text=previous_text,
                    )
                    live_misses += int(args.live)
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
                    cached.write_text(json.dumps(speech, ensure_ascii=False), encoding="utf-8")
                    cache_hit = False
                start = time.monotonic()
                result = parse(
                    speech["transcript"],
                    item.get("employers", []),
                    today=date.fromisoformat(item["reference_date"]),
                )
                truth = item["truth"]
                amounts = signature(result.ops, ["kind", "days", "rate_inr", "amount_inr"])
                amounts_truth = signature(truth["ops"], ["kind", "days", "rate_inr", "amount_inr"])
                employer_ok = signature(result.ops, ["employer"]) == signature(truth["ops"], ["employer"])
                full = (
                    result.intent == truth["intent"]
                    and result.ops == truth["ops"]
                    and result.query == truth.get("query")
                )
                flagged = bool(result.flags or result.missing or result.intent == "UNKNOWN")
                rows.append(
                    dict(
                        id=item["id"],
                        cache_key=key,
                        audio_sha256=audio_sha256,
                        requested_model=speech.get("requested_model", cfg.stt_model),
                        observed_model=speech.get("observed_model"),
                        model_provenance=speech.get(
                            "model_provenance",
                            "mock_unverified" if cfg.gnani_mock else "unknown_response_model",
                        ),
                        evaluation_config=config,
                        variant=variant,
                        intent=result.intent == truth["intent"],
                        amounts=amounts == amounts_truth,
                        employer=employer_ok,
                        readback=full,
                        unflagged=not full and not flagged,
                        clarification=flagged,
                        stt_ms=speech["stt_latency_ms"],
                        cache_hit=cache_hit,
                        parse_ms=round((time.monotonic() - start) * 1000, 2),
                        transcript=speech["transcript"],
                    )
                )
    finally:
        if owns_client:
            await client.aclose()
    if not rows:
        raise SystemExit("No requested variants found; no report generated.")
    transport_attempts_used = max(0, initial_remaining - budget.remaining)
    observed_models = sorted({r["observed_model"] for r in rows if r.get("observed_model")})
    all_verified = (
        bool(rows) and all(r.get("model_provenance") == "verified_match" for r in rows) and not cfg.gnani_mock
    )
    lines = [
        "# Isolated-utterance evaluation",
        "",
        f"Mode: {'CACHE_ONLY' if cache_only else ('LIVE' if args.live else 'MOCK — fixtures only')}.",
        f"Requested model: `{cfg.stt_model}` "
        f"(observed response model: `{', '.join(observed_models) if observed_models else 'unreported'}`).",
        "Read-back correctness is inferred from complete parse equality; no human confirmation is simulated.",
        "Latency is original STT latency only; it excludes upload, TTS and phone playback.",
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
        times = [r["stt_ms"] for r in group]
        lines.append(
            f"| {variant} | {len(group)} | "
            + " | ".join(percentages)
            + f" | {percentile(times, 0.5)}/{percentile(times, 0.95)} |"
        )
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
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    args.out.with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    metadata = dict(
        schema=2,
        created_at=datetime.now(UTC).isoformat(),
        run_mode=run_mode,
        mock=cfg.gnani_mock,
        cache_only=cache_only,
        requested_model=cfg.stt_model,
        observed_models=observed_models,
        provider_model_verified=all_verified,
        live_cache_misses=live_misses,
        successful_clips=successful_clips,
        cache_hits=cache_hits,
        transport_attempts_used=transport_attempts_used,
        timing_scope="stt_request_only_excluding_upload_conversion_tts_and_playback",
        labels=label_hashes,
        source_hashes=source_hashes,
        variants=args.variants.split(","),
        local_miss_limit=args.max_calls,
        note=(
            "Provider response verified requested model."
            if all_verified
            else "Configured model recorded; provider model identity unverified."
        ),
    )
    args.out.with_suffix(".meta.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Wrote {args.out}; {len(rows)} utterance variants; live cache misses {live_misses}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("eval/corpus"))
    parser.add_argument("--variants", default="clean,noise10,noise5,tel8k")
    parser.add_argument("--out", type=Path, default=Path("eval/report.md"))
    parser.add_argument("--max-calls", type=int, default=75, choices=range(1, 501))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--cache-only", action="store_true")
    parser.add_argument("--model", choices=sorted(ALLOWED_STT_MODELS), default=None)
    parser.add_argument("--topic", default=None)
    asyncio.run(run(parser.parse_args()))
