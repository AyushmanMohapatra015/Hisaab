from sqlalchemy import Column, Float, ForeignKey, Integer, MetaData, String, Table, Text, UniqueConstraint

metadata = MetaData()
workers = Table(
    "workers",
    metadata,
    Column("id", String, primary_key=True),
    Column("display_name", String),
    Column("token_hash", String, nullable=False, unique=True),
    Column("created_at", String, nullable=False),
)
employers = Table(
    "employers",
    metadata,
    Column("id", String, primary_key=True),
    Column("worker_id", ForeignKey("workers.id"), nullable=False),
    Column("name", String, nullable=False),
    Column("name_norm", String, nullable=False),
    Column("created_at", String, nullable=False),
)
utterances = Table(
    "utterances",
    metadata,
    Column("id", String, primary_key=True),
    Column("worker_id", ForeignKey("workers.id"), nullable=False),
    Column("audio_path", String),
    Column("audio_sha256", String),
    Column("original_filename", String),
    Column("retry_count", Integer, nullable=False, server_default="0"),
    Column("duration_ms", Integer),
    Column("stt_verbatim", Text),
    Column("stt_itn", Text),
    Column("stt_request_id", String),
    Column("parse_json", Text),
    Column("status", String, nullable=False),
    Column("created_at", String, nullable=False),
)
entries = Table(
    "entries",
    metadata,
    Column("seq", Integer, primary_key=True, autoincrement=True),
    Column("id", String, unique=True, nullable=False),
    Column("worker_id", ForeignKey("workers.id"), nullable=False),
    Column("employer_id", ForeignKey("employers.id"), nullable=False),
    Column("utterance_id", ForeignKey("utterances.id")),
    Column("kind", String, nullable=False),
    Column("work_date", String, nullable=False),
    Column("days", Float),
    Column("rate_inr", Integer),
    Column("amount_inr", Integer, nullable=False),
    Column("voids_entry_id", ForeignKey("entries.id"), unique=True),
    Column("audio_sha256", String, nullable=False),
    Column("prev_hash", String, nullable=False),
    Column("entry_hash", String, nullable=False),
    Column("created_at", String, nullable=False),
)
conversation = Table(
    "conversation_state",
    metadata,
    Column("worker_id", ForeignKey("workers.id"), primary_key=True),
    Column("state", String, nullable=False),
    Column("payload_json", Text, nullable=False),
    Column("expires_at", String, nullable=False),
)
entry_sources = Table(
    "entry_sources",
    metadata,
    Column("entry_id", ForeignKey("entries.id"), primary_key=True),
    Column("utterance_id", ForeignKey("utterances.id"), primary_key=True),
    Column("worker_id", ForeignKey("workers.id"), nullable=False),
    Column("position", Integer, nullable=False),
    Column("role", String, nullable=False),
    Column("audio_sha256", String, nullable=False),
    UniqueConstraint("entry_id", "position"),
)
audit = Table(
    "audit_log",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("worker_id", ForeignKey("workers.id")),
    Column("event", String, nullable=False),
    Column("detail_json", Text),
    Column("created_at", String, nullable=False),
)
