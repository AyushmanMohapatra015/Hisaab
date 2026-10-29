"""Offline verification tests for Part B1 evaluation reliability and paired Prisma comparison (UNRUN)."""

import argparse
import json
from pathlib import Path

import httpx
import pytest
import respx
from eval.compare_models import run_comparison
from eval.run_eval import run as run_single_eval

from app.config import Settings
from app.gnani.credits import CallBudget
from app.gnani.mock import mock_wav


def _write_two_clip_corpus(corpus: Path, manifest: Path) -> None:
    corpus.mkdir(parents=True, exist_ok=True)
    wav_a = mock_wav()
    wav_b = mock_wav() + b"\x00\x00"
    (corpus / "a.wav").write_bytes(wav_a)
    (corpus / "b.wav").write_bytes(wav_b)
    (corpus / "01_a.json").write_text(
        json.dumps(
            {
                "id": "clip-a",
                "reference_date": "2026-10-29",
                "speaker_id": "spk01",
                "device_label": "phoneA",
                "speech_type": "worker",
                "consent_recorded": True,
                "employers": ["शर्मा जी"],
                "variants": {"clean": "a.wav"},
                "truth": {
                    "intent": "ADD_ENTRIES",
                    "ops": [
                        {
                            "kind": "WORK",
                            "employer": "शर्मा जी",
                            "date": "2026-10-29",
                            "days": 1.0,
                            "rate_inr": 500,
                        }
                    ],
                    "query": None,
                },
            }
        ),
        encoding="utf-8",
    )
    (corpus / "02_b.json").write_text(
        json.dumps(
            {
                "id": "clip-b",
                "reference_date": "2026-10-29",
                "speaker_id": "spk02",
                "device_label": "phoneB",
                "speech_type": "scripted",
                "consent_recorded": True,
                "employers": ["शर्मा जी"],
                "variants": {"clean": "b.wav"},
                "truth": {"intent": "QUERY_ALL", "ops": [], "query": None},
            }
        ),
        encoding="utf-8",
    )
    manifest.write_text(
        json.dumps(
            {
                "a.wav": {"verbatim": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी"},
                "b.wav": {"verbatim": "सबका हिसाब बताओ"},
            }
        ),
        encoding="utf-8",
    )


async def test_invalid_final_label_causes_zero_calls_and_no_usage_db(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    manifest = tmp_path / "manifest.json"
    _write_two_clip_corpus(corpus, manifest)
    # Make the second label invalid for prisma-v2.5 (speaker_names is v3-only)
    bad = json.loads((corpus / "02_b.json").read_text(encoding="utf-8"))
    bad["speaker_names"] = ["रमेश"]
    (corpus / "02_b.json").write_text(json.dumps(bad), encoding="utf-8")

    calls = 0

    def forbidden_init(*args, **kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("CallBudget must not be constructed when preflight fails")

    monkeypatch.setattr("app.evaluation.runtime.CallBudget", forbidden_init)
    cfg = Settings(_env_file=None, gnani_mock=True, mock_manifest=manifest, data_dir=tmp_path / "data")
    args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=tmp_path / "out.md",
        cache_dir=tmp_path / "cache",
        max_calls=10,
        max_attempts=30,
        live=False,
        cache_only=False,
        cache_source=None,
        resume=False,
        v3_topic=None,
    )
    with pytest.raises(SystemExit, match="Prisma v2.5 does not support v3.0 context"):
        await run_comparison(args, settings=cfg)
    assert calls == 0
    assert not (tmp_path / "data" / "usage.db").exists()


async def test_explicit_boost_score_never_silently_cleared_on_model_switch(tmp_path):
    corpus = tmp_path / "corpus"
    manifest = tmp_path / "manifest.json"
    _write_two_clip_corpus(corpus, manifest)
    # Explicitly setting stt_boost_score must fail closed when switching to prisma-v3.0
    cfg_explicit = Settings(
        _env_file=None,
        gnani_mock=True,
        stt_boost_score=1.5,
        mock_manifest=manifest,
        data_dir=tmp_path / "data",
    )
    args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=tmp_path / "out.md",
        cache_dir=tmp_path / "cache",
        max_calls=10,
        max_attempts=30,
        live=False,
        cache_only=False,
        cache_source=None,
        resume=False,
        model="prisma-v3.0",
        topic=None,
    )
    with pytest.raises(SystemExit, match="bias_score"):
        await run_single_eval(args, settings=cfg_explicit)


@respx.mock
async def test_live_cache_reading_offline_requires_no_credentials_network_or_budget_writes(
    tmp_path, monkeypatch
):
    corpus = tmp_path / "corpus"
    manifest = tmp_path / "manifest.json"
    _write_two_clip_corpus(corpus, manifest)
    cache_dir = tmp_path / "cache"

    respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "v25-a",
                    "model": "prisma-v2.5",
                    "transcript": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "v30-a",
                    "model": "prisma-v3.0",
                    "transcript": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "v25-b",
                    "model": "prisma-v2.5",
                    "transcript": "सबका हिसाब बताओ",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "v30-b",
                    "model": "prisma-v3.0",
                    "transcript": "सबका हिसाब बताओ",
                },
            ),
        ]
    )
    live_cfg = Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="super-secret-live-key",
        credit_call_budget=10,
        data_dir=tmp_path / "live_data",
        mock_manifest=manifest,
    )
    live_out = tmp_path / "live_cmp.md"
    live_args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=live_out,
        cache_dir=cache_dir,
        max_calls=10,
        max_attempts=20,
        live=True,
        cache_only=False,
        cache_source=None,
        resume=False,
        v3_topic=None,
    )
    async with httpx.AsyncClient(base_url=live_cfg.gnani_base_url) as client:
        await run_comparison(live_args, settings=live_cfg, http_client=client)

    # Now read those LIVE caches offline in --cache-only --cache-source live mode with:
    # - gnani_mock=True default, empty API key, credit_call_budget=0, fresh data_dir
    # - spy blocking CallBudget and httpx.AsyncClient construction
    monkeypatch.setattr(
        "app.evaluation.runtime.CallBudget",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("CallBudget must not be touched")),
    )
    offline_data = tmp_path / "offline_data"
    offline_cfg = Settings(
        _env_file=None,
        gnani_mock=True,
        gnani_api_key="",
        credit_call_budget=0,
        data_dir=offline_data,
        mock_manifest=manifest,
    )
    cached_out = tmp_path / "cached_cmp.md"
    cached_args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=cached_out,
        cache_dir=cache_dir,
        max_calls=10,
        max_attempts=20,
        live=False,
        cache_only=True,
        cache_source="live",
        resume=False,
        v3_topic=None,
    )
    res = await run_comparison(cached_args, settings=offline_cfg)
    assert res["metadata"]["run_mode"] == "cache_only"
    assert res["metadata"]["cache_source"] == "live"
    assert res["metadata"]["cache_hits"] == 4
    assert res["metadata"]["transport_attempts_used"] == 0
    assert not (offline_data / "usage.db").exists()
    assert "super-secret-live-key" not in cached_out.with_suffix(".json").read_text(encoding="utf-8")

    # Tamper with one cached record's observed_model and verify fail-closed provenance rejection
    cache_files = list(cache_dir.glob("*.json"))
    tampered = json.loads(cache_files[0].read_text(encoding="utf-8"))
    tampered["observed_model"] = "prisma-v9.9"
    cache_files[0].write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(SystemExit, match="Invalid cache record"):
        await run_comparison(cached_args, settings=offline_cfg)


