import asyncio
import hashlib
import hmac
import json
import logging
import shutil
from contextlib import asynccontextmanager, suppress
from datetime import timedelta
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, insert, select, update
from sqlalchemy import text as sql_text
from sqlalchemy.exc import SQLAlchemyError

from app.api.locks import ProfileLocks
from app.api.media import MediaSigner
from app.api.schemas import ConfirmInput, KeypadClarificationInput, ProfileInput
from app.audio.convert import AudioError, convert_to_wav
from app.audio.retention import cleanup_audio
from app.audio.tts_retention import cleanup_tts_cache
from app.config import Settings
from app.gnani.credits import CallBudget
from app.gnani.errors import SpeechError
from app.gnani.stt import STT
from app.gnani.transport import Transport
from app.gnani.tts import TTS
from app.ledger.models import audit, utterances, workers
from app.ledger.provenance import (
    clarification_source,
    keypad_ids,
    pending_keypad_inputs,
    source,
)
from app.ledger.service import Ledger, now, uid
from app.nlu import templates_hi as phrases
from app.nlu.grounding import source_time
from app.nlu.normalize import normalize
from app.nlu.parse import ParseResult, fill_field, keypad_eligible_field, parse
from app.pdf.statement import (
    MAX_STATEMENT_PDF_BYTES,
    StatementForbiddenResourceError,
    StatementLimitError,
    StatementNotFoundError,
    StatementRenderUnavailableError,
    StatementValidationError,
    WeasyPrintRenderer,
    render_statement_html,
    safe_statement_filename,
)


