import json
import os
import subprocess
import sys
from pathlib import Path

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
    assert metadata["live_cache_misses"] == 0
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
