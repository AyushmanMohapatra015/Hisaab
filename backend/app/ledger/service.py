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
from app.nlu.grounding import replay_grounded_parse, source_time, validate_grounded_operations
from app.nlu.normalize import normalize
from app.nlu.parse import ParseResult, fill_keypad_field, keypad_eligible_field, parse, validate_keypad_rupees
from app.pdf.statement import (
    StatementData,
    StatementLimitError,
    StatementNotFoundError,
    build_statement_data,
    parse_statement_month,
    validate_employer_id_input,
)

from .gates import GateEvaluation, GatePolicy, evaluate_gates
from .hashchain import entry_hash
from .migrations import migrate_schema
from .models import (
    audit,
    conversation,
    employers,
    entries,
    entry_keypad_inputs,
    entry_sources,
    keypad_inputs,
    metadata,
    utterances,
    workers,
)
from .provenance import (
    STAGE_CONFIRMATION_ORDER,
    entry_source_item,
    keypad_ids,
    keypad_record_digest,
    keypad_source,
    numeric_sources,
    pending_keypad_inputs,
    pending_sources,
    source,
    source_ids,
)
from .validation import validate_operations

VALID_ADD_STAGES = ("IDENTITY", "PLAUSIBILITY", "DUPLICATE", "FINAL")
STAGE_AUDIT_EVENTS = {
    "IDENTITY": "IDENTITY_ACKNOWLEDGED",
    "PLAUSIBILITY": "PLAUSIBILITY_ACKNOWLEDGED",
    "DUPLICATE": "DUPLICATE_ACKNOWLEDGED",
}
STAGE_SOURCE_ROLES = {
    "IDENTITY": "IDENTITY_CONFIRMATION",
    "PLAUSIBILITY": "PLAUSIBILITY_CONFIRMATION",
    "DUPLICATE": "DUPLICATE_CONFIRMATION",
}


def now():
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def uid():
    return uuid.uuid4().hex


