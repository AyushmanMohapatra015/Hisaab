"""Offline regressions for Part B human speech review and acceptance reporting ."""

from __future__ import annotations

import hashlib
import io
import json
import struct
import sys
import wave
from pathlib import Path
from typing import Any

import pytest
import respx

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.review_live_speech import (  # noqa: E402
    EXIT_COMPLETE_REVIEWED,
    EXIT_INVALID_INPUT,
    EXIT_PENDING_OR_FAILED,
    build_arg_parser,
    execute_review,
)


@pytest.fixture(autouse=True)
def block_any_network():
    with respx.mock(assert_all_mocked=True, assert_all_called=False):
        yield


def _wav(sentinel=False):
    output = io.BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\0\0" * 16000)
    data = output.getvalue()
    if sentinel:
        data = (
            data[:4] + struct.pack("<I", 0x7FFFFFFF) + data[8:40] + struct.pack("<I", 0x7FFFFFFF) + data[44:]
        )
    return data


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_synthetic_part_a_artifacts(
    tmp_path: Path,
    *,
    stt_status: str = "completed",
    stt_has_ops: bool = False,
    stt_parse_match: bool = True,
    tts_status: str = "completed",
    tts_with_remux: bool = True,
) -> dict[str, Any]:
    live_root = tmp_path / "data" / "live-check"
    rec_dir = live_root / "recordings"
    stt_run = live_root / "runs" / "stt-01"
    tts_run = live_root / "runs" / "tts-01"
    rec_dir.mkdir(parents=True, exist_ok=True)
    stt_run.mkdir(parents=True, exist_ok=True)
    tts_run.mkdir(parents=True, exist_ok=True)

    clip_bytes = _wav()
    clip_path = rec_dir / "query.wav"
    clip_path.write_bytes(clip_bytes)
    clip_sha = _sha256_bytes(clip_bytes)

    truth_ops = (
        [{"kind": "WORK", "employer": "शर्मा जी", "date": "2026-10-30", "days": 1.0, "rate_inr": 500}]
        if stt_has_ops
        else []
    )
    stt_result = (
        {
            "requested_model": "prisma-v2.5",
            "observed_model": "prisma-v2.5",
            "model_provenance": "verified_match",
            "provider_model_verified": True,
            "detected_language_code": "hi-IN",
            "request_id": "req-1",
            "client_stt_latency_ms": 887,
            "timing_scope": "http_post_round_trip_including_upload_retries_and_waits",
            "parse_latency_ms": 1.2,
            "provider_transcript": "SECRET_RAW_TRANSCRIPT_DO_NOT_ECHO_IN_SUMMARY",
            "provider_parse": {
                "intent": "ADD_ENTRIES" if stt_has_ops else "QUERY_BALANCE",
                "ops": truth_ops,
                "query": None if stt_has_ops else "शर्मा जी",
                "missing": [],
                "flags": [],
            },
            "provider_parse_vs_truth": {
                "intent_match": stt_parse_match,
                "ops_match": stt_parse_match,
                "query_match": stt_parse_match,
                "flagged_or_missing": not stt_parse_match,
                "exact_unflagged_match": stt_parse_match,
            },
            "human_reference": {
                "status": "VALID_HUMAN_REFERENCE",
                "path": "data/live-check/recordings/query.json",
                "sha256": "a" * 64,
                "id": "phone-query-1",
                "reference_date": "2026-10-30",
                "human_transcript": "SECRET_HUMAN_TRANSCRIPT",
                "employers": ["शर्मा जी"],
                "truth": {
                    "intent": "ADD_ENTRIES" if stt_has_ops else "QUERY_BALANCE",
                    "ops": truth_ops,
                    "query": None if stt_has_ops else "शर्मा जी",
                },
            },
            "clip": {
                "status": "VALID_MONO_16KHZ_16BIT_WAV",
                "path": "data/live-check/recordings/query.wav",
                "sha256": clip_sha,
                "byte_length": len(clip_bytes),
                "duration_ms": 4473,
            },
            "observation_artifact": "data/live-check/runs/stt-01/stt_observation.json",
        }
        if stt_status == "completed"
        else None
    )

    stt_report_data = {
        "schema": 1,
        "started_at": "2026-10-30T10:00:00+00:00",
        "completed_at": "2026-10-30T10:00:01+00:00",
        "wall_elapsed_ms": 900,
        "mode": "live",
        "service": "stt",
        "status": stt_status,
        "error_code": None if stt_status == "completed" else "eval_attempt_limit_reached",
        "http_status_code": None if stt_status == "completed" else 503,
        "network_used": True,
        "budget": {
            "usage_db_path": "data/live-check/usage.db",
            "prior_cumulative_attempts_used": 0,
            "run_attempts_used": 1,
            "run_max_attempts": 1,
            "cumulative_attempts_used": 1,
            "total_cap": 2,
            "remaining_cumulative_allowance": 1,
            "note": "HTTP attempt counts are transport attempts, not monetary provider credits.",
        },
        "stt_result": stt_result,
        "tts_result": None,
        "pending_human_checks": [],
    }
    stt_report_path = stt_run / "report.json"
    stt_report_path.write_text(json.dumps(stt_report_data, ensure_ascii=False, indent=2), encoding="utf-8")
    stt_report_sha = _sha256_bytes(stt_report_path.read_bytes())

    orig_tts_bytes = _wav(sentinel=True)
    orig_tts_path = tts_run / "tts_original.wav"
    orig_tts_path.write_bytes(orig_tts_bytes)
    orig_tts_sha = _sha256_bytes(orig_tts_bytes)

    remux_tts_bytes = _wav()
    remux_tts_path = tts_run / "tts_listening.wav"
    if tts_with_remux:
        remux_tts_path.write_bytes(remux_tts_bytes)
    remux_tts_sha = _sha256_bytes(remux_tts_bytes)

    tts_result = (
        {
            "specimen_id": "balance_500_200_300",
            "template_fn": "templates_hi.balance",
            "text": "शर्मा जी के यहाँ एक दिन का काम, कुल कमाई पाँच सौ रुपये, मिले दो सौ रुपये, बाकी तीन सौ रुपये।",
            "requested_model": "timbre-v3.0",
            "requested_voice": "Shivani",
            "observed_model": None,
            "model_provenance": "unverified_binary_audio_response",
            "provider_model_verified": False,
            "cache_hit": False,
            "cache_path": "data/live-check/runs/tts-01/tts-cache/key.wav",
            "client_tts_latency_ms": 620,
            "original_artifact_path": "data/live-check/runs/tts-01/tts_original.wav",
            "original_audio_validation": {
                "byte_length": len(orig_tts_bytes),
                "sha256": orig_tts_sha,
                "diagnostic_status": "valid_pcm_with_sentinel_or_mismatched_header",
                "actual_duration_ms": 7680,
                "sentinel_or_mismatched_length": True,
            },
            "remuxed_listening_copy": (
                {
                    "listening_copy_path": "data/live-check/runs/tts-01/tts_listening.wav",
                    "listening_copy_sha256": remux_tts_sha,
                    "listening_copy_byte_length": len(remux_tts_bytes),
                    "listening_copy_duration_ms": 7680,
                    "diagnostic_status": "valid_standard_wav",
                }
                if tts_with_remux
                else None
            ),
        }
        if tts_status == "completed"
        else None
    )

    tts_report_data = {
        "schema": 1,
        "started_at": "2026-10-30T10:05:00+00:00",
        "completed_at": "2026-10-30T10:05:01+00:00",
        "wall_elapsed_ms": 650,
        "mode": "live",
        "service": "tts",
        "status": tts_status,
        "error_code": None if tts_status == "completed" else "provider_error",
        "http_status_code": None if tts_status == "completed" else 500,
        "network_used": True,
        "budget": {
            "usage_db_path": "data/live-check/usage.db",
            "prior_cumulative_attempts_used": 1,
            "run_attempts_used": 1,
            "run_max_attempts": 1,
            "cumulative_attempts_used": 2,
            "total_cap": 2,
            "remaining_cumulative_allowance": 0,
            "note": "HTTP attempt counts are transport attempts, not monetary provider credits.",
        },
        "stt_result": None,
        "tts_result": tts_result,
        "pending_human_checks": [],
    }
    tts_report_path = tts_run / "report.json"
    tts_report_path.write_text(json.dumps(tts_report_data, ensure_ascii=False, indent=2), encoding="utf-8")
    tts_report_sha = _sha256_bytes(tts_report_path.read_bytes())

    return {
        "live_root": live_root,
        "clip_path": clip_path,
        "clip_sha": clip_sha,
        "stt_report_path": stt_report_path,
        "stt_report_sha": stt_report_sha,
        "orig_tts_path": orig_tts_path,
        "orig_tts_sha": orig_tts_sha,
        "remux_tts_path": remux_tts_path,
        "remux_tts_sha": remux_tts_sha,
        "tts_report_path": tts_report_path,
        "tts_report_sha": tts_report_sha,
    }


