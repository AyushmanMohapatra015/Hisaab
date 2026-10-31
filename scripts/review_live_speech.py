"""Offline human-review and acceptance report builder for Part A speech artifacts."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LIVE_CHECK_SUBDIR = Path("data") / "live-check"

MANIFEST_SCHEMA_VERSION = 1
PART_A_REPORT_SCHEMA_VERSION = 1
MAX_MANIFEST_BYTES = 256 * 1024
MAX_REPORT_BYTES = 256 * 1024
MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_REPORTS_COUNT = 64

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
DECIMAL_STR_RE = re.compile(r"^(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,4})?$")

ALLOWED_VERDICTS = frozenset({"pass", "fail", "not_assessed", "not_applicable"})
ALLOWED_SERVICES = frozenset({"stt", "tts"})
ALLOWED_DEVICE_CLASSES = frozenset({"desktop", "physical_android", "emulated_phone", "other"})
ALLOWED_HEARD_VARIANTS = frozenset({"original", "remux"})
ALLOWED_COST_KINDS = frozenset({"charge", "balance_before", "balance_after"})
ALLOWED_COST_UNITS = frozenset({"INR", "CREDITS"})

MANIFEST_TOP_KEYS = frozenset({"schema", "manifest_id", "reviews", "cost_observations", "notes"})
REVIEW_COMMON_KEYS = frozenset(
    {
        "case_id",
        "report_path",
        "report_sha256",
        "service",
        "reviewer_id",
        "reviewed_at",
        "device_class",
        "stt_review",
        "tts_review",
        "notes",
    }
)
STT_REVIEW_KEYS = frozenset(
    {
        "clip_path",
        "clip_sha256",
        "transcript_meaning",
        "financial_numbers_and_dates",
        "employer_identity",
        "consent_verified",
        "notes",
    }
)
TTS_REVIEW_KEYS = frozenset(
    {
        "heard_variant",
        "heard_audio_path",
        "heard_audio_sha256",
        "intelligibility",
        "number_and_date_pronunciation",
        "no_clipping",
        "template_meaning_match",
        "notes",
    }
)
COST_OBS_KEYS = frozenset(
    {
        "observation_id",
        "case_id",
        "kind",
        "amount",
        "unit",
        "observed_at",
        "observer_id",
        "provenance",
        "notes",
    }
)

# Exit codes:
# 0 = Valid execution and all planned cases fully reviewed with zero failures
# 2 = Valid execution, summaries written, but one or more cases are pending or failed
# 1 = Invalid input, schema, path traversal, hash mismatch, or output collision (no report written)
EXIT_COMPLETE_REVIEWED = 0
EXIT_PENDING_OR_FAILED = 2
EXIT_INVALID_INPUT = 1


class ReviewValidationError(ValueError):
    """Sanitized validation error raised before any output directory is claimed."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail or code


def _strict_json(content: str) -> Any:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ReviewValidationError("duplicate_json_key")
            result[key] = value
        return result

    def constant(value):
        raise ReviewValidationError("nonfinite_json_value")

    return json.loads(content, object_pairs_hook=pairs, parse_constant=constant)


def _bool(value: Any, field: str) -> bool:
    if type(value) is not bool:
        raise ReviewValidationError(f"invalid_{field}")
    return value


def _is_reparse_or_symlink(path: Path) -> bool:
    try:
        st = path.lstat()
    except OSError:
        return False
    if path.is_symlink():
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    if isinstance(attrs, int) and (attrs & 0x400):
        return True
    return False


def _ensure_safe_subpath(
    candidate: Path,
    allowed_root: Path,
    *,
    must_exist: bool = False,
    expect_file: bool = False,
) -> Path:
    if expect_file and (
        candidate.name == ".env"
        or candidate.name.startswith(".env.")
        or candidate.name.startswith("usage.db")
    ):
        raise ReviewValidationError("forbidden_private_input")
    if _is_reparse_or_symlink(allowed_root):
        raise ReviewValidationError("unsafe_root_symlink")
    allowed_root = allowed_root.absolute()
    resolved_root = allowed_root.resolve()
    raw = candidate if candidate.is_absolute() else (Path.cwd() / candidate)
    for part in raw.parts:
        if part == "..":
            raise ReviewValidationError("path_traversal_rejected")
    try:
        relative = raw.relative_to(allowed_root)
    except ValueError:
        raise ReviewValidationError("path_outside_live_check_root") from None
    for parent in (allowed_root, *allowed_root.parents):
        if _is_reparse_or_symlink(parent):
            raise ReviewValidationError("symlink_rejected")
    current = allowed_root
    for part in relative.parts:
        current = current / part
        if _is_reparse_or_symlink(current):
            raise ReviewValidationError("symlink_rejected")
    resolved = raw.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ReviewValidationError("path_outside_live_check_root")
    current = resolved_root
    for rel_part in resolved.relative_to(resolved_root).parts:
        current = current / rel_part
        if _is_reparse_or_symlink(current):
            raise ReviewValidationError("symlink_rejected")
    if _is_reparse_or_symlink(raw):
        raise ReviewValidationError("symlink_rejected")
    if must_exist:
        if expect_file and not resolved.is_file():
            raise ReviewValidationError("missing_or_non_regular_file")
        if not expect_file and not resolved.exists():
            raise ReviewValidationError("missing_path")
    return resolved


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def _validate_safe_id(value: object, field_name: str) -> str:
    if type(value) is not str or not SAFE_ID_RE.fullmatch(value):
        raise ReviewValidationError(f"invalid_{field_name}")
    return value


def _validate_sha256(value: object, field_name: str) -> str:
    if type(value) is not str or not SHA256_RE.fullmatch(value):
        raise ReviewValidationError(f"invalid_{field_name}")
    return value


def _validate_iso_tz_datetime(value: object, field_name: str) -> str:
    if type(value) is not str or not value.strip() or len(value) > 64 or "T" not in value:
        raise ReviewValidationError(f"invalid_{field_name}")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ReviewValidationError(f"invalid_{field_name}") from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise ReviewValidationError(f"invalid_{field_name}")
    return value


def _validate_verdict(value: object, field_name: str) -> str:
    if type(value) is not str or value not in ALLOWED_VERDICTS:
        raise ReviewValidationError(f"invalid_{field_name}")
    return value


def _validate_notes(value: object, field_name: str = "notes") -> str:
    if value is None:
        return ""
    if type(value) is not str or len(value) > 280:
        raise ReviewValidationError(f"invalid_{field_name}")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ReviewValidationError(f"invalid_{field_name}")
    return value.strip()