class Ledger:
    def __init__(self, db_url: str, *, gate_policy: GatePolicy | None = None):
        self.gate_policy = gate_policy if gate_policy is not None else GatePolicy()
        if not isinstance(self.gate_policy, GatePolicy):
            raise ValueError("invalid_gate_policy")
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
            old_keypad_ids = self._financial_keypad_ids(previous["state"], old_payload)
            if not set(old_keypad_ids) <= set(keypad_ids(payload)):
                self._mark_keypad_inputs(conn, worker, old_keypad_ids, "REJECTED")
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
                    self._mark_keypad_inputs(
                        conn,
                        worker,
                        self._financial_keypad_ids(latest["state"], payload),
                        "REJECTED",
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

    def _financial_keypad_ids(self, state, payload):
        financial = state in {"AWAITING_CONFIRM", "AWAITING_UNDO_CONFIRM"} or (
            state == "AWAITING_CLARIFICATION"
            and isinstance(payload, dict)
            and payload.get("result", {}).get("intent") == "ADD_ENTRIES"
        )
        return keypad_ids(payload) if financial else []

    def _mark_sources(self, conn, worker, ids, status):
        if ids:
            query = update(utterances).where(utterances.c.worker_id == worker, utterances.c.id.in_(ids))
            if status != "COMMITTED":
                query = query.where(utterances.c.status != "COMMITTED")
            conn.execute(query.values(status=status))

    def _mark_keypad_inputs(self, conn, worker, ids, status):
        if ids:
            query = update(keypad_inputs).where(
                keypad_inputs.c.worker_id == worker,
                keypad_inputs.c.id.in_(ids),
            )
            if status != "COMMITTED":
                query = query.where(keypad_inputs.c.status != "COMMITTED")
            conn.execute(query.values(status=status))

    @staticmethod
    def _clarification_step_count(sources, keypad_items) -> int:
        speech_steps = sum(
            1 for item in (sources or []) if type(item) is dict and item.get("role") == "CLARIFICATION"
        )
        typed_steps = len(keypad_items or []) if type(keypad_items) is list else 0
        return speech_steps + typed_steps

    def _issue_keypad_revision(
        self,
        conn,
        worker: str,
        *,
        utterance_id: str,
        audio_sha256: str,
        field: str,
        step_index: int,
    ) -> str:
        self._validate_source(conn, worker, utterance_id, audio_sha256)
        if utterance_id is None or field not in {"rate", "amount"}:
            raise ValueError("invalid_keypad_issuance")
        if type(step_index) is not int or step_index < 0:
            raise ValueError("invalid_clarification_step")
        revision = uid()
        detail = dict(
            worker_id=worker,
            utterance_id=utterance_id,
            audio_sha256=audio_sha256,
            revision=revision,
            field=field,
            step_index=step_index,
        )
        conn.execute(
            insert(audit).values(
                worker_id=worker,
                event="KEYPAD_REVISION_ISSUED",
                detail_json=json.dumps(detail, ensure_ascii=False),
                created_at=now().isoformat(),
            )
        )
        return revision

    def set_clarification_state(
        self,
        worker: str,
        *,
        result: ParseResult,
        field: str,
        sources: list[dict],
        keypad_items: list[dict] | None = None,
        attempts: int = 0,
    ) -> dict | None:
        with self.transaction() as conn:
            return self._set_clarification_state_in_tx(
                conn,
                worker,
                result=result,
                field=field,
                sources=sources,
                keypad_items=keypad_items,
                attempts=attempts,
            )

    def _set_clarification_state_in_tx(
        self,
        conn,
        worker: str,
        *,
        result: ParseResult,
        field: str,
        sources: list[dict],
        keypad_items: list[dict] | None = None,
        attempts: int = 0,
    ) -> dict | None:
        if not sources:
            raise ValueError("missing_speech_sources")
        primary = sources[0]
        validated_sources = pending_sources(primary["utterance_id"], primary["audio_sha256"], sources)
        validated_keypad = pending_keypad_inputs(primary["utterance_id"], keypad_items)
        if not validated_keypad:
            # Preserve legacy voice-only order before allowing a first typed step.
            index = 0
            for item in validated_sources:
                if item["role"] == "CLARIFICATION":
                    if "step_index" not in item:
                        item["step_index"] = index
                    index += 1

        eligible = keypad_eligible_field(result)
        keypad_meta = None
        payload = dict(
            result=result.model_dump(),
            field=field,
            sources=validated_sources,
            keypad_inputs=validated_keypad,
            attempts=attempts,
        )
        if eligible is not None and eligible == field:
            step_idx = self._clarification_step_count(validated_sources, validated_keypad)
            revision = self._issue_keypad_revision(
                conn,
                worker,
                utterance_id=primary["utterance_id"],
                audio_sha256=primary["audio_sha256"],
                field=field,
                step_index=step_idx,
            )
            payload["clarification_revision"] = revision
            payload["clarification_step"] = step_idx
            keypad_meta = dict(field=field, revision=revision)
        self._state(conn, worker, "AWAITING_CLARIFICATION", payload)
        return keypad_meta

    def submit_keypad_clarification(
        self,
        worker: str,
        *,
        revision: str,
        field: str,
        value: str,
    ) -> dict:
        rupees = validate_keypad_rupees(value)
        if (
            type(revision) is not str
            or not revision
            or type(field) is not str
            or field not in {"rate", "amount"}
        ):
            raise ValueError("invalid_keypad_input")
        with self.transaction() as conn:
            current_time = now().astimezone(ZoneInfo("Asia/Kolkata"))
            row = (
                conn.execute(select(conversation).where(conversation.c.worker_id == worker))
                .mappings()
                .first()
            )
            if not row:
                raise ValueError("no_pending_clarification")
            if datetime.fromisoformat(row["expires_at"]) <= current_time:
                expired_payload = json.loads(row["payload_json"])
                self._mark_sources(
                    conn,
                    worker,
                    self._financial_source_ids(row["state"], expired_payload),
                    "REJECTED",
                )
                self._mark_keypad_inputs(
                    conn,
                    worker,
                    self._financial_keypad_ids(row["state"], expired_payload),
                    "REJECTED",
                )
                conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
                conn.commit()
                raise ValueError("clarification_expired_or_replaced")
            if row["state"] != "AWAITING_CLARIFICATION":
                raise ValueError("no_pending_clarification")
            payload = json.loads(row["payload_json"])
            if type(payload) is not dict:
                raise ValueError("invalid_pending_clarification")
            parsed_dict = payload.get("result")
            if type(parsed_dict) is not dict or parsed_dict.get("intent") != "ADD_ENTRIES":
                raise ValueError("no_pending_clarification")
            result = ParseResult.model_validate(parsed_dict)
            eligible = keypad_eligible_field(result)
            pending_field = payload.get("field")
            if eligible is None or pending_field != eligible:
                raise ValueError("clarification_not_keypad_eligible")
            if field != pending_field:
                raise ValueError("clarification_field_mismatch")
            if payload.get("clarification_revision") != revision:
                raise ValueError("clarification_expired_or_replaced")

            raw_sources = payload.get("sources")
            if type(raw_sources) is not list or not raw_sources:
                raise ValueError("missing_speech_sources")
            primary = raw_sources[0]
            if type(primary) is not dict:
                raise ValueError("missing_speech_sources")
            utterance_id = primary.get("utterance_id")
            audio_sha256 = primary.get("audio_sha256", "")
            sources = pending_sources(utterance_id, audio_sha256, raw_sources)
            prior_keypad = pending_keypad_inputs(utterance_id, payload.get("keypad_inputs"))
            step_index = self._clarification_step_count(sources, prior_keypad)
            if payload.get("clarification_step") != step_index:
                raise ValueError("invalid_clarification_step")

            # Verify authoritative issuance audit row and that revision was never consumed
            existing_keypad = conn.scalar(
                select(keypad_inputs.c.id).where(keypad_inputs.c.revision == revision)
            )
            if existing_keypad is not None:
                raise ValueError("clarification_expired_or_replaced")
            issued_ok = False
            for audit_row in conn.execute(
                select(audit.c.detail_json).where(
                    audit.c.worker_id == worker,
                    audit.c.event == "KEYPAD_REVISION_ISSUED",
                )
            ):
                try:
                    detail = json.loads(audit_row.detail_json)
                except (TypeError, ValueError):
                    continue
                if type(detail) is dict and detail == dict(
                    worker_id=worker,
                    utterance_id=utterance_id,
                    audio_sha256=audio_sha256,
                    revision=revision,
                    field=field,
                    step_index=step_index,
                ):
                    issued_ok = True
                    break
            if not issued_ok:
                raise ValueError("clarification_expired_or_replaced")

            updated_result = fill_keypad_field(result, field, value)
            keypad_id = uid()
            digest = keypad_record_digest(
                worker_id=worker,
                utterance_id=utterance_id,
                revision=revision,
                step_index=step_index,
                field=field,
                value_inr=rupees,
            )
            initial_status = "AWAITING_CLARIFICATION" if updated_result.missing else "AWAITING_CONFIRM"
            conn.execute(
                insert(keypad_inputs).values(
                    id=keypad_id,
                    worker_id=worker,
                    utterance_id=utterance_id,
                    revision=revision,
                    step_index=step_index,
                    field=field,
                    value_inr=rupees,
                    record_sha256=digest,
                    status=initial_status,
                    created_at=current_time.isoformat(),
                )
            )
            accepted_detail = dict(
                worker_id=worker,
                keypad_id=keypad_id,
                utterance_id=utterance_id,
                revision=revision,
                step_index=step_index,
                field=field,
                value_inr=rupees,
                record_sha256=digest,
            )
            conn.execute(
                insert(audit).values(
                    worker_id=worker,
                    event="KEYPAD_INPUT_ACCEPTED",
                    detail_json=json.dumps(accepted_detail, ensure_ascii=False),
                    created_at=current_time.isoformat(),
                )
            )
            new_keypad_list = [
                *prior_keypad,
                keypad_source(
                    keypad_id,
                    utterance_id=utterance_id,
                    revision=revision,
                    step_index=step_index,
                    field=field,
                    value_inr=rupees,
                    record_sha256=digest,
                ),
            ]
            attempts = payload.get("attempts", 0)
            if updated_result.missing:
                next_field = updated_result.missing[0]
                keypad_meta = self._set_clarification_state_in_tx(
                    conn,
                    worker,
                    result=updated_result,
                    field=next_field,
                    sources=sources,
                    keypad_items=new_keypad_list,
                    attempts=attempts,
                )
                return dict(
                    status="NEEDS_CLARIFICATION",
                    field=next_field,
                    keypad=keypad_meta,
                    utterance_id=utterance_id,
                )

            if any(
                op["kind"] == "WORK" and (op["days"] <= 0 or op["days"] * 2 % 1 or op["rate_inr"] <= 0)
                for op in updated_result.ops
            ):
                raise ValueError("invalid_days")

            batch, pending_payload = self._prepare_in_tx(
                conn,
                worker,
                updated_result.ops,
                audio_sha256,
                utterance_id,
                sources=sources,
                keypad_items=new_keypad_list,
                current_time=current_time,
            )
            self._mark_sources(conn, worker, [item["utterance_id"] for item in sources], "AWAITING_CONFIRM")
            self._mark_keypad_inputs(
                conn,
                worker,
                [item["keypad_id"] for item in new_keypad_list],
                "AWAITING_CONFIRM",
            )
            return dict(
                status="AWAITING_CONFIRM",
                batch_id=batch,
                pending=pending_payload,
                primary_utterance_id=utterance_id,
                source_utterance_ids=[item["utterance_id"] for item in sources],
            )

    def set_state(self, worker, state, payload):
        with self.transaction() as conn:
            self._state(conn, worker, state, payload)

    def _evaluate_batch_gates(
        self, conn, worker, validated_ops, decision, current_time: datetime
    ) -> GateEvaluation:
        active = self._active(conn, worker)
        balances: dict[str, int] = {}
        emp_ids_by_norm: dict[str, str | None] = {}
        for emp in conn.execute(select(employers).where(employers.c.worker_id == worker)).mappings():
            rows = [r for r in active if r["employer_id"] == emp["id"]]
            earned = sum(r["amount_inr"] for r in rows if r["kind"] == "WORK")
            received = sum(r["amount_inr"] for r in rows if r["kind"] in {"PAYMENT", "ADVANCE"})
            bal = earned - received
            balances[emp["id"]] = bal
            balances[emp["name_norm"]] = bal
            balances[emp["name"]] = bal
            emp_ids_by_norm[emp["name_norm"]] = emp["id"]

        distinct_norms = {normalize(op.employer) for op in validated_ops}
        single_employer_id: str | None = None
        if decision is not None:
            if len(distinct_norms) > 1:
                raise ValueError("multiple_employers_in_speech_batch")
            single_employer_id = decision.employer_id
            for norm_emp in distinct_norms:
                emp_ids_by_norm[norm_emp] = decision.employer_id
        elif len(distinct_norms) == 1:
            only_norm = next(iter(distinct_norms))
            single_employer_id = emp_ids_by_norm.get(only_norm)

        return evaluate_gates(
            validated_ops,
            policy=self.gate_policy,
            employer_id=single_employer_id,
            employer_ids_by_norm=emp_ids_by_norm,
            employer_balances=balances,
            active_entries=active,
            current_time=current_time,
        )

    @staticmethod
    def _required_stages(identity: dict | None, evaluation: GateEvaluation, *, is_speech: bool) -> list[str]:
        stages: list[str] = []
        if identity and identity.get("status") in {"candidate_question", "new_name_question"}:
            stages.append("IDENTITY")
        if is_speech:
            if evaluation.needs_plausibility:
                stages.append("PLAUSIBILITY")
            if evaluation.needs_duplicate:
                stages.append("DUPLICATE")
        stages.append("FINAL")
        return stages

    def prepare(
        self,
        worker,
        ops,
        audio_sha256="",
        utterance_id=None,
        *,
        sources=None,
        keypad_items=None,
    ):
        current_time = now().astimezone(ZoneInfo("Asia/Kolkata"))
        with self.transaction() as conn:
            batch, _ = self._prepare_in_tx(
                conn,
                worker,
                ops,
                audio_sha256,
                utterance_id,
                sources=sources,
                keypad_items=keypad_items,
                current_time=current_time,
            )
        return batch

    def _prepare_in_tx(
        self,
        conn,
        worker,
        ops,
        audio_sha256="",
        utterance_id=None,
        *,
        sources=None,
        keypad_items=None,
        current_time: datetime,
    ) -> tuple[str, dict]:
        validated = validate_operations(ops, today=current_time.date())
        sources = pending_sources(utterance_id, audio_sha256, sources)
        keypad_list = pending_keypad_inputs(utterance_id, keypad_items)
        batch = uid()
        self._validate_source(conn, worker, utterance_id, audio_sha256)
        for item in sources:
            self._validate_source(conn, worker, item["utterance_id"], item["audio_sha256"])
        pending_ops = [op.pending_dict() for op in validated]
        decision = self._validate_grounding(conn, worker, pending_ops, sources, keypad_items=keypad_list)
        if any(item["role"] not in {"STATEMENT", "CLARIFICATION"} for item in sources):
            raise ValueError("unexpected_identity_source")
        identity = self._identity_details(decision) if decision is not None else None
        if identity:
            for op in pending_ops:
                op["employer"] = identity["employer_name"]
        validated = validate_operations(pending_ops, today=current_time.date())
        evaluation = self._evaluate_batch_gates(conn, worker, validated, decision, current_time)
        is_speech = bool(sources)
        stages = self._required_stages(identity, evaluation, is_speech=is_speech)
        stage = stages[0]
        pending_payload = dict(
            batch_id=batch,
            stage=stage,
            ops=pending_ops,
            audio_sha256=audio_sha256,
            utterance_id=utterance_id,
            sources=sources,
            keypad_inputs=keypad_list,
            input_mode="speech" if is_speech else "internal",
            identity_decision=identity,
            plausibility_reasons=list(evaluation.plausibility_reasons) if is_speech else [],
            duplicate_reasons=list(evaluation.duplicate_reasons) if is_speech else [],
            gate_policy=self.gate_policy.to_dict(),
            stage_acks={},
        )
        self._state(conn, worker, "AWAITING_CONFIRM", pending_payload)
        return batch, pending_payload

    def _validate_grounding(self, conn, worker, ops, sources, *, keypad_items=None):
        if not sources:
            # Internal seeds/tests can construct strictly validated ledger rows.
            # There is no public endpoint accepting arbitrary operation JSON.
            if keypad_items:
                raise ValueError("unexpected_keypad_sources")
            return None
        recordings = []
        all_recordings = []
        speech_clarifications = []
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
                if item["role"] == "CLARIFICATION":
                    speech_clarifications.append((item, row))
            elif item["role"] in STAGE_CONFIRMATION_ORDER and item["role"] != "CLARIFICATION":
                if parse(row["stt_verbatim"] or "").intent != "CONFIRM_YES":
                    raise ValueError("invalid_identity_confirmation")
            else:
                raise ValueError("invalid_speech_sources")
        if not recordings:
            raise ValueError("invalid_speech_sources")
        primary_id = recordings[0]["id"]
        primary_sha = recordings[0]["audio_sha256"]
        validated_keypad = pending_keypad_inputs(primary_id, keypad_items)
        clarification_steps = None
        if validated_keypad or any("step_index" in item for item, _ in speech_clarifications):
            if any("step_index" not in item for item, _ in speech_clarifications):
                raise ValueError("invalid_clarification_sources")
            issued_events = []
            accepted_events = []
            for audit_row in conn.execute(
                select(audit.c.event, audit.c.detail_json).where(
                    audit.c.worker_id == worker,
                    audit.c.event.in_(("KEYPAD_REVISION_ISSUED", "KEYPAD_INPUT_ACCEPTED")),
                )
            ):
                try:
                    detail = json.loads(audit_row.detail_json)
                except (TypeError, ValueError):
                    continue
                if type(detail) is dict:
                    if audit_row.event == "KEYPAD_REVISION_ISSUED":
                        issued_events.append(detail)
                    else:
                        accepted_events.append(detail)

            step_map: dict[int, dict] = {}
            for item, rec in speech_clarifications:
                step_idx = item["step_index"]
                if step_idx in step_map:
                    raise ValueError("invalid_clarification_sources")
                step_map[step_idx] = dict(
                    step_index=step_idx,
                    kind="speech",
                    recording=rec,
                )
            prev_keypad_rowid = 0
            for kp in validated_keypad:
                step_idx = kp["step_index"]
                if step_idx in step_map:
                    raise ValueError("invalid_clarification_sources")
                kp_row = (
                    conn.execute(
                        select(
                            keypad_inputs,
                            literal_column("keypad_inputs.rowid").label("kp_order"),
                        ).where(
                            keypad_inputs.c.id == kp["keypad_id"],
                            keypad_inputs.c.worker_id == worker,
                        )
                    )
                    .mappings()
                    .first()
                )
                if kp_row is None or kp_row["kp_order"] <= prev_keypad_rowid:
                    raise ValueError("invalid_keypad_sources")
                prev_keypad_rowid = kp_row["kp_order"]
                expected_digest = keypad_record_digest(
                    worker_id=worker,
                    utterance_id=primary_id,
                    revision=kp["revision"],
                    step_index=step_idx,
                    field=kp["field"],
                    value_inr=kp["value_inr"],
                )
                if (
                    kp_row["status"] == "REJECTED"
                    or kp_row["utterance_id"] != primary_id
                    or kp_row["revision"] != kp["revision"]
                    or kp_row["step_index"] != step_idx
                    or kp_row["field"] != kp["field"]
                    or kp_row["value_inr"] != kp["value_inr"]
                    or kp_row["record_sha256"] != expected_digest
                    or kp["record_sha256"] != expected_digest
                ):
                    raise ValueError("invalid_keypad_sources")
                expected_issued = dict(
                    worker_id=worker,
                    utterance_id=primary_id,
                    audio_sha256=primary_sha,
                    revision=kp["revision"],
                    field=kp["field"],
                    step_index=step_idx,
                )
                expected_accepted = dict(
                    worker_id=worker,
                    keypad_id=kp["keypad_id"],
                    utterance_id=primary_id,
                    revision=kp["revision"],
                    step_index=step_idx,
                    field=kp["field"],
                    value_inr=kp["value_inr"],
                    record_sha256=expected_digest,
                )
                if expected_issued not in issued_events or expected_accepted not in accepted_events:
                    raise ValueError("invalid_keypad_sources")
                step_map[step_idx] = dict(
                    step_index=step_idx,
                    kind="keypad",
                    field=kp["field"],
                    value_inr=kp["value_inr"],
                )
            total_steps = len(speech_clarifications) + len(validated_keypad)
            if set(step_map.keys()) != set(range(total_steps)):
                raise ValueError("invalid_clarification_sources")
            clarification_steps = [step_map[idx] for idx in range(total_steps)]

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
        validate_grounded_operations(
            ops,
            recordings,
            known,
            clarification_steps=clarification_steps,
        )
        replayed = replay_grounded_parse(
            recordings,
            known,
            clarification_steps=clarification_steps,
        )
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
        binding = dict(
            worker_id=worker,
            identity_batch_id=payload.get("identity_batch_id"),
            final_batch_id=payload["batch_id"],
            ops=payload["ops"],
            sources=payload["sources"],
            identity_decision=payload["identity_decision"],
            input_mode=payload["input_mode"],
        )
        if payload.get("keypad_inputs"):
            binding["keypad_inputs"] = payload["keypad_inputs"]
        return binding

    @staticmethod
    def _stage_binding(
        worker,
        *,
        stage: str,
        consumed_batch_id: str,
        next_batch_id: str,
        next_stage: str,
        confirmation_method: str,
        confirmation_source: dict | None,
        prior_sources: list[dict],
        stage_sources: list[dict],
        payload: dict,
        stage_reasons,
    ) -> dict:
        return dict(
            worker_id=worker,
            stage=stage,
            consumed_batch_id=consumed_batch_id,
            next_batch_id=next_batch_id,
            next_stage=next_stage,
            confirmation_method=confirmation_method,
            confirmation_source=confirmation_source,
            prior_sources=prior_sources,
            stage_sources=stage_sources,
            numeric_sources=numeric_sources(stage_sources),
            keypad_inputs=list(payload.get("keypad_inputs") or []),
            ops=payload["ops"],
            identity_decision=payload.get("identity_decision"),
            input_mode=payload.get("input_mode"),
            gate_policy=payload.get("gate_policy"),
            stage_reasons=stage_reasons,
        )

    def _verify_stage_chain(
        self,
        conn,
        worker,
        payload: dict,
        decision,
        evaluation: GateEvaluation,
        *,
        target_stage: str,
    ):
        is_speech = payload.get("input_mode") == "speech"
        if payload.get("gate_policy") != self.gate_policy.to_dict():
            raise ValueError("gate_policy_changed")
        identity = payload.get("identity_decision")
        required_now = self._required_stages(identity, evaluation, is_speech=is_speech)
        stage_acks = payload.get("stage_acks")
        if stage_acks is None:
            legacy_id = payload.get("identity_ack_id")
            stage_acks = {"IDENTITY": legacy_id} if type(legacy_id) is int else {}
        if type(stage_acks) is not dict:
            raise ValueError("invalid_stage_acknowledgements")

        if not is_speech:
            if stage_acks or payload.get("identity_ack_id") is not None:
                raise ValueError("unexpected_stage_acknowledgement")
            return

        order_index = {name: idx for idx, name in enumerate(VALID_ADD_STAGES)}
        if target_stage not in order_index:
            raise ValueError("invalid_confirmation_stage")
        target_idx = order_index[target_stage]

        for req_stage in required_now:
            if order_index[req_stage] < target_idx and req_stage not in stage_acks:
                if req_stage == "IDENTITY":
                    raise ValueError("identity_acknowledgement_required")
                if req_stage == "PLAUSIBILITY":
                    raise ValueError("plausibility_acknowledgement_required")
                raise ValueError("duplicate_acknowledgement_required")

        ordered_acked = sorted(
            stage_acks.keys(),
            key=lambda s: order_index.get(s, 999),
        )
        if any(s not in STAGE_AUDIT_EVENTS or order_index[s] >= target_idx for s in ordered_acked):
            raise ValueError("invalid_stage_acknowledgements")

        all_sources = payload["sources"]
        num_sources = numeric_sources(all_sources)
        expected_keypad = pending_keypad_inputs(payload.get("utterance_id"), payload.get("keypad_inputs"))

        records = []
        for ack_stage in ordered_acked:
            ack_id = stage_acks[ack_stage]
            if ack_stage == "IDENTITY" and payload.get("identity_ack_id") != ack_id:
                raise ValueError("invalid_identity_acknowledgement")
            if type(ack_id) is not int:
                raise ValueError("invalid_stage_acknowledgements")
            row = conn.execute(
                select(audit.c.detail_json).where(
                    audit.c.id == ack_id,
                    audit.c.worker_id == worker,
                    audit.c.event == STAGE_AUDIT_EVENTS[ack_stage],
                )
            ).first()
            if row is None:
                raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")
            try:
                detail = json.loads(row.detail_json)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement") from exc
            if type(detail) is not dict:
                raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")
            records.append((ack_stage, detail))

        expected_sources = list(num_sources)
        for idx, (ack_stage, detail) in enumerate(records):
            # Legacy Part 1 _identity_binding compatibility (when only IDENTITY -> FINAL occurred)
            if ack_stage == "IDENTITY" and "final_batch_id" in detail and "stage" not in detail:
                if len(records) == 1 and target_stage == "FINAL":
                    if detail != self._identity_binding(worker, payload):
                        raise ValueError("invalid_identity_acknowledgement")
                    expected_sources = list(detail.get("sources") or [])
                    continue
                raise ValueError("invalid_identity_acknowledgement")

            expected_next_stage = records[idx + 1][0] if idx + 1 < len(records) else target_stage
            expected_next_batch = (
                records[idx + 1][1].get("consumed_batch_id")
                if idx + 1 < len(records)
                else payload.get("batch_id")
            )
            method = detail.get("confirmation_method")
            conf_src = detail.get("confirmation_source")
            prior_srcs = detail.get("prior_sources")
            stage_srcs = detail.get("stage_sources")
            role_for_stage = STAGE_SOURCE_ROLES[ack_stage]

            if method == "button":
                if conf_src is not None or stage_srcs != expected_sources:
                    raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")
            elif method == "voice":
                if (
                    type(conf_src) is not dict
                    or set(conf_src) != {"utterance_id", "audio_sha256", "role"}
                    or conf_src.get("role") != role_for_stage
                    or stage_srcs != [*expected_sources, conf_src]
                ):
                    raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")
            else:
                raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")

            if (
                detail.get("worker_id") != worker
                or detail.get("stage") != ack_stage
                or detail.get("next_stage") != expected_next_stage
                or detail.get("next_batch_id") != expected_next_batch
                or prior_srcs != expected_sources
                or detail.get("numeric_sources") != num_sources
                or list(detail.get("keypad_inputs") or []) != expected_keypad
                or detail.get("ops") != payload.get("ops")
                or detail.get("identity_decision") != identity
                or detail.get("input_mode") != payload.get("input_mode")
                or detail.get("gate_policy") != self.gate_policy.to_dict()
            ):
                raise ValueError(f"invalid_{ack_stage.lower()}_acknowledgement")

            if ack_stage == "IDENTITY":
                if (
                    detail.get("consumed_batch_id") != payload.get("identity_batch_id")
                    or detail.get("stage_reasons") != identity
                ):
                    raise ValueError("invalid_identity_acknowledgement")
            elif ack_stage == "PLAUSIBILITY":
                if detail.get("stage_reasons") != list(evaluation.plausibility_reasons):
                    raise ValueError("plausibility_risk_changed")
            elif ack_stage == "DUPLICATE":
                ack_dups = detail.get("stage_reasons")
                if not isinstance(ack_dups, list) or not ack_dups:
                    raise ValueError("invalid_duplicate_acknowledgement")
                if evaluation.needs_duplicate and ack_dups != list(evaluation.duplicate_reasons):
                    raise ValueError("duplicate_risk_changed")

            expected_sources = list(stage_srcs)

        # Exact tail equality: no unrecorded stage clip can exist in payload["sources"]
        if all_sources != expected_sources:
            raise ValueError("unacked_stage_confirmation_source")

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
                insert(entry_sources).values(
                    entry_id=entry_id,
                    worker_id=worker,
                    position=position,
                    **entry_source_item(item),
                )
            )

    def _attach_keypad_inputs(self, conn, worker, entry_id, keypad_items):
        for position, item in enumerate(keypad_items):
            conn.execute(
                insert(entry_keypad_inputs).values(
                    entry_id=entry_id,
                    keypad_input_id=item["keypad_id"],
                    worker_id=worker,
                    position=position,
                    field=item["field"],
                    value_inr=item["value_inr"],
                    record_sha256=item["record_sha256"],
                )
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
                current_stage = payload.get("stage")
                if type(current_stage) is not str or current_stage not in VALID_ADD_STAGES:
                    raise ValueError("invalid_confirmation_stage")
                if current_stage != "FINAL":
                    sources = pending_sources(
                        payload.get("utterance_id"), payload.get("audio_sha256", ""), payload.get("sources")
                    )
                    keypad_list = pending_keypad_inputs(
                        payload.get("utterance_id"), payload.get("keypad_inputs")
                    )
                    prior_sources = [dict(item) for item in sources]
                    if payload.get("input_mode") != "speech" or not sources:
                        raise ValueError("invalid_pending_input_mode")
                    role_for_stage = STAGE_SOURCE_ROLES[current_stage]
                    if any(item["role"] == role_for_stage for item in sources):
                        raise ValueError("unexpected_identity_source")
                    current_time = now().astimezone(ZoneInfo("Asia/Kolkata"))
                    validated = validate_operations(payload.get("ops"), today=current_time.date())
                    decision = self._validate_grounding(
                        conn,
                        worker,
                        [op.pending_dict() for op in validated],
                        sources,
                        keypad_items=keypad_list,
                    )
                    self._check_identity(
                        conn,
                        worker,
                        payload,
                        decision,
                        require_acceptance=current_stage != "IDENTITY",
                    )
                    evaluation = self._evaluate_batch_gates(conn, worker, validated, decision, current_time)
                    self._verify_stage_chain(
                        conn, worker, payload, decision, evaluation, target_stage=current_stage
                    )
                    if current_stage == "IDENTITY":
                        if decision.status not in {"candidate_question", "new_name_question"}:
                            raise ValueError("invalid_identity_stage")
                        stage_reasons = payload.get("identity_decision")
                    elif current_stage == "PLAUSIBILITY":
                        if not evaluation.needs_plausibility or payload.get("plausibility_reasons") != list(
                            evaluation.plausibility_reasons
                        ):
                            raise ValueError("invalid_plausibility_stage")
                        stage_reasons = list(evaluation.plausibility_reasons)
                    else:
                        if not evaluation.needs_duplicate or payload.get("duplicate_reasons") != list(
                            evaluation.duplicate_reasons
                        ):
                            raise ValueError("invalid_duplicate_stage")
                        stage_reasons = list(evaluation.duplicate_reasons)

                    stage_conf_source = None
                    if confirmation:
                        stage_conf_source = source(
                            confirmation["utterance_id"],
                            confirmation["audio_sha256"],
                            role_for_stage,
                        )
                        sources.append(stage_conf_source)
                        # Revalidate the full chronology and positive transcript.
                        self._validate_grounding(
                            conn,
                            worker,
                            [op.pending_dict() for op in validated],
                            sources,
                            keypad_items=keypad_list,
                        )
                    required_stages = self._required_stages(
                        payload.get("identity_decision"), evaluation, is_speech=True
                    )
                    stage_acks = dict(payload.get("stage_acks") or {})
                    if current_stage == "IDENTITY" and payload.get("identity_ack_id") is not None:
                        stage_acks.setdefault("IDENTITY", payload["identity_ack_id"])
                    next_stage = next(
                        s for s in required_stages if s != current_stage and s not in stage_acks
                    )
                    next_batch = uid()
                    successor = dict(payload)
                    successor.update(
                        stage=next_stage,
                        batch_id=next_batch,
                        sources=sources,
                        keypad_inputs=keypad_list,
                        plausibility_reasons=list(evaluation.plausibility_reasons),
                        duplicate_reasons=list(evaluation.duplicate_reasons),
                        gate_policy=self.gate_policy.to_dict(),
                    )
                    if current_stage == "IDENTITY":
                        successor["identity_batch_id"] = batch
                    binding = self._stage_binding(
                        worker,
                        stage=current_stage,
                        consumed_batch_id=batch,
                        next_batch_id=next_batch,
                        next_stage=next_stage,
                        confirmation_method="voice" if stage_conf_source is not None else "button",
                        confirmation_source=stage_conf_source,
                        prior_sources=prior_sources,
                        stage_sources=sources,
                        payload=successor,
                        stage_reasons=stage_reasons,
                    )
                    accepted = conn.execute(
                        insert(audit).values(
                            worker_id=worker,
                            event=STAGE_AUDIT_EVENTS[current_stage],
                            detail_json=json.dumps(binding, ensure_ascii=False),
                            created_at=now().isoformat(),
                        )
                    )
                    ack_row_id = accepted.inserted_primary_key[0]
                    stage_acks[current_stage] = ack_row_id
                    successor["stage_acks"] = stage_acks
                    if current_stage == "IDENTITY":
                        successor["identity_ack_id"] = ack_row_id
                    self._state(conn, worker, "AWAITING_CONFIRM", successor)
                    self._mark_sources(conn, worker, source_ids(successor), "AWAITING_CONFIRM")
                    self._mark_keypad_inputs(conn, worker, keypad_ids(successor), "AWAITING_CONFIRM")
                    return
            if answer:
                sources = pending_sources(
                    payload.get("utterance_id"), payload.get("audio_sha256", ""), payload.get("sources")
                )
                keypad_list = pending_keypad_inputs(payload.get("utterance_id"), payload.get("keypad_inputs"))
                numeric_sources = list(sources)
                for item in sources:
                    self._validate_source(conn, worker, item["utterance_id"], item["audio_sha256"])
                if confirmation:
                    sources.append(confirmation)
                if state["state"] == "AWAITING_UNDO_CONFIRM":
                    if keypad_list:
                        raise ValueError("unexpected_keypad_sources")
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
                    if payload.get("stage") != "FINAL":
                        raise ValueError("invalid_confirmation_stage")
                    current_time = now().astimezone(ZoneInfo("Asia/Kolkata"))
                    validated = validate_operations(payload.get("ops"), today=current_time.date())
                    if payload.get("input_mode") != ("speech" if numeric_sources else "internal"):
                        raise ValueError("invalid_pending_input_mode")
                    decision = self._validate_grounding(
                        conn,
                        worker,
                        [op.pending_dict() for op in validated],
                        numeric_sources,
                        keypad_items=keypad_list,
                    )
                    self._check_identity(conn, worker, payload, decision, require_acceptance=True)
                    evaluation = self._evaluate_batch_gates(conn, worker, validated, decision, current_time)
                    self._verify_stage_chain(
                        conn, worker, payload, decision, evaluation, target_stage="FINAL"
                    )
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
                        self._attach_keypad_inputs(conn, worker, entry_id, keypad_list)
            ids = source_ids(payload)
            if confirmation:
                ids.append(confirmation["utterance_id"])
            kp_ids = keypad_ids(payload)
            self._mark_sources(conn, worker, ids, "COMMITTED" if answer else "REJECTED")
            self._mark_keypad_inputs(conn, worker, kp_ids, "COMMITTED" if answer else "REJECTED")
            conn.execute(delete(conversation).where(conversation.c.worker_id == worker))
            conn.execute(
                insert(audit).values(
                    worker_id=worker,
                    event="CONFIRMED" if answer else "REJECTED",
                    detail_json=json.dumps(
                        {
                            "batch_id": batch,
                            "source_utterance_ids": ids,
                            "keypad_input_ids": kp_ids,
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
            typed_links = (
                conn.execute(
                    select(
                        entry_keypad_inputs,
                        keypad_inputs.c.utterance_id,
                        keypad_inputs.c.revision,
                        keypad_inputs.c.step_index,
                        keypad_inputs.c.status,
                        keypad_inputs.c.created_at,
                    )
                    .join(keypad_inputs, entry_keypad_inputs.c.keypad_input_id == keypad_inputs.c.id)
                    .where(
                        entry_keypad_inputs.c.worker_id == worker,
                        keypad_inputs.c.worker_id == worker,
                    )
                    .order_by(entry_keypad_inputs.c.position)
                )
                .mappings()
                .all()
            )
            by_entry = {}
            for item in sources:
                by_entry.setdefault(item["entry_id"], []).append(dict(item))
            keypad_by_entry = {}
            for item in typed_links:
                keypad_by_entry.setdefault(item["entry_id"], []).append(dict(item))
        voided = {r["voids_entry_id"] for r in rows if r["kind"] == "VOID"}
        for row in rows:
            row["status"] = "VOIDED" if row["id"] in voided else "ACTIVE"
            row["sources"] = by_entry.get(row["id"], [])
            row["keypad_inputs"] = keypad_by_entry.get(row["id"], [])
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

    def statement_snapshot(self, worker: str, employer_id: str, month: str) -> StatementData:
        emp_id = validate_employer_id_input(employer_id)
        parse_statement_month(month)
        snapshot_time = now().astimezone(ZoneInfo("Asia/Kolkata"))
        with self.engine.connect() as conn:
            conn.exec_driver_sql("BEGIN")
            try:
                worker_row = (
                    conn.execute(select(workers.c.id, workers.c.display_name).where(workers.c.id == worker))
                    .mappings()
                    .first()
                )
                if worker_row is None:
                    raise StatementNotFoundError("worker_not_found")
                emp_row = (
                    conn.execute(
                        select(employers.c.id, employers.c.name).where(
                            employers.c.id == emp_id,
                            employers.c.worker_id == worker,
                        )
                    )
                    .mappings()
                    .first()
                )
                if emp_row is None:
                    raise StatementNotFoundError("employer_not_found")
                all_rows = list(
                    conn.execute(
                        select(entries)
                        .where(entries.c.worker_id == worker)
                        .order_by(entries.c.seq)
                        .limit(10001)
                    ).mappings()
                )
            finally:
                conn.rollback()
        if len(all_rows) > 10000:
            raise StatementLimitError("statement_history_limit_exceeded")
        chain_head = all_rows[-1]["entry_hash"] if all_rows else "0" * 64
        voided = {r["voids_entry_id"] for r in all_rows if r["kind"] == "VOID"}
        active_rows = [
            dict(r)
            for r in all_rows
            if r["employer_id"] == emp_id and r["kind"] != "VOID" and r["id"] not in voided
        ]
        return build_statement_data(
            worker_id=worker,
            worker_name=worker_row["display_name"],
            employer_id=emp_row["id"],
            employer_name=emp_row["name"],
            month=month,
            active_entries=active_rows,
            chain_head=chain_head,
            generated_at=snapshot_time,
        )

    def purge(self, worker):
        with self.transaction() as conn:
            # This explicit user-requested purge is the sole append-only exception.
            conn.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            for table in (
                conversation,
                audit,
                entry_keypad_inputs,
                keypad_inputs,
                entry_sources,
                entries,
                utterances,
                employers,
            ):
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

    def export_keypad_inputs(self, worker):
        with self.engine.connect() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    select(
                        keypad_inputs.c.id,
                        keypad_inputs.c.utterance_id,
                        keypad_inputs.c.revision,
                        keypad_inputs.c.step_index,
                        keypad_inputs.c.field,
                        keypad_inputs.c.value_inr,
                        keypad_inputs.c.record_sha256,
                        keypad_inputs.c.status,
                        keypad_inputs.c.created_at,
                    )
                    .where(keypad_inputs.c.worker_id == worker)
                    .order_by(keypad_inputs.c.created_at, keypad_inputs.c.id)
                ).mappings()
            ]
