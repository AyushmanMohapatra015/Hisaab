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


async def run(args):
    cfg = Settings()
    if args.live and cfg.gnani_mock:
        raise SystemExit("--live requires GNANI_MOCK=0, credentials and an explicit HTTP-attempt budget")
    if not args.live:
        cfg.gnani_mock = True
    try:
        labels = validate_corpus(args.corpus)
    except ValueError as exc:
        raise SystemExit(f"{exc}; no provider calls made.") from None
    cache = Path("eval/cache")
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    live_misses = 0
    source_hashes = {
        name: file_hash(ROOT / name)
        for name in ("eval/run_eval.py", "backend/app/gnani/stt.py", "backend/app/audio/convert.py")
    }
    label_hashes = {label.name: file_hash(label) for label in labels}
    async with httpx.AsyncClient(
        base_url=cfg.gnani_base_url, headers={"X-API-Key-ID": cfg.gnani_api_key}
    ) as client:
        stt = STT(cfg, Transport(client, CallBudget(cfg.data_dir / "usage.db", cfg.credit_call_budget)))
        for label in labels:
            item = json.loads(label.read_text(encoding="utf-8"))
            for variant in args.variants.split(","):
                if variant not in item["variants"]:
                    continue
                source = (label.parent / item["variants"][variant]).resolve()
                if not source.is_relative_to(args.corpus.resolve()):
                    raise ValueError("Corpus audio must stay inside its directory")
                config = dict(
                    schema=2,
                    source_hashes=source_hashes,
                    filename=source.name if cfg.gnani_mock else None,
                    endpoint_hash=hashlib.sha256(cfg.gnani_base_url.encode()).hexdigest(),
                    requested_model="default-prisma-v2.5",
                    mock=cfg.gnani_mock,
                    language=cfg.stt_language,
                    format="verbatim",
                    boost=cfg.stt_boost_score,
                    employers=item.get("employers", []),
                    mock_manifest_hash=hashlib.sha256(cfg.mock_manifest.read_bytes()).hexdigest()
                    if cfg.gnani_mock and cfg.mock_manifest.exists()
                    else None,
                )
                key = hashlib.sha256(
                    source.read_bytes() + json.dumps(config, sort_keys=True).encode()
                ).hexdigest()
                cached = cache / f"{key}.json"
                if cached.exists():
                    speech = json.loads(cached.read_text(encoding="utf-8"))
                    cache_hit = True
                else:
                    if args.live and live_misses >= args.max_calls:
                        raise SystemExit("Local evaluation call limit reached; cached work preserved")
                    converted = cache / f"{key}.wav"
                    await convert_to_wav(source, converted)
                    result = await stt.transcribe(
                        converted.read_bytes(), source.name, employers=tuple(item.get("employers", []))
                    )
                    live_misses += int(args.live)
                    speech = dict(
                        transcript=result.text, stt_latency_ms=result.latency_ms, request_id=result.request_id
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
                        audio_sha256=file_hash(source),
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
    if not rows:
        raise SystemExit("No requested variants found; no report generated.")
    lines = [
        "# Isolated-utterance evaluation",
        "",
        f"Mode: {'LIVE' if args.live else 'MOCK — fixture behaviour only, not speech accuracy'}.",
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
        schema=1,
        created_at=datetime.now(UTC).isoformat(),
        mock=cfg.gnani_mock,
        requested_model="default-prisma-v2.5",
        provider_model_verified=False,
        live_cache_misses=live_misses,
        labels=label_hashes,
        source_hashes=source_hashes,
        variants=args.variants.split(","),
        local_miss_limit=args.max_calls,
        note="Recorded model is the documented request default, not a measured provider response.",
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
    asyncio.run(run(parser.parse_args()))
