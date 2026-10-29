"""Offline, serial replay of synthetic conversations through the real API."""

from __future__ import annotations

import gc
import hashlib
import io
import json
import re
import sqlite3
import struct
import tempfile
import threading
import wave
from contextlib import AsyncExitStack, closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal
from unittest.mock import patch

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app import main
from app.config import Settings
from app.evaluation.runtime import OfflineBlockedTransport, atomic_write_json, atomic_write_text
from app.ledger import service
from app.ledger.models import employers, entries, utterances

_SERIAL = threading.Lock()
SLUG = re.compile(r"[a-z][a-z0-9_-]{0,63}")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Expect(StrictModel):
    status: int = Field(ge=100, le=599)
    entries: int = Field(ge=0, le=1000)
    state: str | None = None
    stage: Literal["IDENTITY", "PLAUSIBILITY", "DUPLICATE", "FINAL"] | None = None
    balances: dict[str, int] | None = None
    roles: list[list[str]] | None = None
    dates: list[str] | None = None
    amounts: list[int] | None = None


class Action(StrictModel):
    id: str = Field(min_length=1, max_length=64)
    actor: str
    action: Literal["profile", "say", "confirm", "ledger", "void", "advance", "restart"]
    text: str | None = Field(default=None, max_length=500)
    missing_fixture: bool = False
    answer: Literal["yes", "no"] | None = None
    batch: str | None = None
    seconds: int | None = Field(default=None, ge=1, le=3600)
    entry: int | None = Field(default=None, ge=0, le=1000)
    expect: Expect


class Scenario(StrictModel):
    schema_version: Literal[1]
    id: str
    reference_time: str
    actions: list[Action] = Field(min_length=1, max_length=60)


def validate_scenario(raw: object) -> Scenario:
    if type(raw) is not dict or type(raw.get("schema_version")) is not int:
        raise ValueError("integer_schema_required")
    spec = Scenario.model_validate(raw)
    anchor = datetime.fromisoformat(spec.reference_time)
    if anchor.utcoffset() != timedelta(hours=5, minutes=30) or anchor.isoformat() != spec.reference_time:
        raise ValueError("canonical_IST_time_required")
    if not SLUG.fullmatch(spec.id):
        raise ValueError("invalid_scenario_id")
    actors, ids, batches = set(), set(), set()
    extras = {
        "say": {"text", "missing_fixture"},
        "confirm": {"answer", "batch"},
        "advance": {"seconds"},
        "void": {"entry"},
    }
    for act in spec.actions:
        if not SLUG.fullmatch(act.id) or act.id in ids or not SLUG.fullmatch(act.actor):
            raise ValueError("invalid_or_duplicate_action")
        if act.model_fields_set - {"id", "actor", "action", "expect"} - extras.get(act.action, set()):
            raise ValueError("unexpected_action_field")
        if act.action == "profile":
            if act.actor in actors:
                raise ValueError("duplicate_actor")
            actors.add(act.actor)
        elif act.actor not in actors:
            raise ValueError("unknown_actor")
        if act.action == "say" and (not act.text or not act.text.strip()):
            raise ValueError("missing_transcript")
        if act.action == "confirm" and (not act.answer or (act.batch and act.batch not in batches)):
            raise ValueError("unknown_batch_or_answer")
        if act.action == "advance" and act.seconds is None:
            raise ValueError("missing_clock_advance")
        if act.action == "void" and act.entry is None:
            raise ValueError("missing_entry_index")
        if act.expect.stage and act.expect.state != "AWAITING_CONFIRM":
            raise ValueError("stage_requires_confirmation_state")
        ids.add(act.id)
        if act.expect.state == "AWAITING_CONFIRM":
            batches.add(act.id)
    return spec


def load_scenarios(directory: Path) -> list[Scenario]:
    root = directory.resolve()
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("scenario_directory_required")
    paths = sorted(directory.glob("*.json"))
    if not 1 <= len(paths) <= 30:
        raise ValueError("scenario_count")
    specs = []
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size > 65536:
            raise ValueError("unsafe_scenario_file")
        try:
            specs.append(validate_scenario(json.loads(path.read_text(encoding="utf-8"))))
        except (ValueError, TypeError, ValidationError):
            raise ValueError(f"invalid_scenario:{path.name}") from None
    if len({s.id for s in specs}) != len(specs):
        raise ValueError("duplicate_scenario_id")
    return specs