def escape_markdown_plain_text(value: str) -> str:
    """Escape untrusted human notes so they cannot inject HTML, links, or table breaks."""
    if not value:
        return ""
    escaped = html.escape(value, quote=True)
    escaped = escaped.replace(":", "&#58;")
    for ch in ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "#", "+", "-", "!", "|"):
        escaped = escaped.replace(ch, f"\\{ch}")
    return " ".join(escaped.splitlines())


def _resolve_under_live_check(raw_path_str: object, root: Path, live_root: Path, field_name: str) -> Path:
    if type(raw_path_str) is not str or not raw_path_str.strip():
        raise ReviewValidationError(f"invalid_{field_name}")
    candidate = Path(raw_path_str)
    if candidate.is_absolute():
        raise ReviewValidationError(f"invalid_{field_name}")
    return _ensure_safe_subpath(root / candidate, live_root, must_exist=True, expect_file=True)


def _validate_part_a_report(report_path: Path, root: Path, live_root: Path) -> dict[str, Any]:
    size = report_path.stat().st_size
    if not 1 <= size <= MAX_REPORT_BYTES:
        raise ReviewValidationError("invalid_report_size")
    raw_bytes = report_path.read_bytes()
    report_sha = hashlib.sha256(raw_bytes).hexdigest()
    try:
        data = _strict_json(raw_bytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ReviewValidationError("invalid_report_json") from exc
    if type(data) is not dict:
        raise ReviewValidationError("invalid_report_json")

    schema = data.get("schema")
    if type(schema) is not int or isinstance(schema, bool) or schema != PART_A_REPORT_SCHEMA_VERSION:
        raise ReviewValidationError(
            "unsupported_legacy_or_unknown_report_schema",
            "Only Part A schema=1 reports from scripts/check_live_speech.py are supported; "
            "legacy ad-hoc reports cannot be silently migrated.",
        )

    if set(data) - {
        "schema",
        "started_at",
        "completed_at",
        "wall_elapsed_ms",
        "mode",
        "service",
        "status",
        "error_code",
        "http_status_code",
        "network_used",
        "budget",
        "stt_result",
        "tts_result",
        "pending_human_checks",
    }:
        raise ReviewValidationError("unknown_report_fields")

    mode = data.get("mode")
    if mode != "live":
        raise ReviewValidationError("unsupported_non_live_report")

    service = data.get("service")
    if type(service) is not str or service not in ALLOWED_SERVICES:
        raise ReviewValidationError("invalid_report_service")

    status = data.get("status")
    if type(status) is not str or status not in {
        "completed",
        "provider_failed",
        "cap_exhausted",
        "cancelled",
        "failed",
        "report_write_failed",
        "setup_failed",
        "preflight_failed",
    }:
        raise ReviewValidationError("invalid_report_status")

    budget = data.get("budget")
    if type(budget) is not dict:
        raise ReviewValidationError("invalid_report_budget")
    for bkey in (
        "prior_cumulative_attempts_used",
        "run_attempts_used",
        "run_max_attempts",
        "cumulative_attempts_used",
        "total_cap",
        "remaining_cumulative_allowance",
    ):
        bval = budget.get(bkey)
        if type(bval) is not int or isinstance(bval, bool) or bval < 0:
            raise ReviewValidationError("invalid_report_budget")
    if budget["run_max_attempts"] < 1 or budget["total_cap"] < 1:
        raise ReviewValidationError("invalid_report_budget")
    if (
        budget["run_attempts_used"] > budget["run_max_attempts"]
        or budget["cumulative_attempts_used"]
        < (budget["prior_cumulative_attempts_used"] + budget["run_attempts_used"])
        or budget["remaining_cumulative_allowance"]
        != max(0, budget["total_cap"] - budget["cumulative_attempts_used"])
    ):
        raise ReviewValidationError("invalid_report_budget")
    if _bool(data.get("network_used"), "network_used") != (budget["run_attempts_used"] > 0):
        raise ReviewValidationError("inconsistent_report_network_accounting")

    stt_block = data.get("stt_result")
    tts_block = data.get("tts_result")

    verified_artifacts: dict[str, Any] = {}
    if service == "stt":
        if tts_block is not None:
            raise ReviewValidationError("invalid_report_service_blocks")
        if status == "completed":
            if type(stt_block) is not dict:
                raise ReviewValidationError("missing_stt_result_in_completed_report")
            clip_info = stt_block.get("clip")
            ref_info = stt_block.get("human_reference")
            parse_vs_truth = stt_block.get("provider_parse_vs_truth")
            provider_parse = stt_block.get("provider_parse")
            if (
                type(clip_info) is not dict
                or type(ref_info) is not dict
                or type(parse_vs_truth) is not dict
                or type(provider_parse) is not dict
            ):
                raise ReviewValidationError("invalid_stt_result_structure")
            for key in (
                "intent_match",
                "ops_match",
                "query_match",
                "flagged_or_missing",
                "exact_unflagged_match",
            ):
                _bool(parse_vs_truth.get(key), "parse_comparison")
            expected_match = all(parse_vs_truth[k] for k in ("intent_match", "ops_match", "query_match"))
            if parse_vs_truth["exact_unflagged_match"] != (
                expected_match and not parse_vs_truth["flagged_or_missing"]
            ):
                raise ReviewValidationError("inconsistent_parse_comparison")
            if (
                type(provider_parse.get("intent")) is not str
                or type(provider_parse.get("ops")) is not list
                or any(type(op) is not dict for op in provider_parse["ops"])
                or type(provider_parse.get("missing")) is not list
                or type(provider_parse.get("flags")) is not list
            ):
                raise ReviewValidationError("invalid_provider_parse")
            for key in ("requested_model", "model_provenance"):
                _validate_safe_id(stt_block.get(key), key)
            observed = stt_block.get("observed_model")
            if observed is not None:
                _validate_safe_id(observed, "observed_model")
            verified = _bool(stt_block.get("provider_model_verified"), "provider_model_verified")
            if verified != (stt_block["model_provenance"] == "verified_match") or (
                verified and observed != stt_block["requested_model"]
            ):
                raise ReviewValidationError("inconsistent_model_provenance")
            clip_rel = clip_info.get("path")
            clip_expected_sha = _validate_sha256(clip_info.get("sha256"), "report_clip_sha256")
            clip_file = _resolve_under_live_check(clip_rel, root, live_root, "report_clip_path")
            if not 1 <= clip_file.stat().st_size <= MAX_AUDIO_BYTES:
                raise ReviewValidationError("invalid_audio_size")
            actual_clip_sha = hashlib.sha256(clip_file.read_bytes()).hexdigest()
            if actual_clip_sha != clip_expected_sha:
                raise ReviewValidationError("report_clip_hash_mismatch")

            truth = ref_info.get("truth")
            if type(truth) is not dict or type(truth.get("ops")) is not list:
                raise ReviewValidationError("invalid_stt_reference_truth")
            if type(truth.get("intent")) is not str or any(type(op) is not dict for op in truth["ops"]):
                raise ReviewValidationError("invalid_stt_reference_truth")
            if parse_vs_truth["exact_unflagged_match"] and (
                provider_parse["intent"] != truth["intent"]
                or provider_parse["ops"] != truth["ops"]
                or provider_parse.get("query") != truth.get("query")
                or provider_parse["flags"]
                or provider_parse["missing"]
            ):
                raise ReviewValidationError("inconsistent_parse_comparison")
            verified_artifacts["requires_employer"] = bool(truth["ops"] or truth.get("query"))
            verified_artifacts["clip"] = {
                "rel_path": _rel_posix(clip_file, root),
                "sha256": actual_clip_sha,
                "duration_ms": clip_info.get("duration_ms"),
            }
            verified_artifacts["has_financial_ops_in_truth"] = len(truth["ops"]) > 0
            verified_artifacts["reference_id"] = _validate_safe_id(ref_info.get("id", "stt-case"), "ref_id")
        elif stt_block is not None and type(stt_block) is not dict:
            raise ReviewValidationError("invalid_stt_result_structure")

    elif service == "tts":
        if stt_block is not None:
            raise ReviewValidationError("invalid_report_service_blocks")
        if status == "completed":
            if type(tts_block) is not dict:
                raise ReviewValidationError("missing_tts_result_in_completed_report")
            specimen_id = _validate_safe_id(tts_block.get("specimen_id"), "specimen_id")
            for key in ("requested_model", "requested_voice", "model_provenance"):
                _validate_safe_id(tts_block.get(key), key)
            _bool(tts_block.get("cache_hit"), "cache_hit")
            if _bool(tts_block.get("provider_model_verified"), "provider_model_verified"):
                raise ReviewValidationError("binary_tts_identity_unverified")
            orig_rel = tts_block.get("original_artifact_path")
            orig_val = tts_block.get("original_audio_validation")
            if type(orig_val) is not dict:
                raise ReviewValidationError("invalid_tts_audio_validation")
            orig_expected_sha = _validate_sha256(orig_val.get("sha256"), "report_original_audio_sha256")
            orig_file = _resolve_under_live_check(orig_rel, root, live_root, "report_original_audio_path")
            if not 1 <= orig_file.stat().st_size <= MAX_AUDIO_BYTES:
                raise ReviewValidationError("invalid_audio_size")
            actual_orig_sha = hashlib.sha256(orig_file.read_bytes()).hexdigest()
            if actual_orig_sha != orig_expected_sha:
                raise ReviewValidationError("report_original_audio_hash_mismatch")

            verified_artifacts["original"] = {
                "rel_path": _rel_posix(orig_file, root),
                "sha256": actual_orig_sha,
                "diagnostic_status": orig_val.get("diagnostic_status"),
                "actual_duration_ms": orig_val.get("actual_duration_ms"),
                "sentinel_or_mismatched_length": bool(orig_val.get("sentinel_or_mismatched_length")),
            }
            remux_block = tts_block.get("remuxed_listening_copy")
            if remux_block is not None:
                if type(remux_block) is not dict:
                    raise ReviewValidationError("invalid_tts_remux_structure")
                remux_rel = remux_block.get("listening_copy_path")
                remux_expected_sha = _validate_sha256(
                    remux_block.get("listening_copy_sha256"),
                    "report_remux_audio_sha256",
                )
                remux_file = _resolve_under_live_check(remux_rel, root, live_root, "report_remux_audio_path")
                if not 1 <= remux_file.stat().st_size <= MAX_AUDIO_BYTES:
                    raise ReviewValidationError("invalid_audio_size")
                actual_remux_sha = hashlib.sha256(remux_file.read_bytes()).hexdigest()
                if actual_remux_sha != remux_expected_sha:
                    raise ReviewValidationError("report_remux_audio_hash_mismatch")
                verified_artifacts["remux"] = {
                    "rel_path": _rel_posix(remux_file, root),
                    "sha256": actual_remux_sha,
                    "diagnostic_status": remux_block.get("diagnostic_status"),
                    "actual_duration_ms": remux_block.get("listening_copy_duration_ms"),
                }
            verified_artifacts["specimen_id"] = specimen_id
        elif tts_block is not None and type(tts_block) is not dict:
            raise ReviewValidationError("invalid_tts_result_structure")

    return {
        "path": report_path,
        "rel_path": _rel_posix(report_path, root),
        "sha256": report_sha,
        "data": data,
        "service": service,
        "status": status,
        "verified_artifacts": verified_artifacts,
    }


def _validate_manifest(
    manifest_path: Path,
    *,
    reports_by_rel_path: dict[str, dict[str, Any]],
    root: Path,
    live_root: Path,
) -> dict[str, Any]:
    size = manifest_path.stat().st_size
    if not 1 <= size <= MAX_MANIFEST_BYTES:
        raise ReviewValidationError("invalid_manifest_size")
    try:
        raw = _strict_json(manifest_path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ReviewValidationError("invalid_manifest_json") from exc
    if type(raw) is not dict:
        raise ReviewValidationError("invalid_manifest_json")

    unknown_top = set(raw.keys()) - MANIFEST_TOP_KEYS
    if unknown_top:
        raise ReviewValidationError("unknown_manifest_fields")

    schema = raw.get("schema")
    if type(schema) is not int or isinstance(schema, bool) or schema != MANIFEST_SCHEMA_VERSION:
        raise ReviewValidationError("unsupported_manifest_schema")

    manifest_id = _validate_safe_id(raw.get("manifest_id", "speech-review"), "manifest_id")
    manifest_notes = _validate_notes(raw.get("notes"), "manifest_notes")

    raw_reviews = raw.get("reviews", [])
    if type(raw_reviews) is not list or len(raw_reviews) > MAX_REPORTS_COUNT:
        raise ReviewValidationError("invalid_reviews_list")

    reviews_by_report: dict[str, dict[str, Any]] = {}
    seen_case_ids: set[str] = set()

    for item in raw_reviews:
        if type(item) is not dict:
            raise ReviewValidationError("invalid_review_entry")
        if set(item.keys()) - REVIEW_COMMON_KEYS:
            raise ReviewValidationError("unknown_review_fields")

        case_id = _validate_safe_id(item.get("case_id"), "case_id")
        if case_id.startswith("unreviewed-"):
            raise ReviewValidationError("reserved_case_id")
        if case_id in seen_case_ids:
            raise ReviewValidationError("duplicate_case_id")
        seen_case_ids.add(case_id)

        rep_file = _resolve_under_live_check(item.get("report_path"), root, live_root, "review_report_path")
        rep_rel = _rel_posix(rep_file, root)
        if rep_rel not in reports_by_rel_path:
            raise ReviewValidationError("review_references_unlisted_report")
        if rep_rel in reviews_by_report:
            raise ReviewValidationError("duplicate_report_review")

        target_report = reports_by_rel_path[rep_rel]
        expected_rep_sha = _validate_sha256(item.get("report_sha256"), "review_report_sha256")
        if expected_rep_sha != target_report["sha256"]:
            raise ReviewValidationError("manifest_report_hash_mismatch")

        service = item.get("service")
        if type(service) is not str or service not in ALLOWED_SERVICES:
            raise ReviewValidationError("invalid_review_service")
        if service != target_report["service"]:
            raise ReviewValidationError("review_service_mismatch")

        reviewer_id = _validate_safe_id(item.get("reviewer_id"), "reviewer_id")
        reviewed_at = _validate_iso_tz_datetime(item.get("reviewed_at"), "reviewed_at")
        device_class = item.get("device_class")
        if type(device_class) is not str or device_class not in ALLOWED_DEVICE_CLASSES:
            raise ReviewValidationError("invalid_device_class")
        notes = _validate_notes(item.get("notes"), "review_notes")

        stt_rev = item.get("stt_review")
        tts_rev = item.get("tts_review")

        validated_subreview: dict[str, Any]
        if service == "stt":
            if tts_rev is not None or type(stt_rev) is not dict:
                raise ReviewValidationError("invalid_stt_review_block")
            if set(stt_rev.keys()) - STT_REVIEW_KEYS:
                raise ReviewValidationError("unknown_stt_review_fields")

            clip_file = _resolve_under_live_check(
                stt_rev.get("clip_path"), root, live_root, "review_clip_path"
            )
            clip_rel = _rel_posix(clip_file, root)
            clip_sha = _validate_sha256(stt_rev.get("clip_sha256"), "review_clip_sha256")
            if not 1 <= clip_file.stat().st_size <= MAX_AUDIO_BYTES:
                raise ReviewValidationError("invalid_audio_size")
            actual_clip_sha = hashlib.sha256(clip_file.read_bytes()).hexdigest()
            if actual_clip_sha != clip_sha:
                raise ReviewValidationError("review_clip_hash_mismatch")

            if "clip" in target_report["verified_artifacts"]:
                rep_clip = target_report["verified_artifacts"]["clip"]
                if clip_rel != rep_clip["rel_path"] or clip_sha != rep_clip["sha256"]:
                    raise ReviewValidationError("review_clip_does_not_match_report")

            meaning_v = _validate_verdict(stt_rev.get("transcript_meaning"), "transcript_meaning")
            fin_v = _validate_verdict(
                stt_rev.get("financial_numbers_and_dates"), "financial_numbers_and_dates"
            )
            emp_v = _validate_verdict(stt_rev.get("employer_identity"), "employer_identity")
            consent_v = _validate_verdict(stt_rev.get("consent_verified"), "consent_verified")
            if meaning_v == "not_applicable":
                raise ReviewValidationError("transcript_meaning_cannot_be_not_applicable")
            if emp_v == "not_applicable" and target_report["verified_artifacts"].get("requires_employer"):
                raise ReviewValidationError("employer_identity_required")

            has_ops = target_report["verified_artifacts"].get("has_financial_ops_in_truth", False)
            if has_ops and fin_v == "not_applicable":
                raise ReviewValidationError("financial_numbers_cannot_be_not_applicable_when_ops_exist")
            if not has_ops and fin_v == "pass":
                # A balance query with no financial numbers in truth cannot claim amount accuracy pass
                raise ReviewValidationError("query_without_ops_cannot_claim_financial_numbers_pass")
            if consent_v == "not_applicable":
                raise ReviewValidationError("consent_verified_cannot_be_not_applicable")

            validated_subreview = {
                "clip_path": clip_rel,
                "clip_sha256": clip_sha,
                "transcript_meaning": meaning_v,
                "financial_numbers_and_dates": fin_v,
                "employer_identity": emp_v,
                "consent_verified": consent_v,
                "notes": _validate_notes(stt_rev.get("notes"), "stt_review_notes"),
            }
        else:
            if stt_rev is not None or type(tts_rev) is not dict:
                raise ReviewValidationError("invalid_tts_review_block")
            if set(tts_rev.keys()) - TTS_REVIEW_KEYS:
                raise ReviewValidationError("unknown_tts_review_fields")

            heard_variant = tts_rev.get("heard_variant")
            if type(heard_variant) is not str or heard_variant not in ALLOWED_HEARD_VARIANTS:
                raise ReviewValidationError("invalid_heard_variant")

            heard_file = _resolve_under_live_check(
                tts_rev.get("heard_audio_path"), root, live_root, "heard_audio_path"
            )
            heard_rel = _rel_posix(heard_file, root)
            heard_sha = _validate_sha256(tts_rev.get("heard_audio_sha256"), "heard_audio_sha256")
            if not 1 <= heard_file.stat().st_size <= MAX_AUDIO_BYTES:
                raise ReviewValidationError("invalid_audio_size")
            actual_heard_sha = hashlib.sha256(heard_file.read_bytes()).hexdigest()
            if actual_heard_sha != heard_sha:
                raise ReviewValidationError("heard_audio_hash_mismatch")

            if target_report["status"] == "completed":
                if heard_variant not in target_report["verified_artifacts"]:
                    raise ReviewValidationError("heard_variant_missing_in_report")
                expected_art = target_report["verified_artifacts"][heard_variant]
                if heard_rel != expected_art["rel_path"] or heard_sha != expected_art["sha256"]:
                    raise ReviewValidationError("heard_audio_does_not_match_report_variant")

            intel_v = _validate_verdict(tts_rev.get("intelligibility"), "intelligibility")
            num_v = _validate_verdict(
                tts_rev.get("number_and_date_pronunciation"), "number_and_date_pronunciation"
            )
            clip_v = _validate_verdict(tts_rev.get("no_clipping"), "no_clipping")
            tmpl_v = _validate_verdict(tts_rev.get("template_meaning_match"), "template_meaning_match")

            for v_name, v_val in (
                ("intelligibility", intel_v),
                ("number_and_date_pronunciation", num_v),
                ("no_clipping", clip_v),
                ("template_meaning_match", tmpl_v),
            ):
                if v_val == "not_applicable":
                    raise ReviewValidationError(f"tts_{v_name}_cannot_be_not_applicable")

            validated_subreview = {
                "heard_variant": heard_variant,
                "heard_audio_path": heard_rel,
                "heard_audio_sha256": heard_sha,
                "intelligibility": intel_v,
                "number_and_date_pronunciation": num_v,
                "no_clipping": clip_v,
                "template_meaning_match": tmpl_v,
                "notes": _validate_notes(tts_rev.get("notes"), "tts_review_notes"),
            }

        reviews_by_report[rep_rel] = {
            "case_id": case_id,
            "report_path": rep_rel,
            "report_sha256": expected_rep_sha,
            "service": service,
            "reviewer_id": reviewer_id,
            "reviewed_at": reviewed_at,
            "device_class": device_class,
            "notes": notes,
            "details": validated_subreview,
        }

    # Validate optional cost observations
    raw_costs = raw.get("cost_observations", [])
    if type(raw_costs) is not list or len(raw_costs) > MAX_REPORTS_COUNT * 4:
        raise ReviewValidationError("invalid_cost_observations")

    validated_costs: list[dict[str, Any]] = []
    seen_obs_ids: set[str] = set()
    seen_case_charges: set[tuple[str, str]] = set()
    known_case_ids = {rev["case_id"] for rev in reviews_by_report.values()} | {
        f"unreviewed-{idx + 1}"
        for idx, path in enumerate(reports_by_rel_path)
        if path not in reviews_by_report
    }

    for c_item in raw_costs:
        if type(c_item) is not dict:
            raise ReviewValidationError("invalid_cost_observation_entry")
        if set(c_item.keys()) - COST_OBS_KEYS:
            raise ReviewValidationError("unknown_cost_observation_fields")

        obs_id = _validate_safe_id(c_item.get("observation_id"), "observation_id")
        if obs_id in seen_obs_ids:
            raise ReviewValidationError("duplicate_cost_observation_id")
        seen_obs_ids.add(obs_id)

        c_case_id_raw = c_item.get("case_id")
        c_case_id: str | None = None
        if c_case_id_raw is not None:
            c_case_id = _validate_safe_id(c_case_id_raw, "cost_case_id")
            if c_case_id not in known_case_ids:
                raise ReviewValidationError("cost_observation_unknown_case_id")

        kind = c_item.get("kind")
        if type(kind) is not str or kind not in ALLOWED_COST_KINDS:
            raise ReviewValidationError("invalid_cost_kind")
        if kind == "charge" and c_case_id is None:
            raise ReviewValidationError("charge_requires_case_id")

        unit = c_item.get("unit")
        if type(unit) is not str or unit not in ALLOWED_COST_UNITS:
            raise ReviewValidationError("invalid_cost_unit")

        if kind == "charge" and c_case_id is not None:
            charge_key = (c_case_id, unit)
            if charge_key in seen_case_charges:
                raise ReviewValidationError("duplicate_case_charge_observation")
            seen_case_charges.add(charge_key)

        amount_raw = c_item.get("amount")
        if type(amount_raw) is not str or not DECIMAL_STR_RE.fullmatch(amount_raw):
            raise ReviewValidationError("invalid_cost_amount_decimal_string")
        try:
            amount_dec = Decimal(amount_raw)
        except InvalidOperation as exc:
            raise ReviewValidationError("invalid_cost_amount_decimal_string") from exc
        if amount_dec < Decimal("0"):
            raise ReviewValidationError("invalid_cost_amount_decimal_string")

        observed_at = _validate_iso_tz_datetime(c_item.get("observed_at"), "observed_at")
        observer_id = _validate_safe_id(c_item.get("observer_id"), "observer_id")
        provenance = _validate_notes(c_item.get("provenance"), "cost_provenance")
        if not provenance:
            raise ReviewValidationError("missing_cost_provenance")

        validated_costs.append(
            {
                "observation_id": obs_id,
                "case_id": c_case_id,
                "kind": kind,
                "amount": amount_raw,
                "unit": unit,
                "observed_at": observed_at,
                "observer_id": observer_id,
                "provenance": provenance,
                "notes": _validate_notes(c_item.get("notes"), "cost_notes"),
            }
        )

    return {
        "schema": MANIFEST_SCHEMA_VERSION,
        "manifest_id": manifest_id,
        "manifest_path": _rel_posix(manifest_path, root),
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "notes": manifest_notes,
        "reviews_by_report": reviews_by_report,
        "cost_observations": validated_costs,
    }


def _evaluate_case(
    index: int,
    report_info: dict[str, Any],
    review_entry: dict[str, Any] | None,
    costs_for_case: list[dict[str, Any]],
) -> dict[str, Any]:
    rep_data = report_info["data"]
    service = report_info["service"]
    transport_status = report_info["status"]
    case_id = review_entry["case_id"] if review_entry is not None else f"unreviewed-{index + 1}"

    reasons: list[str] = []
    missing_human_actions: list[str] = []

    # 1. Transport & parser/audio status from Part A report
    transport_ok = transport_status == "completed"
    if not transport_ok:
        reasons.append(f"part_a_status_{transport_status}")

    model_provenance = "unreported"
    requested_model = "unknown"
    observed_model: str | None = None
    provider_model_verified = False
    parser_exact_match: bool | None = None
    latency_ms: int | None = None
    latency_origin = "unavailable"
    audio_diagnostic_status: str | None = None

    if service == "stt":
        stt_res = (rep_data.get("stt_result") or {}) if transport_ok else {}
        requested_model = str(stt_res.get("requested_model") or "unknown")
        observed_model = stt_res.get("observed_model")
        model_provenance = str(stt_res.get("model_provenance") or "unknown_response_model")
        provider_model_verified = bool(stt_res.get("provider_model_verified"))
        p_vs_t = stt_res.get("provider_parse_vs_truth") or {}
        if transport_ok:
            parser_exact_match = bool(p_vs_t.get("exact_unflagged_match"))
            if not parser_exact_match:
                reasons.append("provider_parse_did_not_match_reference_truth")
            raw_lat = stt_res.get("client_stt_latency_ms")
            if type(raw_lat) is int and not isinstance(raw_lat, bool):
                latency_ms = raw_lat
                latency_origin = "live_http_round_trip"
    else:
        tts_res = (rep_data.get("tts_result") or {}) if transport_ok else {}
        requested_model = (
            f"{tts_res.get('requested_model', 'unknown')}/{tts_res.get('requested_voice', 'unknown')}"
        )
        observed_model = None
        model_provenance = str(tts_res.get("model_provenance") or "unverified_binary_audio_response")
        provider_model_verified = False
        orig_val = tts_res.get("original_audio_validation") or {}
        audio_diagnostic_status = orig_val.get("diagnostic_status")
        if transport_ok:
            if audio_diagnostic_status not in {
                "valid_standard_wav",
                "valid_pcm_with_sentinel_or_mismatched_header",
                "non_wav_container",
            }:
                reasons.append("invalid_tts_audio_validation")
            cache_hit = bool(tts_res.get("cache_hit"))
            raw_lat = tts_res.get("client_tts_latency_ms")
            if cache_hit:
                latency_ms = None
                latency_origin = "cache_hit_excluded_from_live_latency"
            elif type(raw_lat) is int and not isinstance(raw_lat, bool):
                latency_ms = raw_lat
                latency_origin = "live_http_round_trip"

    # 2. Human speech review evaluation
    human_review_status = "pending"
    device_class = review_entry["device_class"] if review_entry is not None else "unreviewed"
    physical_android_verified = False
    heard_variant: str | None = None
    heard_audio_rel_path: str | None = None
    heard_audio_sha256: str | None = None

    if review_entry is None:
        missing_human_actions.append("Add human review entry in manifest bound to report path and SHA256.")
    else:
        details = review_entry["details"]
        if service == "stt":
            heard_audio_rel_path = details["clip_path"]
            heard_audio_sha256 = details["clip_sha256"]
            has_ops = report_info["verified_artifacts"].get("has_financial_ops_in_truth", False)
            required_checks = [
                ("transcript_meaning", details["transcript_meaning"]),
                ("employer_identity", details["employer_identity"]),
                ("consent_verified", details["consent_verified"]),
            ]
            if has_ops:
                required_checks.append(
                    ("financial_numbers_and_dates", details["financial_numbers_and_dates"])
                )
            elif details["financial_numbers_and_dates"] == "fail":
                required_checks.append(("financial_numbers_and_dates", "fail"))

            failed_checks = [name for name, val in required_checks if val == "fail"]
            pending_checks = [name for name, val in required_checks if val == "not_assessed"]
            if failed_checks:
                human_review_status = "failed"
                for name in failed_checks:
                    reasons.append(f"human_stt_{name}_failed")
            elif pending_checks:
                human_review_status = "pending"
                for name in pending_checks:
                    missing_human_actions.append(f"Complete human STT check: {name}.")
            else:
                human_review_status = "passed"
        else:
            heard_variant = details["heard_variant"]
            heard_audio_rel_path = details["heard_audio_path"]
            heard_audio_sha256 = details["heard_audio_sha256"]
            required_checks = [
                ("intelligibility", details["intelligibility"]),
                ("number_and_date_pronunciation", details["number_and_date_pronunciation"]),
                ("no_clipping", details["no_clipping"]),
                ("template_meaning_match", details["template_meaning_match"]),
            ]
            failed_checks = [name for name, val in required_checks if val == "fail"]
            pending_checks = [name for name, val in required_checks if val == "not_assessed"]
            if failed_checks:
                human_review_status = "failed"
                for name in failed_checks:
                    reasons.append(f"human_tts_{name}_failed")
            elif pending_checks:
                human_review_status = "pending"
                for name in pending_checks:
                    missing_human_actions.append(f"Complete human TTS check: {name}.")
            else:
                human_review_status = "passed"

        if device_class == "physical_android" and human_review_status == "passed" and not reasons:
            physical_android_verified = True
        elif device_class != "physical_android":
            missing_human_actions.append(
                f"Verify on physical_android (current review device_class is {device_class})."
            )

    # 3. Cost evidence coverage (optional separate evidence; missing is pending_cost, not failure)
    charges = [c for c in costs_for_case if c["kind"] == "charge"]
    cost_status = "recorded" if charges else "pending_human_observation"
    if not charges:
        missing_human_actions.append(
            "Record manual dashboard credit/INR deduction for this run (optional cost evidence)."
        )

    # 4. Overall case status: failed Part A run or failed parse CANNOT become reviewed_pass
    if reasons:
        overall_case_status = "failed"
    elif human_review_status == "failed":
        overall_case_status = "failed"
    elif human_review_status == "pending":
        overall_case_status = "pending_human_review"
    else:
        overall_case_status = "reviewed_pass"

    return {
        "case_id": case_id,
        "service": service,
        "report_path": report_info["rel_path"],
        "report_sha256": report_info["sha256"],
        "part_a_status": transport_status,
        "requested_model": requested_model,
        "observed_model": observed_model,
        "model_provenance": model_provenance,
        "provider_model_verified": provider_model_verified,
        "parser_exact_match": parser_exact_match,
        "stt_has_financial_ops_in_truth": (
            report_info["verified_artifacts"].get("has_financial_ops_in_truth") if service == "stt" else None
        ),
        "audio_diagnostic_status": audio_diagnostic_status,
        "heard_variant": heard_variant,
        "bound_audio_path": heard_audio_rel_path,
        "bound_audio_sha256": heard_audio_sha256,
        "reviewer_id": review_entry["reviewer_id"] if review_entry else None,
        "reviewed_at": review_entry["reviewed_at"] if review_entry else None,
        "device_class": device_class,
        "physical_android_verified": physical_android_verified,
        "human_review_status": human_review_status,
        "human_review_checks": review_entry["details"] if review_entry else None,
        "cost_status": cost_status,
        "cost_observations": charges,
        "client_latency_ms": latency_ms,
        "latency_origin": latency_origin,
        "overall_case_status": overall_case_status,
        "failure_reasons": reasons,
        "missing_human_actions": missing_human_actions,
        "notes": review_entry["notes"] if review_entry else "",
    }


def _aggregate_costs(cost_observations: list[dict[str, Any]]) -> dict[str, Any]:
    """Sum explicit charges per unit without mixing INR and CREDITS or inferring account totals."""
    charges_by_unit: dict[str, Decimal] = {}
    charge_counts_by_unit: dict[str, int] = {}
    balance_snapshots: list[dict[str, Any]] = []

    for obs in cost_observations:
        if obs["kind"] == "charge":
            unit = obs["unit"]
            charges_by_unit[unit] = charges_by_unit.get(unit, Decimal("0")) + Decimal(obs["amount"])
            charge_counts_by_unit[unit] = charge_counts_by_unit.get(unit, 0) + 1
        else:
            balance_snapshots.append(
                {
                    "observation_id": obs["observation_id"],
                    "case_id": obs["case_id"],
                    "kind": obs["kind"],
                    "amount": obs["amount"],
                    "unit": obs["unit"],
                    "observed_at": obs["observed_at"],
                    "observer_id": obs["observer_id"],
                    "provenance": obs["provenance"],
                }
            )

    return {
        "observed_charges_by_unit": {
            unit: {
                "total_observed_charge": str(total),
                "observation_count": charge_counts_by_unit[unit],
            }
            for unit, total in sorted(charges_by_unit.items())
        },
        "balance_snapshots": balance_snapshots,
        "note": (
            "Manual human observations only. INR and CREDITS are never converted or subtracted across "
            "units, and HTTP attempt counts are never treated as monetary cost."
        ),
    }


def _render_markdown_summary(summary: dict[str, Any]) -> str:
    counts = summary["counts"]
    lines = [
        "# Offline Speech Acceptance & Human Review Summary",
        "",
        f"- **Manifest ID:** {escape_markdown_plain_text(summary['manifest_id'])}",
        f"- **Manifest SHA256:** {summary['manifest_sha256']}",
        f"- **Overall Review Status:** {summary['overall_status']}",
        f"- **Total Planned Cases:** {counts['total_cases']} "
        f"(STT: {counts['stt_cases']}, TTS: {counts['tts_cases']})",
        f"- **Case Outcomes:** {counts['reviewed_pass_cases']} reviewed_pass / "
        f"{counts['pending_cases']} pending / {counts['failed_cases']} failed",
        f"- **Physical Android Verified Cases:** {counts['physical_android_verified_cases']} / "
        f"{counts['total_cases']}",
        f"- **Cases With Recorded Cost Evidence:** {counts['cost_recorded_cases']} / {counts['total_cases']}",
        "",
        "## Scope & Trust Boundary",
        "",
        "- Compatibility and human-review evidence for the listed cases only; "
        "does **not** establish population accuracy rates or production readiness.",
        "- Binary TTS audio responses never cryptographically verify provider model or voice identity.",
        "- SHA256 hashes verify local file consistency across Part A reports, audio files, and the "
        "review manifest; they do not authenticate against hostile local disk modification.",
        "- Raw transcripts, real names, absolute paths, and audio embeds are omitted by default.",
        "",
        "## Per-Case Evidence Table",
        "",
        "| Case ID | Service | Part A Status | Model / Provenance | Human Review | Device Class | "
        "Heard Variant | Cost Status | Overall Case Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    for case in summary["cases"]:
        cid = escape_markdown_plain_text(case["case_id"])
        srv = case["service"].upper()
        pa_st = escape_markdown_plain_text(case["part_a_status"])
        model_cell = escape_markdown_plain_text(f"{case['requested_model']} ({case['model_provenance']})")
        hr_st = escape_markdown_plain_text(case["human_review_status"])
        dev = escape_markdown_plain_text(case["device_class"])
        variant = escape_markdown_plain_text(case["heard_variant"] or "n/a")
        cost_st = escape_markdown_plain_text(case["cost_status"])
        ov_st = escape_markdown_plain_text(case["overall_case_status"])
        lines.append(
            f"| {cid} | {srv} | {pa_st} | {model_cell} | {hr_st} | {dev} | "
            f"{variant} | {cost_st} | **{ov_st}** |"
        )

    lines += ["", "## Case Details, Failures & Pending Human Actions", ""]
    for case in summary["cases"]:
        cid = escape_markdown_plain_text(case["case_id"])
        lines.append(f"### Case {cid} ({case['service'].upper()})")
        lines.append(f"- **Report:** {escape_markdown_plain_text(case['report_path'])}")
        lines.append(f"- **Report SHA256:** {case['report_sha256']}")
        if case["bound_audio_path"]:
            lines.append(
                f"- **Bound Audio:** {escape_markdown_plain_text(case['bound_audio_path'])} "
                f"({case['bound_audio_sha256']})"
            )
        if case["service"] == "stt":
            lines.append(
                f"- **Parser Exact Match vs Reference Truth:** {case['parser_exact_match']} "
                f"(Truth has financial ops: {case['stt_has_financial_ops_in_truth']})"
            )
        else:
            lines.append(
                "- **Original WAV Diagnostic:** "
                + escape_markdown_plain_text(str(case["audio_diagnostic_status"]))
            )
        if case["failure_reasons"]:
            escaped_reasons = ", ".join(escape_markdown_plain_text(r) for r in case["failure_reasons"])
            lines.append(f"- **Failure Reasons:** {escaped_reasons}")
        if case["missing_human_actions"]:
            for action in case["missing_human_actions"]:
                lines.append(f"- **Pending Action:** {escape_markdown_plain_text(action)}")
        if case["notes"]:
            lines.append(f"- **Reviewer Notes (escaped):** {escape_markdown_plain_text(case['notes'])}")
        lines.append("")

    lines += ["## Manual Cost Observations", ""]
    cost_summary = summary["cost_summary"]
    if cost_summary["observed_charges_by_unit"]:
        for unit, info in cost_summary["observed_charges_by_unit"].items():
            lines.append(
                f"- **{escape_markdown_plain_text(unit)}:** "
                f"{escape_markdown_plain_text(info['total_observed_charge'])} "
                f"across {info['observation_count']} charge observation(s)"
            )
    else:
        lines.append("- No per-run charge observations recorded yet.")
    lines.append(f"- {escape_markdown_plain_text(cost_summary['note'])}")
    lines.append("")
    return "\n".join(lines)


def execute_review(
    args: argparse.Namespace,
    *,
    root: Path = ROOT,
) -> tuple[int, dict[str, Any]]:
    """Validate inputs, evaluate human review evidence, and write atomic JSON and Markdown summaries."""
    try:
        root = root.absolute()
        live_root = root / LIVE_CHECK_SUBDIR
        if _is_reparse_or_symlink(live_root.parent) or _is_reparse_or_symlink(live_root):
            raise ReviewValidationError("unsafe_live_check_root")
        if not live_root.is_dir():
            raise ReviewValidationError("missing_live_check_root")

        # 1. Resolve and validate output directory before reading inputs
        out_dir_arg = getattr(args, "out_dir", None)
        out_id_arg = getattr(args, "out_id", None)
        if out_dir_arg is not None and out_id_arg is not None:
            raise ReviewValidationError("conflicting_output_options")
        if out_dir_arg is not None:
            raw_out = Path(out_dir_arg)
            if not raw_out.is_absolute():
                raw_out = root / raw_out
            out_dir = _ensure_safe_subpath(raw_out, live_root, must_exist=False)
            if out_dir == live_root.resolve():
                raise ReviewValidationError("out_dir_must_be_subdirectory")
        else:
            out_name = _validate_safe_id(out_id_arg or "review-summary", "out_id")
            out_dir = _ensure_safe_subpath(
                live_root / "reviews" / out_name,
                live_root,
                must_exist=False,
            )

        if out_dir.exists() or _is_reparse_or_symlink(out_dir):
            raise ReviewValidationError("output_collision")

        # 2. Validate report list
        raw_reports = getattr(args, "reports", None) or []
        if not raw_reports or len(raw_reports) > MAX_REPORTS_COUNT:
            raise ReviewValidationError("invalid_reports_count")

        reports_by_rel_path: dict[str, dict[str, Any]] = {}
        ordered_reports: list[dict[str, Any]] = []
        for rep_arg in raw_reports:
            raw_rep = Path(rep_arg)
            if not raw_rep.is_absolute():
                raw_rep = root / raw_rep
            rep_path = _ensure_safe_subpath(raw_rep, live_root, must_exist=True, expect_file=True)
            if rep_path.is_relative_to(out_dir) or out_dir.is_relative_to(rep_path.parent):
                if rep_path.parent == out_dir:
                    raise ReviewValidationError("input_output_overlap")
            rep_rel = _rel_posix(rep_path, root)
            if rep_rel in reports_by_rel_path:
                raise ReviewValidationError("duplicate_report_input")
            rep_info = _validate_part_a_report(rep_path, root, live_root)
            reports_by_rel_path[rep_rel] = rep_info
            ordered_reports.append(rep_info)

        # 3. Validate manifest
        manifest_arg = getattr(args, "manifest", None)
        if manifest_arg is None:
            raise ReviewValidationError("manifest_required")
        raw_man = Path(manifest_arg)
        if not raw_man.is_absolute():
            raw_man = root / raw_man
        manifest_path = _ensure_safe_subpath(raw_man, live_root, must_exist=True, expect_file=True)
        if manifest_path.parent == out_dir:
            raise ReviewValidationError("input_output_overlap")

        manifest_info = _validate_manifest(
            manifest_path,
            reports_by_rel_path=reports_by_rel_path,
            root=root,
            live_root=live_root,
        )

        # 4. Evaluate each report case
        cases: list[dict[str, Any]] = []
        for idx, rep_info in enumerate(ordered_reports):
            rev = manifest_info["reviews_by_report"].get(rep_info["rel_path"])
            cid = rev["case_id"] if rev is not None else f"unreviewed-{idx + 1}"
            case_costs = [c for c in manifest_info["cost_observations"] if c["case_id"] == cid]
            cases.append(_evaluate_case(idx, rep_info, rev, case_costs))

        reviewed_pass_count = sum(1 for c in cases if c["overall_case_status"] == "reviewed_pass")
        failed_count = sum(1 for c in cases if c["overall_case_status"] == "failed")
        pending_count = sum(1 for c in cases if c["overall_case_status"] == "pending_human_review")
        phys_android_count = sum(1 for c in cases if c["physical_android_verified"])
        cost_recorded_count = sum(1 for c in cases if c["cost_status"] == "recorded")

        if failed_count > 0:
            overall_status = "failed"
            exit_code = EXIT_PENDING_OR_FAILED
        elif pending_count > 0:
            overall_status = "pending_human_evidence"
            exit_code = EXIT_PENDING_OR_FAILED
        else:
            overall_status = "reviewed_complete"
            exit_code = EXIT_COMPLETE_REVIEWED

        summary_payload: dict[str, Any] = {
            "schema": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "mode": "offline_human_review",
            "network_used": False,
            "provider_calls": 0,
            "manifest_id": manifest_info["manifest_id"],
            "manifest_path": manifest_info["manifest_path"],
            "manifest_sha256": manifest_info["manifest_sha256"],
            "overall_status": overall_status,
            "production_ready_claim": False,
            "counts": {
                "total_cases": len(cases),
                "stt_cases": sum(1 for c in cases if c["service"] == "stt"),
                "tts_cases": sum(1 for c in cases if c["service"] == "tts"),
                "reviewed_pass_cases": reviewed_pass_count,
                "pending_cases": pending_count,
                "failed_cases": failed_count,
                "physical_android_verified_cases": phys_android_count,
                "cost_recorded_cases": cost_recorded_count,
            },
            "cases": cases,
            "cost_summary": _aggregate_costs(manifest_info["cost_observations"]),
            "limitations": [
                "Per-case compatibility and human-review evidence only; not a general accuracy rate.",
                "Binary TTS responses do not verify model or voice identity.",
                "File SHA256 bindings verify local consistency, not protection against a hostile local user.",
                "Physical Android worker-app checklist and 10-recording corpus remain separate gates.",
            ],
        }

        # 5. Exclusively claim output directory and write summary.json and summary.md atomically
        out_dir.parent.mkdir(parents=True, exist_ok=True)
        try:
            out_dir.mkdir(exist_ok=False)
        except FileExistsError:
            raise ReviewValidationError("output_collision") from None

        json_out = out_dir / "summary.json"
        md_out = out_dir / "summary.md"
        try:
            # JSON is the final completion artifact. Remove our own partial bundle
            # on failure; never recursively remove a directory or unrelated files.
            _atomic_write_text(md_out, _render_markdown_summary(summary_payload))
            _atomic_write_json(json_out, summary_payload)
        except OSError:
            for output in (json_out, md_out):
                temporary = output.with_name(f".{output.name}.{os.getpid()}.tmp")
                for owned_file in (output, temporary):
                    try:
                        owned_file.unlink(missing_ok=True)
                    except OSError:
                        pass
            try:
                out_dir.rmdir()
            except OSError:
                pass
            raise
        return exit_code, summary_payload

    except ReviewValidationError as exc:
        return EXIT_INVALID_INPUT, {
            "schema": 1,
            "status": "invalid_review_input",
            "error_code": exc.code,
            "network_used": False,
            "provider_calls": 0,
        }
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return EXIT_INVALID_INPUT, {
            "schema": 1,
            "status": "invalid_review_input",
            "error_code": "local_io_failure",
            "network_used": False,
            "provider_calls": 0,
        }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="Human review manifest JSON under data/live-check/",
    )
    parser.add_argument(
        "--reports",
        type=Path,
        nargs="+",
        required=True,
        help="One or more Part A report.json paths under data/live-check/",
    )
    parser.add_argument(
        "--out-id",
        default=None,
        help="Fresh subdirectory name under data/live-check/reviews/",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Explicit fresh output directory under data/live-check/",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    code, report = execute_review(args)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
