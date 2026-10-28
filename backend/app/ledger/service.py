import hashlib
import json
import secrets
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, delete, event, insert, literal_column, select, update

from app.nlu.employers import resolve_employer
from app.nlu.grounding import source_time, validate_grounded_operations
from app.nlu.normalize import normalize
from app.nlu.parse import fill_field, parse

from .hashchain import entry_hash
from .migrations import migrate_schema
from .models import audit, conversation, employers, entries, entry_sources, metadata, utterances, workers
from .provenance import pending_sources, source, source_ids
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
        migrate_schema(self.engine)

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
        previous = (
            conn.execute(select(conversation).where(conversation.c.worker_id == worker)).mappings().first()
        )
        if previous:
            old_payload = json.loads(previous["payload_json"])
            old_ids = self._financial_source_ids(previous["state"], old_payload)
            if not set(old_ids) <= set(source_ids(payload)):
                self._mark_sources(conn, worker, old_ids, "REJECTED")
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
        if row:
            with self.transaction() as conn:
                latest = (
                    conn.execute(select(conversation).where(conversation.c.worker_id == worker))
                    .mappings()
                    .first()
                )
                if latest and datetime.fromisoformat(latest["expires_at"]) > now():
                    return latest["state"], json.loads(latest["payload_json"])
                if latest:
                    payload = json.loads(latest["payload_json"])
                    self._mark_sources(
                        conn, worker, self._financial_source_ids(latest["state"], payload), "REJECTED"
                    )
                    conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
        return "IDLE", {}

    def _financial_source_ids(self, state, payload):
        financial = state in {"AWAITING_CONFIRM", "AWAITING_UNDO_CONFIRM"} or (
            state == "AWAITING_CLARIFICATION"
            and isinstance(payload, dict)
            and payload.get("result", {}).get("intent") == "ADD_ENTRIES"
        )
        return source_ids(payload) if financial else []

    def _mark_sources(self, conn, worker, ids, status):
        if ids:
            query = update(utterances).where(utterances.c.worker_id == worker, utterances.c.id.in_(ids))
            if status != "COMMITTED":
                query = query.where(utterances.c.status != "COMMITTED")
            conn.execute(query.values(status=status))

    def set_state(self, worker, state, payload):
        with self.transaction() as conn:
            self._state(conn, worker, state, payload)

    def prepare(self, worker, ops, audio_sha256="", utterance_id=None, *, sources=None):
        validated = validate_operations(ops, today=now().astimezone(ZoneInfo("Asia/Kolkata")).date())
        sources = pending_sources(utterance_id, audio_sha256, sources)
        batch = uid()
        with self.transaction() as conn:
            self._validate_source(conn, worker, utterance_id, audio_sha256)
            for item in sources:
                self._validate_source(conn, worker, item["utterance_id"], item["audio_sha256"])
            pending_ops = [op.pending_dict() for op in validated]
            decision = self._validate_grounding(conn, worker, pending_ops, sources)
            if any(item["role"] == "IDENTITY_CONFIRMATION" for item in sources):
                raise ValueError("unexpected_identity_source")
            identity = self._identity_details(decision) if decision is not None else None
            if identity:
                for op in pending_ops:
                    op["employer"] = identity["employer_name"]
            stage = (
                "IDENTITY"
                if identity and identity["status"] in {"candidate_question", "new_name_question"}
                else "FINAL"
            )
            self._state(
                conn,
                worker,
                "AWAITING_CONFIRM",
                dict(
                    batch_id=batch,
                    stage=stage,
                    ops=pending_ops,
                    audio_sha256=audio_sha256,
                    utterance_id=utterance_id,
                    sources=sources,
                    input_mode="speech" if sources else "internal",
                    identity_decision=identity,
                ),
            )
        return batch

    def _validate_grounding(self, conn, worker, ops, sources):
        if not sources:
            # Internal seeds/tests can construct strictly validated ledger rows.
            # There is no public endpoint accepting arbitrary operation JSON.
            return None
        recordings = []
        all_recordings = []
        for item in sources:
            row = (
                conn.execute(
                    select(utterances, literal_column("utterances.rowid").label("source_order")).where(
                        utterances.c.worker_id == worker,
                        utterances.c.id == item["utterance_id"],
                        utterances.c.audio_sha256 == item["audio_sha256"],
                    )
                )
                .mappings()
                .first()
            )
            if row is None or (all_recordings and row["source_order"] <= all_recordings[-1]["source_order"]):
                raise ValueError("invalid_speech_sources")
            all_recordings.append(row)
            if item["role"] in {"STATEMENT", "CLARIFICATION"}:
                recordings.append(row)
            elif item["role"] == "IDENTITY_CONFIRMATION":
                if parse(row["stt_verbatim"] or "").intent != "CONFIRM_YES":
                    raise ValueError("invalid_identity_confirmation")
            else:
                raise ValueError("invalid_speech_sources")
        if not recordings:
            raise ValueError("invalid_speech_sources")
        anchor = source_time(recordings[0]["created_at"])
        known_rows = [
            dict(id=row["id"], name=row["name"])
            for row in conn.execute(
                select(employers.c.id, employers.c.name, employers.c.created_at).where(
                    employers.c.worker_id == worker
                )
            ).mappings()
            if source_time(row["created_at"]) <= anchor
        ]
        known = [row["name"] for row in known_rows]
        validate_grounded_operations(ops, recordings, known)
        replayed = parse(recordings[0]["stt_verbatim"], employers=known, today=anchor.date())
        for row in recordings[1:]:
            replayed = fill_field(replayed, replayed.missing[0], row["stt_verbatim"], employers=known)
        decision = resolve_employer(replayed.spoken_employer, known_rows, intent="ADD_ENTRIES")
        if decision.status not in {"exact", "auto_match", "candidate_question", "new_name_question"}:
            raise ValueError("unresolved_employer")
        allowed = {normalize(decision.employer_name)}
        if replayed.spoken_employer:
            allowed.add(normalize(replayed.spoken_employer))
        if any(normalize(op["employer"]) not in allowed for op in ops):
            raise ValueError("ungrounded_employer")
        return decision

    @staticmethod
    def _identity_details(decision):
        return dict(
            status=decision.status,
            employer_id=decision.employer_id,
            employer_name=decision.employer_name,
            spoken_name=decision.spoken_name,
        )

    @staticmethod
    def _identity_binding(worker, payload):
        """Exact server consent scope, outside the historical financial chain."""
        return dict(
            worker_id=worker,
            identity_batch_id=payload.get("identity_batch_id"),
            final_batch_id=payload["batch_id"],
            ops=payload["ops"],
            sources=payload["sources"],
            identity_decision=payload["identity_decision"],
            input_mode=payload["input_mode"],
        )

    def _check_identity(self, conn, worker, payload, decision, *, require_acceptance):
        expected = self._identity_details(decision) if decision is not None else None
        if payload.get("identity_decision") != expected:
            raise ValueError("invalid_identity_decision")
        if decision is None:
            if payload.get("identity_ack_id") is not None:
                raise ValueError("unexpected_identity_acknowledgement")
            return
        if any(normalize(op["employer"]) != normalize(decision.employer_name) for op in payload["ops"]):
            raise ValueError("ungrounded_employer")
        if decision.employer_id is not None:
            owned = conn.execute(
                select(employers.c.name).where(
                    employers.c.id == decision.employer_id, employers.c.worker_id == worker
                )
            ).first()
            if owned is None or normalize(owned.name) != normalize(decision.employer_name):
                raise ValueError("invalid_candidate_employer")
        elif conn.scalar(
            select(employers.c.id).where(
                employers.c.worker_id == worker, employers.c.name_norm == normalize(decision.employer_name)
            )
        ):
            raise ValueError("identity_resolution_changed")
        needed = decision.status in {"candidate_question", "new_name_question"}
        if not needed:
            if payload.get("identity_ack_id") is not None or any(
                item["role"] == "IDENTITY_CONFIRMATION" for item in payload["sources"]
            ):
                raise ValueError("unexpected_identity_acknowledgement")
            return
        if require_acceptance:
            identity_id = payload.get("identity_ack_id")
            if type(identity_id) is not int:
                raise ValueError("identity_acknowledgement_required")
            accepted = conn.execute(
                select(audit.c.detail_json).where(
                    audit.c.id == identity_id,
                    audit.c.worker_id == worker,
                    audit.c.event == "IDENTITY_ACKNOWLEDGED",
                )
            ).first()
            expected_binding = self._identity_binding(worker, payload)
            if accepted is None or json.loads(accepted.detail_json) != expected_binding:
                raise ValueError("invalid_identity_acknowledgement")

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

    def prepare_void(self, worker, entry_id=None, *, utterance_id=None, audio_sha256=""):
        with self.transaction() as conn:
            sources = pending_sources(utterance_id, audio_sha256)
            self._validate_source(conn, worker, utterance_id, audio_sha256)
            active = self._active(conn, worker)
            target = next((r for r in reversed(active) if entry_id is None or r["id"] == entry_id), None)
            if not target:
                raise ValueError("entry_not_found")
            batch = uid()
            self._state(
                conn,
                worker,
                "AWAITING_UNDO_CONFIRM",
                dict(
                    batch_id=batch,
                    target=target,
                    utterance_id=utterance_id,
                    audio_sha256=audio_sha256,
                    sources=sources,
                ),
            )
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
        return row["id"]

    def _attach_sources(self, conn, worker, entry_id, sources):
        for position, item in enumerate(sources):
            conn.execute(
                insert(entry_sources).values(entry_id=entry_id, worker_id=worker, position=position, **item)
            )

    def confirm(self, worker, batch, answer, *, confirmation_source=None):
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
            confirmation = None
            if confirmation_source is not None:
                if type(confirmation_source) is not dict or set(confirmation_source) != {
                    "utterance_id",
                    "audio_sha256",
                }:
                    raise ValueError("invalid_confirmation_source")
                self._validate_source(
                    conn, worker, confirmation_source["utterance_id"], confirmation_source["audio_sha256"]
                )
                if confirmation_source["utterance_id"] is None:
                    raise ValueError("invalid_confirmation_source")
                confirmation = source(**confirmation_source, role="CONFIRMATION")
                if confirmation["utterance_id"] in source_ids(payload):
                    raise ValueError("reused_confirmation_source")
            if state["state"] == "AWAITING_CONFIRM" and answer:
                if type(payload.get("stage")) is not str or payload["stage"] not in {"IDENTITY", "FINAL"}:
                    raise ValueError("invalid_confirmation_stage")
                if payload["stage"] == "IDENTITY":
                    sources = pending_sources(
                        payload.get("utterance_id"), payload.get("audio_sha256", ""), payload.get("sources")
                    )
                    if payload.get("input_mode") != "speech" or not sources:
                        raise ValueError("invalid_pending_input_mode")
                    if any(item["role"] == "IDENTITY_CONFIRMATION" for item in sources):
                        raise ValueError("unexpected_identity_source")
                    validated = validate_operations(
                        payload.get("ops"), today=now().astimezone(ZoneInfo("Asia/Kolkata")).date()
                    )
                    decision = self._validate_grounding(
                        conn, worker, [op.pending_dict() for op in validated], sources
                    )
                    self._check_identity(conn, worker, payload, decision, require_acceptance=False)
                    if decision.status not in {"candidate_question", "new_name_question"}:
                        raise ValueError("invalid_identity_stage")
                    if confirmation:
                        sources.append(
                            source(
                                confirmation["utterance_id"],
                                confirmation["audio_sha256"],
                                "IDENTITY_CONFIRMATION",
                            )
                        )
                        # Revalidate the full chronology and positive identity transcript.
                        self._validate_grounding(
                            conn, worker, [op.pending_dict() for op in validated], sources
                        )
                    successor = dict(payload)
                    successor.update(stage="FINAL", batch_id=uid(), identity_batch_id=batch, sources=sources)
                    accepted = conn.execute(
                        insert(audit).values(
                            worker_id=worker,
                            event="IDENTITY_ACKNOWLEDGED",
                            detail_json=json.dumps(
                                self._identity_binding(worker, successor), ensure_ascii=False
                            ),
                            created_at=now().isoformat(),
                        )
                    )
                    successor["identity_ack_id"] = accepted.inserted_primary_key[0]
                    self._state(conn, worker, "AWAITING_CONFIRM", successor)
                    self._mark_sources(conn, worker, source_ids(successor), "AWAITING_CONFIRM")
                    return
            if answer:
                sources = pending_sources(
                    payload.get("utterance_id"), payload.get("audio_sha256", ""), payload.get("sources")
                )
                numeric_sources = list(sources)
                for item in sources:
                    self._validate_source(conn, worker, item["utterance_id"], item["audio_sha256"])
                if confirmation:
                    sources.append(confirmation)
                if state["state"] == "AWAITING_UNDO_CONFIRM":
                    proposal = payload.get("target")
                    if type(proposal) is not dict or type(proposal.get("id")) is not str:
                        raise ValueError("invalid_undo_target")
                    # Read authoritative fields, not mutable snapshot metadata.
                    target = next((r for r in self._active(conn, worker) if r["id"] == proposal["id"]), None)
                    if target is None:
                        raise ValueError("entry_already_voided")
                    entry_id = self._append(
                        conn,
                        worker,
                        dict(
                            employer_id=target["employer_id"],
                            kind="VOID",
                            work_date=target["work_date"],
                            voids_entry_id=target["id"],
                            utterance_id=payload.get("utterance_id"),
                            audio_sha256=payload.get("audio_sha256", ""),
                        ),
                    )
                    self._attach_sources(conn, worker, entry_id, sources)
                else:
                    if "target" in payload or not {"ops", "audio_sha256", "utterance_id"} <= payload.keys():
                        raise ValueError("invalid_pending_batch")
                    validated = validate_operations(
                        payload.get("ops"), today=now().astimezone(ZoneInfo("Asia/Kolkata")).date()
                    )
                    if payload.get("input_mode") != ("speech" if numeric_sources else "internal"):
                        raise ValueError("invalid_pending_input_mode")
                    decision = self._validate_grounding(
                        conn, worker, [op.pending_dict() for op in validated], numeric_sources
                    )
                    self._check_identity(conn, worker, payload, decision, require_acceptance=True)
                    self._validate_source(
                        conn, worker, payload.get("utterance_id"), payload.get("audio_sha256", "")
                    )
                    for op in validated:
                        employer_id = decision.employer_id if decision is not None else None
                        employer_id = employer_id or conn.scalar(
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
                        entry_id = self._append(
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
                        self._attach_sources(conn, worker, entry_id, sources)
            ids = source_ids(payload)
            if confirmation:
                ids.append(confirmation["utterance_id"])
            self._mark_sources(conn, worker, ids, "COMMITTED" if answer else "REJECTED")
            conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
            conn.execute(
                insert(audit).values(
                    worker_id=worker,
                    event="CONFIRMED" if answer else "REJECTED",
                    detail_json=json.dumps(
                        {
                            "batch_id": batch,
                            "source_utterance_ids": ids,
                            "confirmation_method": "voice" if confirmation else "button",
                        }
                    ),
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
            sources = (
                conn.execute(
                    select(
                        entry_sources,
                        utterances.c.original_filename,
                        utterances.c.stt_verbatim,
                        utterances.c.created_at,
                    )
                    .join(utterances, entry_sources.c.utterance_id == utterances.c.id)
                    .where(entry_sources.c.worker_id == worker, utterances.c.worker_id == worker)
                    .order_by(entry_sources.c.position)
                )
                .mappings()
                .all()
            )
            by_entry = {}
            for item in sources:
                by_entry.setdefault(item["entry_id"], []).append(dict(item))
        voided = {r["voids_entry_id"] for r in rows if r["kind"] == "VOID"}
        for row in rows:
            row["status"] = "VOIDED" if row["id"] in voided else "ACTIVE"
            row["sources"] = by_entry.get(row["id"], [])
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
            for table in (conversation, audit, entry_sources, entries, utterances, employers):
                conn.execute(delete(table).where(table.c.worker_id == worker))
            conn.execute(delete(workers).where(workers.c.id == worker))

    def export_utterances(self, worker):
        with self.engine.connect() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    select(
                        utterances.c.id,
                        utterances.c.original_filename,
                        utterances.c.audio_sha256,
                        utterances.c.stt_verbatim,
                        utterances.c.stt_itn,
                        utterances.c.status,
                        utterances.c.created_at,
                    )
                    .where(utterances.c.worker_id == worker)
                    .order_by(utterances.c.created_at, utterances.c.id)
                ).mappings()
            ]
