import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import respx

from app.config import Settings
from app.gnani.mock import mock_wav


def test_eval_fixture_report_is_labelled_mock_and_does_not_claim_live_results(tmp_path):
    root = Path(__file__).resolve().parents[2]
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "sample.wav").write_bytes(mock_wav())
    (corpus / "sample.json").write_text(
        json.dumps(
            {
                "id": "synthetic-query",
                "reference_date": "2026-10-26",
                "employers": [],
                "variants": {"clean": "sample.wav"},
                "truth": {"intent": "QUERY_ALL", "ops": [], "query": None},
            }
        ),
        encoding="utf-8",
    )
    manifest = tmp_path / "fixtures.json"
    manifest.write_text(
        json.dumps(
            {
                "sample.wav": {"verbatim": "सबका हिसाब बताओ"},
                "other.wav": {"verbatim": "नहीं"},
            }
        ),
        encoding="utf-8",
    )
    (corpus / "other.wav").write_bytes(mock_wav())
    second = json.loads((corpus / "sample.json").read_text(encoding="utf-8"))
    second.update(
        id="synthetic-no",
        variants={"clean": "other.wav"},
        truth={"intent": "CONFIRM_NO", "ops": [], "query": None},
    )
    (corpus / "other.json").write_text(json.dumps(second), encoding="utf-8")
    report = tmp_path / "report.md"
    env = {
        **os.environ,
        "GNANI_MOCK": "1",
        "MOCK_MANIFEST": str(manifest),
        "DATA_DIR": str(tmp_path / "data"),
        "CREDIT_CALL_BUDGET": "0",
        "STT_DUAL_PASS": "0",
    }
    result = subprocess.run(
        [
            sys.executable,
            str(root / "eval/run_eval.py"),
            "--corpus",
            str(corpus),
            "--out",
            str(report),
            "--variants",
            "clean",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "MOCK" in report.read_text(encoding="utf-8")
    assert "live cache misses 0" in result.stdout
    assert json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))[0]["readback"] is True
    rows = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert len(rows) == 2 and all(row["readback"] for row in rows)
    assert len({row["cache_key"] for row in rows}) == 2
    metadata = json.loads(report.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert metadata["mock"] is True
    assert metadata["run_mode"] == "mock"
    assert metadata["cache_source"] == "mock"
    assert metadata["provider_model_verified"] is False
    assert metadata["live_cache_misses"] == 0
    assert "N/A (mock)" in report.read_text(encoding="utf-8")
    assert len(metadata["labels"]) == 2
    assert "gnani_api_key" not in metadata
    repeated = subprocess.run(
        result.args,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert repeated.returncode == 0, repeated.stderr
    repeated_rows = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert all(row["cache_hit"] and row["readback"] for row in repeated_rows)

    # Model CLI override separates cache keys without changing shared defaults
    report_v3 = tmp_path / "report_v3.md"
    run_v3 = subprocess.run(
        [
            sys.executable,
            str(root / "eval/run_eval.py"),
            "--corpus",
            str(corpus),
            "--out",
            str(report_v3),
            "--variants",
            "clean",
            "--model",
            "prisma-v3.0",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert run_v3.returncode == 0, run_v3.stderr
    v3_rows = json.loads(report_v3.with_suffix(".json").read_text(encoding="utf-8"))
    v3_meta = json.loads(report_v3.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert v3_meta["requested_model"] == "prisma-v3.0"
    assert v3_meta["provider_model_verified"] is False
    assert all(not r["cache_hit"] for r in v3_rows)
    assert {r["cache_key"] for r in v3_rows}.isdisjoint({r["cache_key"] for r in rows})

    # --cache-only succeeds when cached and fails closed on a new uncached topic
    cache_only_ok = subprocess.run(
        [
            sys.executable,
            str(root / "eval/run_eval.py"),
            "--corpus",
            str(corpus),
            "--out",
            str(report_v3),
            "--variants",
            "clean",
            "--model",
            "prisma-v3.0",
            "--cache-only",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert cache_only_ok.returncode == 0, cache_only_ok.stderr
    assert (
        json.loads(report_v3.with_suffix(".meta.json").read_text(encoding="utf-8"))["run_mode"]
        == "cache_only"
    )

    cache_only_miss = subprocess.run(
        [
            sys.executable,
            str(root / "eval/run_eval.py"),
            "--corpus",
            str(corpus),
            "--out",
            str(report_v3),
            "--variants",
            "clean",
            "--model",
            "prisma-v3.0",
            "--topic",
            "नया विषय",
            "--cache-only",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert cache_only_miss.returncode != 0


@respx.mock
async def test_eval_live_distinguishes_transport_attempts_from_clips_and_blocks_mismatch(
    tmp_path, monkeypatch
):
    from eval.run_eval import run

    monkeypatch.chdir(tmp_path)
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "clip.wav").write_bytes(mock_wav())
    (corpus / "clip.json").write_text(
        json.dumps(
            {
                "id": "live-clip",
                "reference_date": "2026-10-29",
                "employers": ["शर्मा जी"],
                "variants": {"clean": "clip.wav"},
                "truth": {"intent": "QUERY_ALL", "ops": [], "query": None},
            }
        ),
        encoding="utf-8",
    )
    respx.post("https://api.vachana.ai/stt/v3").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "request_id": "r1",
                    "model": "prisma-v3.0",
                    "transcript": "सबका हिसाब बताओ",
                },
            ),
        ]
    )
    cfg = Settings(
        _env_file=None,
        gnani_mock=False,
        gnani_api_key="secret-test-key",
        stt_model="prisma-v3.0",
        stt_boost_score=None,
        data_dir=tmp_path / "data",
        credit_call_budget=5,
    )
    out = tmp_path / "live_report.md"
    args = argparse.Namespace(
        corpus=corpus,
        variants="clean",
        out=out,
        max_calls=5,
        live=True,
        cache_only=False,
        model="prisma-v3.0",
        topic=None,
    )
    async with httpx.AsyncClient(base_url=cfg.gnani_base_url) as client:
        await run(args, settings=cfg, http_client=client)
    meta = json.loads(out.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert meta["run_mode"] == "live"
    assert meta["requested_model"] == "prisma-v3.0"
    assert meta["observed_models"] == ["prisma-v3.0"]
    assert meta["provider_model_verified"] is True
    assert meta["successful_clips"] == 1
    assert meta["live_cache_misses"] == 1
    assert meta["transport_attempts_used"] == 2
    assert "secret-test-key" not in out.with_suffix(".meta.json").read_text(encoding="utf-8")