@respx.mock
async def test_retry_attempts_capped_across_both_models_and_partial_rows_preserved(tmp_path):
    corpus = tmp_path / "corpus"
    manifest = tmp_path / "manifest.json"
    _write_two_clip_corpus(corpus, manifest)

    # First call (v2.5 on clip-a) succeeds in 1 attempt; second call (v3.0 on clip-a) returns 503s.
    # With max_attempts=3, total HTTP calls must stop at 3 (1 for v2.5 + 2 attempts on v3.0).
    route = respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "ok-1",
                    "model": "prisma-v2.5",
                    "transcript": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                },
            ),
            httpx.Response(503),
            httpx.Response(503),
            httpx.Response(503),
        ]
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="secret-cap-key",
        credit_call_budget=10,
        data_dir=tmp_path / "data",
        mock_manifest=manifest,
    )
    out = tmp_path / "cap_cmp.md"
    args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=out,
        cache_dir=tmp_path / "cache",
        max_calls=10,
        max_attempts=3,
        live=True,
        cache_only=False,
        cache_source=None,
        resume=False,
        v3_topic=None,
    )
    async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
        with pytest.raises(SystemExit, match="Attempt budget exhausted"):
            await run_comparison(args, settings=cfg, http_client=client)

    assert route.call_count == 3
    budget = CallBudget(tmp_path / "data" / "usage.db", 10)
    assert budget.remaining == 7
    meta = json.loads(out.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "cap_exhausted"
    assert meta["transport_attempts_used"] == 3
    assert meta["successful_clips"] == 1
    assert meta["failed_clips"] == 1
    assert "secret-cap-key" not in out.with_suffix(".meta.json").read_text(encoding="utf-8")


@respx.mock
async def test_interrupted_resume_without_double_counts_and_rejects_modified_config(tmp_path):
    corpus = tmp_path / "corpus"
    manifest = tmp_path / "manifest.json"
    _write_two_clip_corpus(corpus, manifest)
    cache_dir = tmp_path / "cache"
    out = tmp_path / "resume_cmp.md"

    # Step 1: Run with max_calls=2 so only clip-a (v2.5 + v3.0) completes before hitting call cap
    respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "r1",
                    "model": "prisma-v2.5",
                    "transcript": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "r2",
                    "model": "prisma-v3.0",
                    "transcript": "आज शर्मा जी के यहाँ काम किया पाँच सौ दिहाड़ी",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "r3",
                    "model": "prisma-v2.5",
                    "transcript": "सबका हिसाब बताओ",
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "r4",
                    "model": "prisma-v3.0",
                    "transcript": "सबका हिसाब बताओ",
                },
            ),
        ]
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="secret-resume-key",
        credit_call_budget=10,
        data_dir=tmp_path / "data",
        mock_manifest=manifest,
    )
    first_args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=out,
        cache_dir=cache_dir,
        max_calls=2,
        max_attempts=10,
        live=True,
        cache_only=False,
        cache_source=None,
        resume=False,
        v3_topic=None,
    )
    async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
        with pytest.raises(SystemExit, match="Shared evaluation call limit reached"):
            await run_comparison(first_args, settings=cfg, http_client=client)

    # Step 2: Resuming with a modified v3_topic must fail closed
    bad_resume_args = argparse.Namespace(
        **{**vars(first_args), "max_calls": 4, "resume": True, "v3_topic": "नया"}
    )
    async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
        with pytest.raises(SystemExit, match="Incompatible resume checkpoint"):
            await run_comparison(bad_resume_args, settings=cfg, http_client=client)

    # Step 3: Compatible resume completes clip-b without re-running or double-counting clip-a
    good_resume_args = argparse.Namespace(**{**vars(first_args), "max_calls": 4, "resume": True})
    # A changed recording must not inherit previously completed model legs.
    audio = next(corpus.glob("*.wav"))
    original = audio.read_bytes()
    audio.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    try:
        async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
            with pytest.raises(SystemExit, match="Incompatible resume checkpoint"):
                await run_comparison(good_resume_args, settings=cfg, http_client=client)
    finally:
        audio.write_bytes(original)
    async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
        completed = await run_comparison(good_resume_args, settings=cfg, http_client=client)

    meta = completed["metadata"]
    summary = completed["summary"]
    assert meta["status"] == "completed"
    assert meta["expected_pairs"] == 2
    assert meta["complete_pairs"] == 2
    assert meta["successful_clips"] == 4
    assert meta["live_cache_misses"] == 4
    assert meta["transport_attempts_used"] == 4
    assert summary["overall"]["paired_latency"]["equivalent_live_pairs_n"] == 2
