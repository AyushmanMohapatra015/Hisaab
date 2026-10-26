"""Bounded probe: two STT passes and one TTS phrase; mocks make zero network calls."""

import argparse
import asyncio
import sys
import time
from pathlib import Path

import httpx
from app.audio.convert import convert_to_wav
from app.config import Settings
from app.gnani.credits import CallBudget
from app.gnani.mock import mock_wav
from app.gnani.stt import STT
from app.gnani.transport import Transport
from app.gnani.tts import TTS


async def run(args):
    cfg = Settings()
    if args.live and cfg.gnani_mock:
        raise SystemExit("Set GNANI_MOCK=0 and GNANI_API_KEY for a live probe.")
    if not args.live:
        cfg.gnani_mock = True
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    source = Path(args.audio) if args.audio else cfg.data_dir / "sample.wav"
    if not args.audio:
        if args.live:
            raise SystemExit("A real consented or scripted recording is required for --live.")
        source.write_bytes(mock_wav())
    converted = cfg.data_dir / "smoke-input.wav"
    await convert_to_wav(source, converted)
    print(
        "MODE:",
        "LIVE (may spend credits)" if args.live else "MOCK (fixture transcript + tone, not speech)",
    )
    async with httpx.AsyncClient(
        base_url=cfg.gnani_base_url, headers={"X-API-Key-ID": cfg.gnani_api_key}
    ) as client:
        budget = CallBudget(cfg.data_dir / "usage.db", cfg.credit_call_budget)
        transport = Transport(client, budget)
        stt = STT(cfg, transport)
        for mode in ("verbatim", "transcribe"):
            start = time.monotonic()
            result = await stt.transcribe(converted.read_bytes(), source.name, mode)
            # Explicit local diagnostic output only; the HTTP server never logs transcripts.
            print(
                mode,
                result.text,
                "request_id=",
                result.request_id,
                "elapsed_ms=",
                round((time.monotonic() - start) * 1000),
            )
        speech = await TTS(cfg, transport).synthesize("लिख लिया। शर्मा जी के यहाँ अब कुल बाकी तीन सौ रुपये।")
        print(
            "reply=",
            speech.path,
            "cached=",
            speech.cached,
            "HTTP attempts left=",
            budget.remaining,
        )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", nargs="?")
    parser.add_argument("--live", action="store_true", help="Explicitly allow up to 9 HTTP attempts")
    asyncio.run(run(parser.parse_args()))