def create_app(settings: Settings | None = None):
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        app.state.ledger = Ledger(cfg.db_url, gate_policy=cfg.gate_policy())
        app.state.signer = MediaSigner(cfg.data_dir)
        app.state.budget = CallBudget(cfg.data_dir / "usage.db", cfg.credit_call_budget)
        app.state.locks = ProfileLocks()
        if not hasattr(app.state, "pdf_renderer"):
            app.state.pdf_renderer = WeasyPrintRenderer()
        app.state.pdf_slots = asyncio.Semaphore(1)

        async def sweep_audio():
            try:
                cleanup_audio(app.state.ledger, cfg.data_dir, cfg.audio_retention_days)
            except (OSError, SQLAlchemyError):
                # Keep paths, user data and SQL parameters out of logs.
                logging.getLogger("hisaab.retention").warning("audio_retention_sweep_failed")

        async def sweep_tts():
            try:
                cleanup_tts_cache(cfg.data_dir, cfg.audio_retention_days)
            except OSError:
                logging.getLogger("hisaab.retention").warning("tts_retention_sweep_failed")

        async def retention_loop():
            while True:
                await asyncio.sleep(3600)
                await sweep_audio()
                # Serialize deletion with cache lookup/publication in this process.
                async with app.state.tts.lock:
                    await sweep_tts()

        await sweep_audio()
        await sweep_tts()
        async with httpx.AsyncClient(
            base_url=cfg.gnani_base_url, headers={"X-API-Key-ID": cfg.gnani_api_key}
        ) as client:
            transport = Transport(client, app.state.budget)
            app.state.transport = transport
            app.state.stt, app.state.tts = STT(cfg, transport), TTS(cfg, transport)
            retention_task = asyncio.create_task(retention_loop())
            try:
                yield
            finally:
                retention_task.cancel()
                with suppress(asyncio.CancelledError):
                    await retention_task
        app.state.ledger.engine.dispose()

    app = FastAPI(title="Hisaab", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins.split(","),
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    bearer = HTTPBearer(auto_error=False)

    @app.exception_handler(RequestValidationError)
    async def sanitized_validation_exception_handler(request: Request, exc: RequestValidationError):
        if request.url.path == "/api/clarification/keypad":
            return JSONResponse(
                status_code=422,
                content={"detail": "invalid_keypad_input"},
            )
        return await request_validation_exception_handler(request, exc)

    def worker(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        identity = app.state.ledger.authenticate(credentials.credentials) if credentials else None
        if not identity:
            raise HTTPException(401, "profile_required")
        return identity

    @asynccontextmanager
    async def lock(identity):
        async with app.state.locks.hold(identity):
            # Authentication precedes lock acquisition. A queued request may
            # resume after purge; reject it before it recreates private files.
            with app.state.ledger.engine.connect() as conn:
                exists = conn.scalar(select(workers.c.id).where(workers.c.id == identity))
            if exists is None:
                raise HTTPException(401, "profile_required")
            yield

    def mark(utterance_id, **fields):
        with app.state.ledger.transaction() as conn:
            conn.execute(update(utterances).where(utterances.c.id == utterance_id).values(**fields))

    async def reply(identity, state, text, **extra):
        result = dict(
            state=state,
            reply_text=text,
            reply_audio_url=None,
            ops_preview=[],
            retry_allowed=False,
            mock=cfg.gnani_mock,
        )
        result.update(extra)
        try:
            speech = await app.state.tts.synthesize(text, cfg.data_dir / "profiles" / identity / "tts")
            result["reply_audio_url"] = app.state.signer.url(speech.path)
        except (SpeechError, ValueError, OSError):
            result["audio_unavailable"] = True
        return result

    async def proposal_reply(identity, pending, prefix="", **extra):
        ops = pending["ops"]
        if pending["stage"] == "IDENTITY":
            decision = pending["identity_decision"]
            text = phrases.employer_question(decision["status"], decision["employer_name"])
        elif pending["stage"] == "PLAUSIBILITY":
            text = phrases.plausibility_question(pending.get("plausibility_reasons") or [])
        elif pending["stage"] == "DUPLICATE":
            text = phrases.DUPLICATE_QUESTION
        else:
            text = phrases.preview(ops)
        return await reply(
            identity,
            "AWAITING_CONFIRM",
            prefix + text,
            batch_id=pending["batch_id"],
            ops_preview=ops,
            confirmation_stage=pending["stage"],
            confirmation_context=dict(
                identity_status=pending.get("identity_decision", {}).get("status"),
                reasons=pending.get("plausibility_reasons") or [],
                replaced=bool(prefix),
            ),
            **extra,
        )

    async def confirmed(identity, batch, yes, confirmation_source=None):
        _, pending = app.state.ledger.state(identity)
        app.state.ledger.confirm(identity, batch, yes, confirmation_source=confirmation_source)
        state, successor = app.state.ledger.state(identity)
        if yes and state == "AWAITING_CONFIRM":
            return await proposal_reply(identity, successor)
        employers = app.state.ledger.employers(identity)
        if not yes:
            text = phrases.REJECTED
        elif "target" in pending:
            text = phrases.UNDONE
        else:
            try:
                text = phrases.SAVED + " " + phrases.balance(employers)
            except ValueError:
                # The write has already succeeded. Unsupported spoken-number
                # magnitudes must not turn a saved batch into a reported failure.
                text = phrases.SAVED_TOTALS_ON_SCREEN
        return await reply(
            identity,
            "COMMITTED" if yes else "REJECTED",
            text,
            balance_snapshot=employers,
        )

    async def answer_balance(identity, employers):
        try:
            text = phrases.balance(employers)
        except ValueError:
            text = phrases.TOTALS_ON_SCREEN
        return await reply(identity, "ANSWERED", text, balance_snapshot=employers)

    async def handle(identity, utterance_id, transcript, sha, created_at):
        ledger = app.state.ledger
        state, pending = ledger.state(identity)
        text = normalize(transcript)
        known_employers = [e["name"] for e in ledger.employers(identity)]
        try:
            anchor = source_time(created_at).date()
        except ValueError:
            ledger.set_state(identity, "IDLE", {})
            mark(utterance_id, status="REJECTED")
            return await reply(identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id)
        result = parse(transcript, employers=known_employers, today=anchor)
        sources = [source(utterance_id, sha)]
        keypad_items = []
        if state in {"AWAITING_CONFIRM", "AWAITING_UNDO_CONFIRM"}:
            if text == "गलत":
                result = ParseResult(intent="CONFIRM_NO")
            if result.intent in {"CONFIRM_YES", "CONFIRM_NO"}:
                try:
                    return await confirmed(
                        identity,
                        pending["batch_id"],
                        result.intent == "CONFIRM_YES",
                        dict(utterance_id=utterance_id, audio_sha256=sha),
                    )
                except ValueError:
                    ledger.set_state(identity, "IDLE", {})
                    mark(utterance_id, status="REJECTED")
                    return await reply(
                        identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id
                    )
            # A different turn invalidates the old buttons immediately; an ambiguous new turn
            # must never leave an invisible batch that a later yes could accidentally commit.
            ledger.set_state(identity, "IDLE", {})
        elif state == "AWAITING_CLARIFICATION":
            replacement_query = result.intent == "QUERY_BALANCE" and set(result.flags) <= {
                "multiple_employers"
            }
            replacement = replacement_query or (
                not result.flags
                and (
                    result.intent in {"QUERY_ALL", "UNDO_LAST"}
                    or (result.intent == "ADD_ENTRIES" and not result.missing)
                )
            )
            if replacement:
                ledger.set_state(identity, "IDLE", {})
            else:
                try:
                    result = fill_field(
                        ParseResult.model_validate(pending["result"]),
                        pending["field"],
                        transcript,
                        employers=known_employers,
                    )
                    if result.intent == "ADD_ENTRIES":
                        if not pending.get("sources"):
                            # A pre-upgrade partial parse has no recoverable source
                            # context. Ask again rather than invent its provenance.
                            ledger.set_state(identity, "IDLE", {})
                            mark(utterance_id, status="REJECTED")
                            return await reply(
                                identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id
                            )
                        prior_sources = pending["sources"]
                        prior_keypad = pending_keypad_inputs(
                            prior_sources[0]["utterance_id"], pending.get("keypad_inputs")
                        )
                        step_idx = ledger._clarification_step_count(prior_sources, prior_keypad)
                        if prior_keypad or any("step_index" in item for item in prior_sources[1:]):
                            sources = [
                                *prior_sources,
                                clarification_source(utterance_id, sha, step_idx),
                            ]
                        else:
                            sources = [*prior_sources, source(utterance_id, sha, "CLARIFICATION")]
                        keypad_items = prior_keypad
                except ValueError:
                    status = "REJECTED" if pending["result"]["intent"] == "ADD_ENTRIES" else "PARSED"
                    mark(utterance_id, parse_json=result.model_dump_json(), status=status)
                    attempts = pending.get("attempts", 0) + 1
                    keypad_meta = None
                    if attempts >= 2:
                        ledger.set_state(identity, "IDLE", {})
                    elif pending["result"]["intent"] == "ADD_ENTRIES" and pending.get("sources"):
                        try:
                            pending_parsed = ParseResult.model_validate(pending["result"])
                            keypad_meta = ledger.set_clarification_state(
                                identity,
                                result=pending_parsed,
                                field=pending["field"],
                                sources=pending["sources"],
                                keypad_items=pending.get("keypad_inputs"),
                                attempts=attempts,
                            )
                        except ValueError:
                            ledger.set_state(identity, "IDLE", {})
                            return await reply(
                                identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id
                            )
                    else:
                        ledger.set_state(identity, state, {**pending, "attempts": attempts})
                    prompt = (
                        phrases.ASK_BALANCE_EMPLOYER
                        if pending["result"]["intent"] == "QUERY_BALANCE"
                        else phrases.ASK[pending["field"]]
                    )
                    extra = dict(utterance_id=utterance_id)
                    if keypad_meta is not None:
                        extra["keypad"] = keypad_meta
                    return await reply(
                        identity,
                        "NEEDS_CLARIFICATION",
                        phrases.AGAIN if attempts >= 2 else prompt,
                        **extra,
                    )
        mark(utterance_id, parse_json=result.model_dump_json(), status="PARSED")
        if result.flags and not (
            result.intent == "QUERY_BALANCE" and set(result.flags) <= {"multiple_employers"}
        ):
            return await reply(
                identity,
                "NEEDS_CLARIFICATION",
                phrases.HOURS if "hours_unsupported" in result.flags else phrases.AGAIN,
                utterance_id=utterance_id,
            )
        if result.intent in {"QUERY_ALL", "QUERY_BALANCE"}:
            employers = ledger.employers(identity)
            if not employers:
                ledger.set_state(identity, "IDLE", {})
                return await answer_balance(identity, [])
            if result.intent == "QUERY_BALANCE":
                if not result.query or result.flags:
                    result.query = None
                    result.missing = ["employer"]
                    ledger.set_state(
                        identity,
                        "AWAITING_CLARIFICATION",
                        dict(result=result.model_dump(), field="employer", attempts=0),
                    )
                    return await reply(
                        identity,
                        "NEEDS_CLARIFICATION",
                        phrases.ASK_BALANCE_EMPLOYER,
                        utterance_id=utterance_id,
                    )
                employers = [e for e in employers if normalize(e["name"]) == normalize(result.query)]
            ledger.set_state(identity, "IDLE", {})
            return await answer_balance(identity, employers)
        if result.intent == "UNDO_LAST":
            try:
                batch = ledger.prepare_void(identity, utterance_id=utterance_id, audio_sha256=sha)
            except ValueError:
                return await reply(identity, "ANSWERED", phrases.EMPTY)
            _, undo = ledger.state(identity)
            target = undo["target"]
            employer = next(e["name"] for e in ledger.employers(identity) if e["id"] == target["employer_id"])
            op = dict(
                kind=target["kind"],
                employer=employer,
                date=target["work_date"],
                days=target["days"],
                rate_inr=target["rate_inr"],
                amount_inr=target["amount_inr"],
            )
            return await reply(
                identity,
                "AWAITING_CONFIRM",
                phrases.UNDO_ASK + phrases.preview([op]),
                batch_id=batch,
                confirmation_stage="VOID",
                ops_preview=[op],
                utterance_id=utterance_id,
            )
        if result.intent != "ADD_ENTRIES":
            return await reply(identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id)
        if result.missing:
            field = result.missing[0]
            keypad_meta = ledger.set_clarification_state(
                identity,
                result=result,
                field=field,
                sources=sources,
                keypad_items=keypad_items,
                attempts=0,
            )
            extra = dict(utterance_id=utterance_id)
            if keypad_meta is not None and keypad_eligible_field(result) == field:
                extra["keypad"] = keypad_meta
            return await reply(identity, "NEEDS_CLARIFICATION", phrases.ASK[field], **extra)
        # Reject fractional days other than halves and invalid zero values before read-back.
        if any(
            op["kind"] == "WORK" and (op["days"] <= 0 or op["days"] * 2 % 1 or op["rate_inr"] <= 0)
            for op in result.ops
        ):
            if state == "AWAITING_CLARIFICATION":
                ledger.set_state(identity, "IDLE", {})
            return await reply(identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id)
        warning = phrases.REPLACED if state in {"AWAITING_CONFIRM", "AWAITING_UNDO_CONFIRM"} else ""
        try:
            primary = sources[0]
            batch = ledger.prepare(
                identity,
                result.ops,
                primary["audio_sha256"],
                primary["utterance_id"],
                sources=sources,
                keypad_items=keypad_items,
            )
        except ValueError:
            ledger.set_state(identity, "IDLE", {})
            with ledger.transaction() as conn:
                ledger._mark_sources(conn, identity, [item["utterance_id"] for item in sources], "REJECTED")
                ledger._mark_keypad_inputs(
                    conn,
                    identity,
                    [item["keypad_id"] for item in keypad_items],
                    "REJECTED",
                )
            return await reply(identity, "NEEDS_CLARIFICATION", phrases.AGAIN, utterance_id=utterance_id)
        with ledger.transaction() as conn:
            ledger._mark_sources(
                conn, identity, [item["utterance_id"] for item in sources], "AWAITING_CONFIRM"
            )
            ledger._mark_keypad_inputs(
                conn,
                identity,
                keypad_ids(dict(keypad_inputs=keypad_items)),
                "AWAITING_CONFIRM",
            )
        _, pending = ledger.state(identity)
        return await proposal_reply(
            identity,
            pending,
            prefix=warning,
            utterance_id=utterance_id,
            transcript=transcript,
            primary_utterance_id=primary["utterance_id"],
            source_utterance_ids=[item["utterance_id"] for item in sources],
        )

    def daily_retries(conn, identity, instant):
        start = instant.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        used = conn.scalar(
            select(func.count())
            .select_from(audit)
            .where(
                audit.c.worker_id == identity,
                audit.c.event == "RETRY_RESERVED",
                audit.c.created_at >= start.isoformat(),
                audit.c.created_at < end.isoformat(),
            )
        )
        return used, end

    async def process(identity, record):
        if not record["audio_path"] or not Path(record["audio_path"]).is_file():
            return await reply(
                identity,
                "ERROR",
                phrases.AUDIO_EXPIRED,
                utterance_id=record["id"],
                error_code="audio_expired",
            )
        original = Path(record["audio_path"])
        converted = original.with_suffix(".wav")
        try:
            duration = await convert_to_wav(original, converted)
            result = await app.state.stt.transcribe(converted.read_bytes(), record["original_filename"])
            mark(
                record["id"],
                duration_ms=duration,
                stt_verbatim=result.text,
                stt_request_id=result.request_id,
                status="TRANSCRIBED",
            )
            return await handle(
                identity, record["id"], result.text, record["audio_sha256"], record["created_at"]
            )
        except (SpeechError, AudioError) as exc:
            mark(record["id"], status="FAILED")
            with app.state.ledger.engine.connect() as conn:
                used, _ = daily_retries(conn, identity, now())
            return await reply(
                identity,
                "ERROR",
                phrases.FAILED,
                utterance_id=record["id"],
                retry_allowed=isinstance(exc, SpeechError)
                and record.get("retry_count", 0) < cfg.utterance_retry_limit
                and used < cfg.profile_daily_retry_limit,
                error_code=str(exc),
            )

    @app.get("/api/health")
    def health():
        return dict(
            version="0.1.0",
            mock=cfg.gnani_mock,
            call_budget_left=app.state.budget.remaining,
            provider_credit_balance=None,
            stt="mock" if cfg.gnani_mock else "not_probed",
            tts="mock" if cfg.gnani_mock else "not_probed",
            degraded=app.state.transport.failures >= 5,
            confirm_by_voice=cfg.confirm_by_voice,
        )

    @app.post("/api/profile", status_code=201)
    def profile(body: ProfileInput):
        if cfg.demo_access_code and not hmac.compare_digest(body.access_code, cfg.demo_access_code):
            raise HTTPException(403, "access_code_required")
        identity, token = app.state.ledger.create_profile(body.display_name)
        return dict(worker_id=identity, token=token)

    @app.post("/api/utterance")
    async def utterance(audio: UploadFile = File(...), identity=Depends(worker)):
        async with lock(identity):
            with app.state.ledger.engine.connect() as conn:
                count = len(
                    conn.execute(
                        select(utterances.c.id).where(
                            utterances.c.worker_id == identity,
                            utterances.c.created_at >= now().date().isoformat(),
                        )
                    ).all()
                )
            if count >= cfg.profile_daily_limit:
                raise HTTPException(429, "daily_limit")
            content = await audio.read(8 * 1024 * 1024 + 1)
            if not content or len(content) > 8 * 1024 * 1024:
                raise HTTPException(413, "audio_size")
            utterance_id = uid()
            directory = cfg.data_dir / "profiles" / identity / "audio"
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / f"{utterance_id}.original"
            path.write_bytes(content)
            sha = hashlib.sha256(content).hexdigest()
            record = dict(
                id=utterance_id,
                worker_id=identity,
                audio_path=str(path),
                audio_sha256=sha,
                original_filename=(audio.filename or "clip.webm").replace("\\", "/").rsplit("/", 1)[-1],
                status="RECEIVED",
                created_at=now().isoformat(),
            )
            # Filename survives parse_json updates in its own migrated column.
            with app.state.ledger.transaction() as conn:
                conn.execute(
                    insert(utterances).values(
                        **record,
                    )
                )
            return await process(identity, record)

    @app.post("/api/utterance/{utterance_id}/retry")
    async def retry(utterance_id: str, identity=Depends(worker)):
        async with lock(identity):
            with app.state.ledger.engine.connect() as conn:
                row = (
                    conn.execute(
                        select(utterances).where(
                            utterances.c.id == utterance_id, utterances.c.worker_id == identity
                        )
                    )
                    .mappings()
                    .first()
                )
            if not row or row["status"] != "FAILED":
                raise HTTPException(404, "failed_utterance_not_found")
            with app.state.ledger.engine.connect() as conn:
                newer = conn.scalar(
                    sql_text(
                        "SELECT newer.id FROM utterances newer JOIN utterances current "
                        "ON current.id = :utterance_id AND current.worker_id = :worker "
                        "WHERE newer.worker_id = :worker AND newer.rowid > current.rowid LIMIT 1"
                    ),
                    dict(utterance_id=utterance_id, worker=identity),
                )
            if newer:
                raise HTTPException(409, "retry_superseded")
            record = dict(row)
            record["original_filename"] = row["original_filename"] or "clip.wav"
            if record["audio_path"] and Path(record["audio_path"]).is_file():
                # Reserve before awaiting speech. Failures and interrupted attempts
                # still consume this recording's persisted application retry quota.
                with app.state.ledger.transaction() as conn:
                    instant = now()
                    used, reset = daily_retries(conn, identity, instant)
                    if used >= cfg.profile_daily_retry_limit:
                        raise HTTPException(
                            429,
                            "daily_retry_limit",
                            headers={"Retry-After": str(max(1, int((reset - instant).total_seconds())))},
                        )
                    count = conn.scalar(
                        update(utterances)
                        .where(
                            utterances.c.id == utterance_id,
                            utterances.c.worker_id == identity,
                            utterances.c.status == "FAILED",
                            utterances.c.retry_count < cfg.utterance_retry_limit,
                        )
                        .values(retry_count=utterances.c.retry_count + 1)
                        .returning(utterances.c.retry_count)
                    )
                    if count is None:
                        raise HTTPException(429, "recording_retry_limit")
                    conn.execute(
                        insert(audit).values(
                            worker_id=identity,
                            event="RETRY_RESERVED",
                            detail_json=json.dumps({"utterance_id": utterance_id}),
                            created_at=instant.isoformat(),
                        )
                    )
                record["retry_count"] = count
            return await process(identity, record)

    @app.post("/api/confirm")
    async def confirm(body: ConfirmInput, identity=Depends(worker)):
        async with lock(identity):
            try:
                return await confirmed(identity, body.batch_id, body.answer == "yes")
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc

    @app.post("/api/clarification/keypad")
    async def clarification_keypad(body: KeypadClarificationInput, identity=Depends(worker)):
        async with lock(identity):
            try:
                outcome = app.state.ledger.submit_keypad_clarification(
                    identity,
                    revision=body.revision,
                    field=body.field,
                    value=body.value,
                )
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            if outcome["status"] == "NEEDS_CLARIFICATION":
                next_field = outcome["field"]
                extra = dict(utterance_id=outcome["utterance_id"])
                if outcome.get("keypad") is not None:
                    extra["keypad"] = outcome["keypad"]
                return await reply(
                    identity,
                    "NEEDS_CLARIFICATION",
                    phrases.ASK[next_field],
                    **extra,
                )
            return await proposal_reply(
                identity,
                outcome["pending"],
                utterance_id=outcome["primary_utterance_id"],
                primary_utterance_id=outcome["primary_utterance_id"],
                source_utterance_ids=outcome["source_utterance_ids"],
            )

    @app.get("/api/employers")
    def employer_list(identity=Depends(worker)):
        return app.state.ledger.employers(identity)

    @app.get("/api/ledger")
    def ledger_entries(employer_id: str | None = None, identity=Depends(worker)):
        rows = app.state.ledger.entries(identity, employer_id)
        for row in rows:
            for item in row["sources"]:
                item["audio_url"] = None
                with app.state.ledger.engine.connect() as conn:
                    original_source = conn.scalar(
                        select(utterances.c.audio_path).where(
                            utterances.c.id == item["utterance_id"], utterances.c.worker_id == identity
                        )
                    )
                if original_source and Path(original_source).with_suffix(".wav").exists():
                    item["audio_url"] = app.state.signer.url(Path(original_source).with_suffix(".wav"))
            row["audio_url"] = None
            if row["utterance_id"]:
                with app.state.ledger.engine.connect() as conn:
                    original = conn.scalar(
                        select(utterances.c.audio_path).where(
                            utterances.c.id == row["utterance_id"], utterances.c.worker_id == identity
                        )
                    )
                if original and Path(original).with_suffix(".wav").exists():
                    row["audio_url"] = app.state.signer.url(Path(original).with_suffix(".wav"))
        return rows

    @app.get("/api/balance")
    async def balance(employer_id: str | None = None, identity=Depends(worker)):
        async with lock(identity):
            employers = app.state.ledger.employers(identity)
            if employer_id:
                employers = [e for e in employers if e["id"] == employer_id]
            return await answer_balance(identity, employers)

    @app.get("/api/statement-summary")
    async def statement_summary(employer_id: str = "", month: str = "", identity=Depends(worker)):
        async with lock(identity):
            try:
                snapshot = app.state.ledger.statement_snapshot(identity, employer_id, month)
            except StatementValidationError as exc:
                raise HTTPException(400, str(exc)) from exc
            except StatementNotFoundError as exc:
                raise HTTPException(404, "employer_not_found") from exc
            except StatementLimitError as exc:
                raise HTTPException(413, str(exc)) from exc
            # Same owned, reconciled snapshot as the PDF; no private IDs, audio or raw rows.
            fields = (
                "employer_name",
                "month",
                "generated_at_ist",
                "period_days_display",
                "opening_balance_inr",
                "period_earned_inr",
                "period_received_inr",
                "closing_balance_inr",
            )
            return JSONResponse(
                {field: getattr(snapshot, field) for field in fields},
                headers={"Cache-Control": "private, no-store"},
            )

    @app.get("/api/statement.pdf")
    async def statement_pdf(employer_id: str = "", month: str = "", identity=Depends(worker)):
        async with lock(identity):
            if app.state.pdf_slots.locked():
                raise HTTPException(503, "pdf_renderer_busy")
            try:
                snapshot = app.state.ledger.statement_snapshot(identity, employer_id, month)
                html_doc = render_statement_html(snapshot)
                await app.state.pdf_slots.acquire()
                task = asyncio.create_task(asyncio.to_thread(app.state.pdf_renderer.render_pdf, html_doc))

                def finished(job):
                    app.state.pdf_slots.release()
                    if not job.cancelled():
                        job.exception()  # Consume failures after a timed-out or cancelled request.

                task.add_done_callback(finished)
                try:
                    pdf = await asyncio.wait_for(asyncio.shield(task), timeout=20)
                except TimeoutError:
                    raise HTTPException(503, "pdf_renderer_timeout") from None
                if not isinstance(pdf, bytes) or not pdf.startswith(b"%PDF-"):
                    raise StatementRenderUnavailableError("pdf_renderer_unavailable")
                if len(pdf) > MAX_STATEMENT_PDF_BYTES:
                    raise StatementLimitError("statement_size_limit_exceeded")
            except StatementValidationError as exc:
                raise HTTPException(400, str(exc)) from exc
            except StatementNotFoundError as exc:
                raise HTTPException(404, "employer_not_found") from exc
            except StatementLimitError as exc:
                raise HTTPException(413, str(exc)) from exc
            except (StatementRenderUnavailableError, StatementForbiddenResourceError):
                raise HTTPException(503, "pdf_renderer_unavailable") from None
            return Response(
                content=pdf,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="{safe_statement_filename(employer_id, month)}"'
                    ),
                    "Cache-Control": "private, no-store",
                    "X-Content-Type-Options": "nosniff",
                    "Referrer-Policy": "no-referrer",
                },
            )

    @app.post("/api/entries/{entry_id}/void")
    async def void(entry_id: str, identity=Depends(worker)):
        async with lock(identity):
            try:
                batch = app.state.ledger.prepare_void(identity, entry_id)
            except ValueError as exc:
                raise HTTPException(404, str(exc)) from exc
            _, pending = app.state.ledger.state(identity)
            target = pending["target"]
            employer = next(
                e["name"] for e in app.state.ledger.employers(identity) if e["id"] == target["employer_id"]
            )
            op = dict(
                kind=target["kind"],
                employer=employer,
                date=target["work_date"],
                days=target["days"],
                rate_inr=target["rate_inr"],
                amount_inr=target["amount_inr"],
            )
            return await reply(
                identity,
                "AWAITING_CONFIRM",
                phrases.UNDO_ASK + phrases.preview([op]),
                batch_id=batch,
                confirmation_stage="VOID",
                ops_preview=[op],
            )

    @app.get("/api/integrity")
    def integrity(identity=Depends(worker)):
        return app.state.ledger.integrity(identity)

    @app.get("/api/export.json")
    def export(identity=Depends(worker)):
        return dict(
            employers=app.state.ledger.employers(identity),
            entries=app.state.ledger.entries(identity),
            utterances=app.state.ledger.export_utterances(identity),
            keypad_inputs=app.state.ledger.export_keypad_inputs(identity),
        )

    @app.delete("/api/me", status_code=204)
    async def purge(identity=Depends(worker)):
        async with lock(identity):
            app.state.ledger.purge(identity)
            directory = (cfg.data_dir / "profiles" / identity).resolve()
            root = (cfg.data_dir / "profiles").resolve()
            if directory.is_relative_to(root) and directory != root and directory.exists():
                shutil.rmtree(directory)
        return Response(status_code=204)

    @app.get("/media/{relative:path}")
    def media(relative: str, expires: int, signature: str):
        try:
            return FileResponse(
                app.state.signer.resolve(relative, expires, signature),
                headers={"Cache-Control": "private, no-store"},
            )
        except ValueError as exc:
            raise HTTPException(403, "invalid_media_link") from exc

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(("/api/", "/media/")):
            response.headers.setdefault("Cache-Control", "no-store")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    static = Path("frontend/dist")
    if static.exists():
        app.mount("/", StaticFiles(directory=static, html=True), name="frontend")
    return app


app = create_app()