def _make_manifest(
    artifacts: dict[str, Any],
    *,
    stt_fin_verdict: str = "not_applicable",
    tts_num_verdict: str = "not_assessed",
    tts_device: str = "desktop",
    tts_variant: str = "remux",
    include_tts_review: bool = True,
    notes_text: str = "Good and clear audio.",
) -> Path:
    heard_path = (
        "data/live-check/runs/tts-01/tts_listening.wav"
        if tts_variant == "remux"
        else "data/live-check/runs/tts-01/tts_original.wav"
    )
    heard_sha = artifacts["remux_tts_sha"] if tts_variant == "remux" else artifacts["orig_tts_sha"]

    reviews = [
        {
            "case_id": "stt-balance-query-01",
            "report_path": "data/live-check/runs/stt-01/report.json",
            "report_sha256": artifacts["stt_report_sha"],
            "service": "stt",
            "reviewer_id": "human-01",
            "reviewed_at": "2026-10-30T16:00:00+05:30",
            "device_class": "physical_android",
            "stt_review": {
                "clip_path": "data/live-check/recordings/query.wav",
                "clip_sha256": artifacts["clip_sha"],
                "transcript_meaning": "pass",
                "financial_numbers_and_dates": stt_fin_verdict,
                "employer_identity": "pass",
                "consent_verified": "pass",
                "notes": "Balance query understood accurately.",
            },
            "notes": notes_text,
        }
    ]
    if include_tts_review:
        reviews.append(
            {
                "case_id": "tts-balance-specimen-01",
                "report_path": "data/live-check/runs/tts-01/report.json",
                "report_sha256": artifacts["tts_report_sha"],
                "service": "tts",
                "reviewer_id": "human-01",
                "reviewed_at": "2026-10-30T16:10:00+05:30",
                "device_class": tts_device,
                "tts_review": {
                    "heard_variant": tts_variant,
                    "heard_audio_path": heard_path,
                    "heard_audio_sha256": heard_sha,
                    "intelligibility": "pass",
                    "number_and_date_pronunciation": tts_num_verdict,
                    "no_clipping": "pass",
                    "template_meaning_match": "pass",
                    "notes": "Listened to local remux copy.",
                },
                "notes": notes_text,
            }
        )

    manifest_data = {
        "schema": 1,
        "manifest_id": "first-live-reviews",
        "reviews": reviews,
        "cost_observations": [
            {
                "observation_id": "obs-stt-cost-1",
                "case_id": "stt-balance-query-01",
                "kind": "charge",
                "amount": "0.04",
                "unit": "INR",
                "observed_at": "2026-10-30T16:05:00+05:30",
                "observer_id": "human-01",
                "provenance": "User-reported dashboard deduction after first STT query",
            }
        ],
    }
    manifest_path = artifacts["live_root"] / "manifest.json"
    manifest_path.write_text(json.dumps(manifest_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


# ==============================================================================
# 1. Valid Pending vs Complete vs Failed Review, Zero Side Effects & Escaping
# ==============================================================================


def test_partial_human_review_produces_pending_summary_without_touching_env_or_usage_db(tmp_path):
    # Write a canary .env to verify it is never read or leaked
    (tmp_path / ".env").write_text("GNANI_API_KEY=SUPER_SECRET_DO_NOT_READ\n", encoding="utf-8")
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(
        arts,
        tts_num_verdict="not_assessed",
        tts_device="desktop",
        notes_text="Good clarity <script>alert(1)</script> [click](https://evil.example) | table",
    )

    args = build_arg_parser().parse_args(
        [
            "--manifest",
            str(manifest),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            "rev-pending-01",
        ]
    )
    code, summary = execute_review(args, root=tmp_path)

    assert code == EXIT_PENDING_OR_FAILED
    assert summary["overall_status"] == "pending_human_evidence"
    assert summary["network_used"] is False
    assert summary["provider_calls"] == 0
    assert summary["production_ready_claim"] is False
    assert not (tmp_path / "data" / "live-check" / "usage.db").exists()

    # STT case passed human review on physical_android; TTS case is pending number assessment & physical phone
    stt_case = summary["cases"][0]
    tts_case = summary["cases"][1]
    assert stt_case["overall_case_status"] == "reviewed_pass"
    assert stt_case["physical_android_verified"] is True
    assert stt_case["cost_status"] == "recorded"

    assert tts_case["overall_case_status"] == "pending_human_review"
    assert tts_case["physical_android_verified"] is False
    assert tts_case["provider_model_verified"] is False
    assert tts_case["model_provenance"] == "unverified_binary_audio_response"
    assert tts_case["cost_status"] == "pending_human_observation"

    out_dir = tmp_path / "data" / "live-check" / "reviews" / "rev-pending-01"
    md_text = (out_dir / "summary.md").read_text(encoding="utf-8")
    json_text = (out_dir / "summary.json").read_text(encoding="utf-8")

    # Never leaks raw transcripts, .env secrets, or unescaped HTML/links
    assert "SECRET_RAW_TRANSCRIPT" not in md_text
    assert "SECRET_RAW_TRANSCRIPT" not in json_text
    assert "SUPER_SECRET_DO_NOT_READ" not in md_text
    assert "SUPER_SECRET_DO_NOT_READ" not in json_text
    assert "<script>" not in md_text
    assert "[click](https://evil.example)" not in md_text
    assert "&lt;script&gt;" in md_text


def test_complete_review_on_physical_android_exits_zero_and_distinguishes_emulation(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    # Emulated phone does not count as physical_android_verified
    man_emulated = _make_manifest(arts, tts_num_verdict="pass", tts_device="emulated_phone")
    args_em = build_arg_parser().parse_args(
        [
            "--manifest",
            str(man_emulated),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            "rev-emulated",
        ]
    )
    code_em, sum_em = execute_review(args_em, root=tmp_path)
    assert code_em == EXIT_COMPLETE_REVIEWED
    assert sum_em["overall_status"] == "reviewed_complete"
    assert sum_em["counts"]["physical_android_verified_cases"] == 1  # Only STT was physical_android

    # Physical Android on both
    man_phys = _make_manifest(arts, tts_num_verdict="pass", tts_device="physical_android")
    args_phys = build_arg_parser().parse_args(
        [
            "--manifest",
            str(man_phys),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            "rev-physical",
        ]
    )
    code_ph, sum_ph = execute_review(args_phys, root=tmp_path)
    assert code_ph == EXIT_COMPLETE_REVIEWED
    assert sum_ph["counts"]["physical_android_verified_cases"] == 2


# ==============================================================================
# 2. Failed Part A Run or Failed Parse Cannot Become Pass
# ==============================================================================


def test_failed_part_a_run_or_failed_parse_cannot_pass_even_with_positive_review(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path, stt_status="completed", stt_parse_match=False)
    manifest = _make_manifest(arts, tts_num_verdict="pass", tts_device="physical_android")

    args = build_arg_parser().parse_args(
        [
            "--manifest",
            str(manifest),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            "rev-parse-fail",
        ]
    )
    code, summary = execute_review(args, root=tmp_path)
    assert code == EXIT_PENDING_OR_FAILED
    assert summary["overall_status"] == "failed"
    assert summary["cases"][0]["overall_case_status"] == "failed"
    assert "provider_parse_did_not_match_reference_truth" in summary["cases"][0]["failure_reasons"]


def test_cap_exhausted_part_a_report_remains_failed(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path, stt_status="cap_exhausted")
    manifest = _make_manifest(arts, include_tts_review=False)
    args = build_arg_parser().parse_args(
        [
            "--manifest",
            str(manifest),
            "--reports",
            str(arts["stt_report_path"]),
            "--out-id",
            "rev-cap-exhausted",
        ]
    )
    code, summary = execute_review(args, root=tmp_path)
    assert code == EXIT_PENDING_OR_FAILED
    assert summary["overall_status"] == "failed"
    assert summary["cases"][0]["overall_case_status"] == "failed"
    assert "part_a_status_cap_exhausted" in summary["cases"][0]["failure_reasons"]


# ==============================================================================
# 3. Hash Binding: Report Drift, Audio Drift, Wrong Heard Variant/Remux Hash
# ==============================================================================


def test_modified_report_or_audio_bytes_or_wrong_remux_binding_fails_validation(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, tts_num_verdict="pass", tts_variant="remux")

    # 1. Tamper with heard remux WAV bytes after manifest creation
    orig_remux = arts["remux_tts_path"].read_bytes()
    arts["remux_tts_path"].write_bytes(orig_remux + b"\x00\x00")
    args = build_arg_parser().parse_args(
        [
            "--manifest",
            str(manifest),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            "rev-tampered-audio",
        ]
    )
    code, rep = execute_review(args, root=tmp_path)
    assert code == EXIT_INVALID_INPUT
    assert rep["error_code"] == "report_remux_audio_hash_mismatch"
    assert not (tmp_path / "data" / "live-check" / "reviews" / "rev-tampered-audio").exists()

    # Restore remux bytes, but claim heard_variant="remux" with original's path/hash
    arts["remux_tts_path"].write_bytes(orig_remux)
    man_data = json.loads(manifest.read_text(encoding="utf-8"))
    man_data["reviews"][1]["tts_review"]["heard_audio_path"] = "data/live-check/runs/tts-01/tts_original.wav"
    man_data["reviews"][1]["tts_review"]["heard_audio_sha256"] = arts["orig_tts_sha"]
    manifest.write_text(json.dumps(man_data), encoding="utf-8")

    code2, rep2 = execute_review(args, root=tmp_path)
    assert code2 == EXIT_INVALID_INPUT
    assert rep2["error_code"] == "heard_audio_does_not_match_report_variant"

    # 3. Modify Part A report bytes without updating manifest report_sha256
    manifest = _make_manifest(arts, tts_num_verdict="pass", tts_variant="remux")
    arts["stt_report_path"].write_text(
        arts["stt_report_path"].read_text(encoding="utf-8") + "\n", encoding="utf-8"
    )
    code3, rep3 = execute_review(args, root=tmp_path)
    assert code3 == EXIT_INVALID_INPUT
    assert rep3["error_code"] == "manifest_report_hash_mismatch"


# ==============================================================================
# 4. Schema, Legacy Reports, Duplicate/Conflicting Reviews, Cost Validation
# ==============================================================================


def test_unsupported_legacy_report_schema_is_rejected_with_clear_error(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    legacy_path = arts["live_root"] / "runs" / "legacy- report.json"
    legacy_path.write_text(json.dumps({"transcript": "शर्मा जी", "latency_ms": 887}), encoding="utf-8")
    manifest = _make_manifest(arts)

    args = build_arg_parser().parse_args(
        ["--manifest", str(manifest), "--reports", str(legacy_path), "--out-id", "rev-legacy"]
    )
    code, rep = execute_review(args, root=tmp_path)
    assert code == EXIT_INVALID_INPUT
    assert rep["error_code"] == "unsupported_legacy_or_unknown_report_schema"


def _args(arts, manifest, out_id="review"):
    return build_arg_parser().parse_args(
        [
            "--manifest",
            str(manifest),
            "--reports",
            str(arts["stt_report_path"]),
            str(arts["tts_report_path"]),
            "--out-id",
            out_id,
        ]
    )


def _change_report(arts, manifest, service, mutate):
    path = arts[service + "_report_path"]
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    manifest_data = json.loads(manifest.read_text(encoding="utf-8"))
    for review in manifest_data["reviews"]:
        if review["service"] == service:
            review["report_sha256"] = _sha256_bytes(path.read_bytes())
    manifest.write_text(json.dumps(manifest_data), encoding="utf-8")


@pytest.mark.parametrize("field", ["transcript_meaning", "employer_identity"])
def test_required_stt_checks_cannot_be_skipped(tmp_path, field):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, tts_num_verdict="pass")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["reviews"][0]["stt_review"][field] = "not_applicable"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    code, _ = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r["stt_result"]["provider_parse_vs_truth"].update(exact_unflagged_match="false"),
        lambda r: r["budget"].update(run_attempts_used=True),
        lambda r: r["budget"].update(cumulative_attempts_used=0),
        lambda r: r.update(network_used="false"),
        lambda r: r.update(unknown_field="not part of report schema"),
        lambda r: r["stt_result"].update(provider_parse_vs_truth=[]),
    ],
)
def test_malformed_report_cannot_claim_success(tmp_path, mutation):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, tts_num_verdict="pass")
    _change_report(arts, manifest, "stt", mutation)
    code, _ = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT


