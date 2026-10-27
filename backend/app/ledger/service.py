import hashlib
import json
import secrets
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, delete, event, insert, select, update

from app.nlu.normalize import normalize

from .hashchain import entry_hash
from .models import audit, conversation, employers, entries, metadata, utterances, workers
from .validation import validate_operations


def now():
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def uid():
    return uuid.uuid4().hex


class Ledger:
    def __init__(self, db_url: str):
        if db_url.startswith("sqlite:///") and not db_url.endswith(":memory:"):
            Path(db_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(db_url, connect_args={"check_same_thread": False, "timeout": 15})

        @event.listens_for(self.engine, "connect")
        def configure(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")
            dbapi_conn.execute("PRAGMA journal_mode=WAL")

        metadata.create_all(self.engine)

    @contextmanager
    def transaction(self):
        with self.engine.connect() as conn:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def create_profile(self, display_name=None):
        worker, token = uid(), secrets.token_urlsafe(32)
        with self.transaction() as conn:
            conn.execute(
                insert(workers).values(
                    id=worker,
                    display_name=display_name,
                    token_hash=hashlib.sha256(token.encode()).hexdigest(),
                    created_at=now().isoformat(),
                )
            )
        return worker, token

    def authenticate(self, token):
        with self.engine.connect() as conn:
            return conn.scalar(
                select(workers.c.id).where(workers.c.token_hash == hashlib.sha256(token.encode()).hexdigest())
            )

    def _state(self, conn, worker, state, payload):
        conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
        conn.execute(
            insert(conversation).values(
                worker_id=worker,
                state=state,
                payload_json=json.dumps(payload, ensure_ascii=False),
                expires_at=(now() + timedelta(minutes=5)).isoformat(),
            )
        )

    def state(self, worker):
        with self.engine.connect() as conn:
            row = (
                conn.execute(select(conversation).where(conversation.c.worker_id == worker))
                .mappings()
                .first()
            )
        if row and datetime.fromisoformat(row["expires_at"]) > now():
            return row["state"], json.loads(row["payload_json"])
        return "IDLE", {}

    def set_state(self, worker, state, payload):
        with self.transaction() as conn:
            self._state(conn, worker, state, payload)

    def prepare(self, worker, ops, audio_sha256="", utterance_id=None):
        validated = validate_operations(ops, today=now().astimezone(ZoneInfo("Asia/Kolkata")).date())
        batch = uid()
        with self.transaction() as conn:
            self._validate_source(conn, worker, utterance_id, audio_sha256)
            self._state(
                conn,
                worker,
                "AWAITING_CONFIRM",
                dict(
                    batch_id=batch,
                    ops=[op.pending_dict() for op in validated],
                    audio_sha256=audio_sha256,
                    utterance_id=utterance_id,
                ),
            )
        return batch

    def _validate_source(self, conn, worker, utterance_id, audio_sha256):
        if type(audio_sha256) is not str:
            raise ValueError("invalid_audio_evidence")
        if utterance_id is not None:
            if type(utterance_id) is not str or not utterance_id:
                raise ValueError("invalid_utterance_source")
            source = conn.execute(
                select(utterances.c.audio_sha256).where(
                    utterances.c.id == utterance_id, utterances.c.worker_id == worker
                )
            ).first()
            if source is None or source.audio_sha256 != audio_sha256:
                raise ValueError("invalid_utterance_source")

    def _active(self, conn, worker):
        rows = list(
            conn.execute(
                select(entries).where(entries.c.worker_id == worker).order_by(entries.c.seq)
            ).mappings()
        )
        voided = {r["voids_entry_id"] for r in rows if r["kind"] == "VOID"}
        return [dict(r) for r in rows if r["kind"] != "VOID" and r["id"] not in voided]

    def prepare_void(self, worker, entry_id=None):
        with self.transaction() as conn:
            active = self._active(conn, worker)
            target = next((r for r in reversed(active) if entry_id is None or r["id"] == entry_id), None)
            if not target:
                raise ValueError("entry_not_found")
            batch = uid()
            self._state(conn, worker, "AWAITING_UNDO_CONFIRM", dict(batch_id=batch, target=target))
        return batch

    def _append(self, conn, worker, values):
        head = (
            conn.scalar(
                select(entries.c.entry_hash)
                .where(entries.c.worker_id == worker)
                .order_by(entries.c.seq.desc())
                .limit(1)
            )
            or "0" * 64
        )
        row = dict(
            id=uid(),
            worker_id=worker,
            employer_id=None,
            utterance_id=None,
            kind=None,
            work_date=None,
            days=None,
            rate_inr=None,
            amount_inr=0,
            voids_entry_id=None,
            audio_sha256="",
            prev_hash=head,
            created_at=now().isoformat(),
        )
        row.update(values)
        row["entry_hash"] = entry_hash(row)
        conn.execute(insert(entries).values(**row))

    def confirm(self, worker, batch, answer):
        if type(answer) is not bool:
            raise ValueError("boolean_confirmation_required")
        with self.transaction() as conn:
            state = (
                conn.execute(select(conversation).where(conversation.c.worker_id == worker))
                .mappings()
                .first()
            )
            if not state or state["state"] not in {"AWAITING_CONFIRM", "AWAITING_UNDO_CONFIRM"}:
                raise ValueError("no_pending_batch")
            payload = json.loads(state["payload_json"])
            if type(payload) is not dict:
                raise ValueError("invalid_pending_batch")
            if payload.get("batch_id") != batch or datetime.fromisoformat(state["expires_at"]) <= now():
                raise ValueError("batch_expired_or_replaced")
            if answer:
                if state["state"] == "AWAITING_UNDO_CONFIRM":
                    proposal = payload.get("target")
                    if type(proposal) is not dict or type(proposal.get("id")) is not str:
                        raise ValueError("invalid_undo_target")
                    # Read authoritative fields, not mutable snapshot metadata.
                    target = next((r for r in self._active(conn, worker) if r["id"] == proposal["id"]), None)
                    if target is None:
                        raise ValueError("entry_already_voided")
                    self._append(
                        conn,
                        worker,
                        dict(
                            employer_id=target["employer_id"],
                            kind="VOID",
                            work_date=target["work_date"],
                            voids_entry_id=target["id"],
                        ),
                    )
                else:
                    if "target" in payload or not {"ops", "audio_sha256", "utterance_id"} <= payload.keys():
                        raise ValueError("invalid_pending_batch")
                    validated = validate_operations(
                        payload.get("ops"), today=now().astimezone(ZoneInfo("Asia/Kolkata")).date()
                    )
                    self._validate_source(
                        conn, worker, payload.get("utterance_id"), payload.get("audio_sha256", "")
                    )
                    for op in validated:
                        employer_id = conn.scalar(
                            select(employers.c.id).where(
                                employers.c.worker_id == worker,
                                employers.c.name_norm == normalize(op.employer),
                            )
                        )
                        if not employer_id:
                            employer_id = uid()
                            conn.execute(
                                insert(employers).values(
                                    id=employer_id,
                                    worker_id=worker,
                                    name=op.employer,
                                    name_norm=normalize(op.employer),
                                    created_at=now().isoformat(),
                                )
                            )
                        self._append(
                            conn,
                            worker,
                            dict(
                                employer_id=employer_id,
                                utterance_id=payload.get("utterance_id"),
                                kind=op.kind,
                                work_date=op.work_date,
                                days=op.days,
                                rate_inr=op.rate_inr,
                                amount_inr=op.amount_inr,
                                audio_sha256=payload.get("audio_sha256", ""),
                            ),
                        )
            if payload.get("utterance_id"):
                conn.execute(
                    update(utterances)
                    .where(utterances.c.id == payload["utterance_id"], utterances.c.worker_id == worker)
                    .values(status="COMMITTED" if answer else "REJECTED")
                )
            conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
            conn.execute(
                insert(audit).values(
                    worker_id=worker,
                    event="CONFIRMED" if answer else "REJECTED",
                    detail_json=json.dumps({"batch_id": batch}),
                    created_at=now().isoformat(),
                )
            )

    def entries(self, worker, employer_id=None):
        with self.engine.connect() as conn:
            rows = [
                dict(r)
                for r in conn.execute(
                    select(entries).where(entries.c.worker_id == worker).order_by(entries.c.seq.desc())
                ).mappings()
            ]
        voided = {r["voids_entry_id"] for r in rows if r["kind"] == "VOID"}
        for row in rows:
            row["status"] = "VOIDED" if row["id"] in voided else "ACTIVE"
        return [r for r in rows if employer_id is None or r["employer_id"] == employer_id]

    def employers(self, worker):
        with self.engine.connect() as conn:
            active = self._active(conn, worker)
            result = []
            for emp in conn.execute(select(employers).where(employers.c.worker_id == worker)).mappings():
                rows = [r for r in active if r["employer_id"] == emp["id"]]
                earned = sum(r["amount_inr"] for r in rows if r["kind"] == "WORK")
                received = sum(r["amount_inr"] for r in rows if r["kind"] in {"PAYMENT", "ADVANCE"})
                result.append(
                    dict(
                        id=emp["id"],
                        name=emp["name"],
                        earned=earned,
                        received=received,
                        balance_inr=earned - received,
                        days_total=sum(r["days"] or 0 for r in rows),
                        last_entry_date=max((r["work_date"] for r in rows), default=None),
                    )
                )
        return sorted(result, key=lambda e: e["balance_inr"], reverse=True)

    def integrity(self, worker):
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(entries).where(entries.c.worker_id == worker).order_by(entries.c.seq)
            ).mappings()
            head = "0" * 64
            for row in rows:
                if row["prev_hash"] != head or row["entry_hash"] != entry_hash(dict(row)):
                    return dict(status="BROKEN", first_broken_entry=row["id"])
                head = row["entry_hash"]
        return dict(status="OK", first_broken_entry=None, head=head)

    def purge(self, worker):
        with self.transaction() as conn:
            # This explicit user-requested purge is the sole append-only exception.
            conn.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            for table in (conversation, audit, entries, utterances, employers):
                conn.execute(delete(table).where(table.c.worker_id == worker))
            conn.execute(delete(workers).where(workers.c.id == worker))
