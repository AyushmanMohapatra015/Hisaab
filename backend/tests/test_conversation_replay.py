"""Real-API replay and adversarial harness checks; no provider execution."""

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from app import main
from app.evaluation import conversations as replay
from app.ledger import service

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "eval/conversations"


async def test_shipped_scenarios_use_real_api_and_restore_context(tmp_path, monkeypatch):
    old_main, old_service = main.now, service.now
    old_transport = httpx.AsyncHTTPTransport.handle_async_request
    monkeypatch.setattr(replay.tempfile, "tempdir", str(tmp_path))
    result = await replay.run_suite(FIXTURES, tmp_path / "report.md")
    assert len(result["scenarios"]) == 15
    assert all(s["status"] == "passed" for s in result["scenarios"]), result["scenarios"]
    assert main.now is old_main and service.now is old_service
    assert httpx.AsyncHTTPTransport.handle_async_request is old_transport
    assert not list(tmp_path.glob("hisaab-replay-*"))
    text = (tmp_path / "report.json").read_text(encoding="utf-8")
    assert "Bearer" not in text and str(tmp_path) not in text and "token" not in text
    assert result["source_hashes"]


@pytest.mark.parametrize("mutation", ["unknown", "boolean", "reference", "time", "extra_action"])
async def test_preflight_rejects_bad_plans_before_app_creation(tmp_path, monkeypatch, mutation):
    raw = json.loads((FIXTURES / "identity-no.json").read_text(encoding="utf-8"))
    if mutation == "unknown":
        raw["db_url"] = "sqlite:///unsafe.db"
    elif mutation == "boolean":
        raw["schema_version"] = True
    elif mutation == "reference":
        raw["actions"][2]["batch"] = "future-batch"
    elif mutation == "time":
        raw["reference_time"] = "2026-10-28T12:00:00"
    else:
        raw["actions"][0]["seconds"] = 10
    (tmp_path / "bad.json").write_text(json.dumps(raw), encoding="utf-8")

    def forbidden(*args, **kwargs):
        raise AssertionError("app must not be constructed")

    monkeypatch.setattr(main, "create_app", forbidden)
    with pytest.raises(ValueError):
        await replay.run_suite(tmp_path, tmp_path / "report.md")
    assert not (tmp_path / "report.md").exists()


async def test_failed_scenario_does_not_hide_later_success_and_clocks_restore(tmp_path):
    for name in ["identity-no", "final-no"]:
        raw = json.loads((FIXTURES / (name + ".json")).read_text(encoding="utf-8"))
        if name == "final-no":
            raw["actions"][-1]["expect"]["entries"] = 1
        (tmp_path / (name + ".json")).write_text(json.dumps(raw), encoding="utf-8")
    old_main, old_service = main.now, service.now
    result = await replay.run_suite(tmp_path, tmp_path / "report.md")
    assert [s["status"] for s in result["scenarios"]] == ["failed", "passed"]
    assert result["scenarios"][0]["failure"]["boundary"] == "ledger"
    assert main.now is old_main and service.now is old_service


async def test_cancellation_preserves_incomplete_report_and_restores_resources(tmp_path, monkeypatch):
    specs = replay.load_scenarios(FIXTURES)
    old_main, old_service = main.now, service.now
    old_transport = httpx.AsyncHTTPTransport.handle_async_request

    async def interrupt(*args, **kwargs):
        raise asyncio.CancelledError()

    monkeypatch.setattr(httpx.AsyncClient, "post", interrupt)
    monkeypatch.setattr(replay.tempfile, "tempdir", str(tmp_path))
    # Capture the full failure-safe report while cancellation is allowed to propagate.
    with pytest.raises(asyncio.CancelledError):
        await replay.run_suite(FIXTURES, tmp_path / "cancel.md")
    assert all(
        r["status"] == "incomplete"
        for r in json.loads((tmp_path / "cancel.json").read_text(encoding="utf-8"))["scenarios"]
    )
    assert main.now is old_main and service.now is old_service
    assert httpx.AsyncHTTPTransport.handle_async_request is old_transport
    assert not replay._SERIAL.locked() and not list(tmp_path.glob("hisaab-replay-*"))
    assert specs


async def test_network_guard_blocks_real_transport():
    with pytest.raises(replay.Mismatch) as error:
        await replay._forbid_network(httpx.Request("GET", "https://example.invalid"))
    assert error.value.detail["boundary"] == "network"