def test_invalid_tts_diagnostic_cannot_pass_positive_human_review(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, tts_num_verdict="pass")
    _change_report(
        arts,
        manifest,
        "tts",
        lambda r: r["tts_result"]["original_audio_validation"].update(
            diagnostic_status="truncated_data_chunk"
        ),
    )
    code, summary = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_PENDING_OR_FAILED
    assert summary["cases"][1]["overall_case_status"] == "failed"


def test_unreviewed_id_cannot_collide_with_explicit_case_id(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, include_tts_review=False)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["reviews"][0]["case_id"] = "unreviewed-2"
    data["cost_observations"] = []
    manifest.write_text(json.dumps(data), encoding="utf-8")
    code, _ = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT


def test_cost_charge_without_case_cannot_be_double_counted(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["cost_observations"][0]["case_id"] = None
    manifest.write_text(json.dumps(data), encoding="utf-8")
    code, _ = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT


@pytest.mark.parametrize(
    "mutator",
    [
        lambda m: m.update(schema=True),
        lambda m: m.update(extra_unknown=1),
        lambda m: m["reviews"][0]["stt_review"].update(financial_numbers_and_dates="pass"),
        lambda m: m["reviews"].append(dict(m["reviews"][0], case_id="duplicate")),
        lambda m: m["cost_observations"][0].update(amount="0.040009"),
        lambda m: m["cost_observations"][0].update(amount=True),
        lambda m: m["cost_observations"][0].update(unit="USD"),
        lambda m: m["cost_observations"].append(dict(m["cost_observations"][0], observation_id="dup-charge")),
        lambda m: m["reviews"][0].update(reviewed_at="2026-10-30T10:00:00"),
        lambda m: m["reviews"][0].update(device_class=["desktop"]),
        lambda m: m["reviews"][0]["stt_review"].update(extra_unknown="x"),
    ],
)
def test_manifest_strict_schema_and_cost_validations(tmp_path, mutator):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    mutator(data)
    manifest.write_text(json.dumps(data), encoding="utf-8")
    code, _ = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT
    assert not (arts["live_root"] / "reviews").exists()


def test_missing_reviews_remain_pending_not_pass(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = arts["live_root"] / "manifest.json"
    manifest.write_text(json.dumps(dict(schema=1, reviews=[])), encoding="utf-8")
    code, summary = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_PENDING_OR_FAILED
    assert summary["counts"]["pending_cases"] == 2
    assert summary["counts"]["reviewed_pass_cases"] == 0


def test_cost_units_remain_separate_and_cache_latency_is_excluded(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts, tts_num_verdict="pass")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["cost_observations"].append(
        dict(
            data["cost_observations"][0],
            observation_id="tts-credit",
            case_id="tts-balance-specimen-01",
            amount="0.25",
            unit="CREDITS",
        )
    )
    manifest.write_text(json.dumps(data), encoding="utf-8")
    _change_report(arts, manifest, "tts", lambda r: r["tts_result"].update(cache_hit=True))
    code, summary = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_COMPLETE_REVIEWED
    costs = summary["cost_summary"]["observed_charges_by_unit"]
    assert costs["INR"]["total_observed_charge"] == "0.04"
    assert costs["CREDITS"]["total_observed_charge"] == "0.25"
    assert summary["cases"][1]["client_latency_ms"] is None
    assert summary["cases"][1]["provider_model_verified"] is False


def test_no_inputs_modified_and_output_collision_refused(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    paths = [manifest, arts["stt_report_path"], arts["tts_report_path"], arts["clip_path"]]
    before = {p: p.read_bytes() for p in paths}
    args = _args(arts, manifest)
    assert execute_review(args, root=tmp_path)[0] == EXIT_PENDING_OR_FAILED
    code, rep = execute_review(args, root=tmp_path)
    assert code == EXIT_INVALID_INPUT and rep["error_code"] == "output_collision"
    assert before == {p: p.read_bytes() for p in paths}


@pytest.mark.parametrize("relative", ["data/live-check/../outside", "data/outside"])
def test_unsafe_output_paths_rejected(tmp_path, relative):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    args = _args(arts, manifest)
    args.out_id = None
    args.out_dir = Path(relative)
    assert execute_review(args, root=tmp_path)[0] == EXIT_INVALID_INPUT


@pytest.mark.parametrize("private_name", [".env", "usage.db"])
def test_private_settings_and_usage_never_read(tmp_path, monkeypatch, private_name):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    canary = arts["live_root"] / private_name
    canary.write_text("private data", encoding="utf-8")
    original = Path.read_bytes

    def guarded(self):
        if self == canary:
            raise AssertionError("Private input read")
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", guarded)
    args = _args(arts, manifest)
    args.reports = [canary]
    code, rep = execute_review(args, root=tmp_path)
    assert code == EXIT_INVALID_INPUT and rep["error_code"] == "forbidden_private_input"


def test_summary_bundle_write_failure_has_no_partial_success(tmp_path, monkeypatch):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)

    def fail(*args):
        raise OSError("private exception detail")

    monkeypatch.setattr("scripts.review_live_speech._atomic_write_json", fail)
    code, rep = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT
    assert "private exception detail" not in json.dumps(rep)
    assert not (arts["live_root"] / "reviews/review/summary.json").exists()
    assert not (arts["live_root"] / "reviews/review/summary.md").exists()


def test_windows_reparse_ancestor_rejected(tmp_path, monkeypatch):
    from types import SimpleNamespace

    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    original = Path.lstat
    target = arts["stt_report_path"].parent

    def stat(self):
        st = original(self)
        if self == target:
            return SimpleNamespace(st_mode=st.st_mode, st_file_attributes=0x400)
        return st

    monkeypatch.setattr(Path, "lstat", stat)
    code, rep = execute_review(_args(arts, manifest), root=tmp_path)
    assert code == EXIT_INVALID_INPUT and rep["error_code"] == "symlink_rejected"


def test_duplicate_json_fields_are_not_silently_accepted(tmp_path):
    arts = _write_synthetic_part_a_artifacts(tmp_path)
    manifest = _make_manifest(arts)
    manifest.write_text('{"schema":1,"schema":1,"reviews":[]}', encoding="utf-8")
    assert execute_review(_args(arts, manifest), root=tmp_path)[0] == EXIT_INVALID_INPUT