def tone(seed: str) -> bytes:
    # Deterministic PCM, not speech. Embed the full digest to avoid fixture collisions.
    digest = hashlib.sha256(seed.encode()).digest()
    audio = io.BytesIO()
    with wave.open(audio, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        out.writeframes(b"".join(struct.pack("<h", b * 4) for b in digest) + b"\0\0" * 7968)
    return audio.getvalue()


class Mismatch(Exception):
    def __init__(self, boundary, expected, observed):
        self.detail = {"boundary": boundary, "expected": expected, "observed": observed}


def check(boundary, expected, observed):
    if expected != observed:
        raise Mismatch(boundary, expected, observed)


async def _forbid_network(*args, **kwargs):
    raise Mismatch("network", "no external HTTP", "attempted external HTTP")


async def run_scenario(spec: Scenario) -> dict:
    """Use private temporary storage and restore clocks/transports on every exit."""
    if not _SERIAL.acquire(blocking=False):
        raise RuntimeError("replay_must_be_serial")
    result = {"id": spec.id, "status": "incomplete", "actions": [], "failure": None}
    clock = [datetime.fromisoformat(spec.reference_time)]
    try:
        with tempfile.TemporaryDirectory(prefix="hisaab-replay-") as temporary:
            root = Path(temporary)
            manifest = root / "manifest.json"
            clips = {a.id: tone(spec.id + ":" + a.id) for a in spec.actions if a.action == "say"}
            manifest.write_text(
                json.dumps(
                    {
                        hashlib.sha256(clips[a.id]).hexdigest(): {"verbatim": a.text}
                        for a in spec.actions
                        if a.action == "say" and not a.missing_fixture
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            cfg = Settings(
                _env_file=None,
                gnani_mock=True,
                gnani_api_key="",
                credit_call_budget=0,
                data_dir=root / "data",
                db_url=f"sqlite:///{root / 'ledger.db'}",
                mock_manifest=manifest,
                demo_access_code="",
                stt_model="prisma-v2.5",
            )
            tokens, workers, latest, batches = {}, {}, {}, {}
            with (
                patch.object(main, "now", lambda: clock[0]),
                patch.object(service, "now", lambda: clock[0]),
                patch.object(httpx.AsyncHTTPTransport, "handle_async_request", _forbid_network),
            ):
                async with AsyncExitStack() as stack:
                    stack.callback(gc.collect)

                    async def start():
                        app = main.create_app(cfg)
                        await stack.enter_async_context(app.router.lifespan_context(app))
                        stack.callback(app.state.ledger.engine.dispose)
                        app.state.stt.transport = app.state.tts.transport = OfflineBlockedTransport()
                        client = await stack.enter_async_context(
                            httpx.AsyncClient(
                                transport=httpx.ASGITransport(app=app), base_url="http://replay.local"
                            )
                        )
                        return app, client

                    app, client = await start()
                    for act in spec.actions:
                        boundary = "harness"
                        try:
                            ledger = app.state.ledger
                            with ledger.engine.connect() as conn:
                                before = [
                                    dict(r)
                                    for r in conn.execute(select(entries).order_by(entries.c.seq)).mappings()
                                ]
                                before_employers = [
                                    dict(r) for r in conn.execute(select(employers)).mappings()
                                ]
                            headers = (
                                {"Authorization": "Bearer " + tokens[act.actor]}
                                if act.actor in tokens
                                else {}
                            )
                            pending_state, pending = (
                                ledger.state(workers[act.actor]) if act.actor in workers else ("IDLE", {})
                            )
                            body = {}
                            if act.action == "profile":
                                response = await client.post("/api/profile", json={})
                                body = response.json()
                                tokens[act.actor], workers[act.actor] = body["token"], body["worker_id"]
                            elif act.action == "say":
                                response = await client.post(
                                    "/api/utterance",
                                    headers=headers,
                                    files={"audio": (act.id + ".wav", clips[act.id], "audio/wav")},
                                )
                                body = response.json()
                            elif act.action == "confirm":
                                response = await client.post(
                                    "/api/confirm",
                                    headers=headers,
                                    json={
                                        "batch_id": batches[act.batch] if act.batch else latest[act.actor],
                                        "answer": act.answer,
                                    },
                                )
                                body = response.json()
                            elif act.action == "void":
                                rows = ledger.entries(workers[act.actor])
                                response = await client.post(
                                    f"/api/entries/{rows[act.entry]['id']}/void", headers=headers
                                )
                                body = response.json()
                            elif act.action == "ledger":
                                response = await client.get("/api/ledger", headers=headers)
                            elif act.action == "advance":
                                clock[0] += timedelta(seconds=act.seconds)
                                response = httpx.Response(200)
                            else:
                                await stack.aclose()
                                app, client = await start()
                                response = httpx.Response(200)
                            ledger = app.state.ledger
                            with ledger.engine.connect() as conn:
                                after = [
                                    dict(r)
                                    for r in conn.execute(select(entries).order_by(entries.c.seq)).mappings()
                                ]
                                after_employers = [
                                    dict(r) for r in conn.execute(select(employers)).mappings()
                                ]
                                owned_audio = {
                                    r["id"]: dict(r) for r in conn.execute(select(utterances)).mappings()
                                }
                            check("ledger", before, after[: len(before)])
                            if body.get("state") != "COMMITTED":
                                check("ledger", len(before), len(after))
                                check("ledger", before_employers, after_employers)
                            else:
                                check("stage", True, act.action in {"confirm", "say"})
                                check(
                                    "stage",
                                    True,
                                    pending_state == "AWAITING_UNDO_CONFIRM"
                                    or pending.get("stage") == "FINAL",
                                )
                            check("ledger", act.expect.entries, len(after))
                            boundary = (
                                "transcript"
                                if act.missing_fixture
                                else ("parser" if body.get("state") == "NEEDS_CLARIFICATION" else "stage")
                            )
                            check(boundary, act.expect.status, response.status_code)
                            if act.expect.state is not None:
                                check(boundary, act.expect.state, body.get("state"))
                            if act.expect.stage:
                                check("stage", act.expect.stage, body.get("confirmation_stage"))
                            if body.get("batch_id"):
                                if act.action == "confirm" and response.status_code == 200:
                                    check("stage", False, body["batch_id"] == latest[act.actor])
                                latest[act.actor] = batches[act.id] = body["batch_id"]
                            for worker in workers.values():
                                check("ledger", "OK", ledger.integrity(worker)["status"])
                                for row in ledger.entries(worker):
                                    for position, src in enumerate(row["sources"]):
                                        check(
                                            "provenance",
                                            worker,
                                            owned_audio[src["utterance_id"]]["worker_id"],
                                        )
                                        check("provenance", position, src["position"])
                                        check(
                                            "provenance",
                                            owned_audio[src["utterance_id"]]["audio_sha256"],
                                            src["audio_sha256"],
                                        )
                            rows = ledger.entries(workers[act.actor])
                            if act.expect.balances is not None:
                                check(
                                    "ledger",
                                    act.expect.balances,
                                    {
                                        e["name"]: e["balance_inr"]
                                        for e in ledger.employers(workers[act.actor])
                                    },
                                )
                            if act.expect.amounts is not None:
                                check("ledger", act.expect.amounts, [r["amount_inr"] for r in rows])
                            if act.expect.roles is not None:
                                check(
                                    "provenance",
                                    act.expect.roles,
                                    [[s["role"] for s in r["sources"]] for r in rows],
                                )
                            if act.expect.dates is not None:
                                check("parser", act.expect.dates, [r["work_date"] for r in rows])
                            usage = cfg.data_dir / "usage.db"
                            with closing(sqlite3.connect(f"file:{usage.as_posix()}?mode=ro", uri=True)) as db:
                                check(
                                    "network",
                                    0,
                                    db.execute("SELECT calls FROM usage WHERE id=1").fetchone()[0],
                                )
                            result["actions"].append(
                                {
                                    "id": act.id,
                                    "status": response.status_code,
                                    "state": body.get("state"),
                                    "stage": body.get("confirmation_stage"),
                                    "passed": True,
                                    "reply_text": body.get("reply_text"),
                                }
                            )
                        except Exception as error:
                            failure = (
                                error.detail
                                if isinstance(error, Mismatch)
                                else {"boundary": boundary, "error_type": type(error).__name__}
                            )
                            result["failure"] = {"action": act.id, **failure}
                            result["status"] = "failed"
                            break
                    else:
                        result["status"] = "passed"
    finally:
        _SERIAL.release()
    return result


def write_report(out: Path, report: dict):
    report["summary"] = {
        status: sum(s["status"] == status for s in report["scenarios"])
        for status in ("passed", "failed", "incomplete")
    }
    atomic_write_json(out.with_suffix(".json"), report)
    lines = [
        "# Offline conversation replay",
        "",
        "Synthetic scripted transcripts and PCM tones; no speech accuracy or latency measured.",
        "",
        "| Scenario | Result | Completed actions | Failure boundary |",
        "|---|---|---:|---|",
    ]
    for row in report["scenarios"]:
        lines.append(
            f"| {row['id']} | {row['status']} | {len(row['actions'])} | "
            f"{(row.get('failure') or {}).get('boundary', '')} |"
        )
    atomic_write_text(out, "\n".join(lines) + "\n")


async def run_suite(directory: Path, out: Path) -> dict:
    specs = load_scenarios(directory)  # Validate EVERY scenario before opening an app or output.
    report = {
        "source_hashes": {
            name: hashlib.sha256((Path(__file__).resolve().parents[3] / name).read_bytes()).hexdigest()
            for name in (
                "backend/app/evaluation/conversations.py",
                "backend/app/main.py",
                "backend/app/ledger/service.py",
                "backend/app/nlu/parse.py",
            )
        },
        "schema": 1,
        "mode": "offline_scripted_replay",
        "created_at": datetime.now(UTC).isoformat(),
        "fixtures": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(directory.glob("*.json"))
        },
        "scenarios": [{"id": s.id, "status": "incomplete", "actions": [], "failure": None} for s in specs],
    }
    try:
        for index, spec in enumerate(specs):
            try:
                report["scenarios"][index] = await run_scenario(spec)
            except Exception as error:
                report["scenarios"][index] = {
                    "id": spec.id,
                    "status": "failed",
                    "actions": [],
                    "failure": {"boundary": "harness", "error_type": type(error).__name__},
                }
            write_report(out, report)
    finally:
        write_report(out, report)
    return report
