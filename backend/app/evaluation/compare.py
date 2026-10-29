"""Pure paired comparison aggregation and report builder for Prisma v2.5 vs Prisma v3.0."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.gnani.stt_contract import DEFAULT_STT_MODEL, EXPERIMENTAL_STT_MODEL
from app.nlu.parse import parse

COMPARE_MODELS: tuple[str, str] = (DEFAULT_STT_MODEL, EXPERIMENTAL_STT_MODEL)

METRIC_KEYS: tuple[str, ...] = (
    "exact_amounts",
    "employer_match",
    "full_ops_with_date",
    "intent_match",
    "clarification_flagged",
    "unflagged_mismatch",
)


def percentile(values: list[int | float], fraction: float) -> int | float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, round((len(ordered) - 1) * fraction))
    return ordered[idx]


def _signature(ops: list[dict[str, Any]], fields: tuple[str, ...]) -> list[tuple[Any, ...]]:
    return [tuple(op.get(field) for field in fields) for op in ops]


def evaluate_transcript_against_truth(
    transcript: str,
    *,
    employers: list[str],
    reference_date: str,
    truth: dict[str, Any],
) -> dict[str, Any]:
    """
    Pure NLU evaluation of a single STT transcript against truth.
    Does not run production warning gates or claim spoken confirmation read-back.
    """
    parsed = parse(transcript, employers, today=date.fromisoformat(reference_date))
    truth_ops = truth["ops"]
    numeric_fields = ("kind", "days", "rate_inr", "amount_inr")
    full_op_fields = ("kind", "employer", "date", "days", "rate_inr", "amount_inr")

    exact_amounts = _signature(parsed.ops, numeric_fields) == _signature(truth_ops, numeric_fields)
    employer_match = _signature(parsed.ops, ("employer",)) == _signature(
        truth_ops, ("employer",)
    ) and parsed.query == truth.get("query")
    full_ops_with_date = _signature(parsed.ops, full_op_fields) == _signature(truth_ops, full_op_fields)
    intent_match = parsed.intent == truth["intent"]
    complete_parse_match = intent_match and parsed.ops == truth_ops and parsed.query == truth.get("query")
    clarification_flagged = bool(parsed.flags or parsed.missing or parsed.intent == "UNKNOWN")
    unflagged_mismatch = (not complete_parse_match) and (not clarification_flagged)

    return {
        "intent_match": intent_match,
        "exact_amounts": exact_amounts,
        "employer_match": employer_match,
        "full_ops_with_date": full_ops_with_date,
        "complete_parse_match": complete_parse_match,
        "clarification_flagged": clarification_flagged,
        "unflagged_mismatch": unflagged_mismatch,
        "parsed_intent": parsed.intent,
        "parsed_ops": parsed.ops,
        "parsed_query": parsed.query,
        "parsed_missing": parsed.missing,
        "parsed_flags": parsed.flags,
    }


def _aggregate_model_slice(
    pair_rows: list[dict[str, Any]],
    model: str,
) -> dict[str, Any]:
    planned_n = len(pair_rows)
    leg_rows = [row["models"].get(model, {"status": "not_run"}) for row in pair_rows]
    success_legs = [leg for leg in leg_rows if leg.get("status") == "ok"]
    success_n = len(success_legs)

    status_counts = {
        "ok": success_n,
        "missing_cache": sum(1 for leg in leg_rows if leg.get("status") == "missing_cache"),
        "missing_variant": sum(1 for leg in leg_rows if leg.get("status") == "missing_variant"),
        "provider_error": sum(1 for leg in leg_rows if leg.get("status") == "provider_error"),
        "stt_model_mismatch": sum(1 for leg in leg_rows if leg.get("status") == "stt_model_mismatch"),
        "not_run": sum(1 for leg in leg_rows if leg.get("status") == "not_run"),
        "unknown_response_model": sum(
            1 for leg in success_legs if leg.get("model_provenance") == "unknown_response_model"
        ),
        "verified_match": sum(1 for leg in success_legs if leg.get("model_provenance") == "verified_match"),
        "mock_unverified": sum(1 for leg in success_legs if leg.get("model_provenance") == "mock_unverified"),
    }

    planned_rates: dict[str, float | None] = {}
    conditional_rates: dict[str, float | None] = {}
    counts: dict[str, int] = {}

    for key in (*METRIC_KEYS, "complete_parse_match"):
        true_count = sum(1 for leg in success_legs if leg.get("metrics", {}).get(key) is True)
        counts[key] = true_count
        planned_rates[key] = round(100.0 * true_count / planned_n, 2) if planned_n > 0 else None
        conditional_rates[key] = round(100.0 * true_count / success_n, 2) if success_n > 0 else None

    return {
        "planned_n": planned_n,
        "success_n": success_n,
        "status_counts": status_counts,
        "metric_counts": counts,
        "planned_rates_pct": planned_rates,
        "conditional_on_success_rates_pct": conditional_rates,
    }


def _paired_live_latency(pair_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Compare latency strictly on equivalent pairs where BOTH models succeeded with non-mock timing.
    Mock timings are always excluded.
    """
    equivalent_pairs = []
    for row in pair_rows:
        leg_25 = row["models"].get(DEFAULT_STT_MODEL, {})
        leg_30 = row["models"].get(EXPERIMENTAL_STT_MODEL, {})
        if (
            leg_25.get("status") == "ok"
            and leg_30.get("status") == "ok"
            and leg_25.get("stt_ms") is not None
            and leg_30.get("stt_ms") is not None
            and not leg_25.get("mock", True)
            and not leg_30.get("mock", True)
        ):
            equivalent_pairs.append((leg_25, leg_30))

    n_pairs = len(equivalent_pairs)
    if n_pairs == 0:
        return {
            "equivalent_live_pairs_n": 0,
            "provenance": "excluded_mock_or_no_complete_live_pairs",
            DEFAULT_STT_MODEL: {"p50_ms": None, "p95_ms": None},
            EXPERIMENTAL_STT_MODEL: {"p50_ms": None, "p95_ms": None},
        }

    times_25 = [p[0]["stt_ms"] for p in equivalent_pairs]
    times_30 = [p[1]["stt_ms"] for p in equivalent_pairs]
    origins = sorted(
        {p[0].get("timing_origin", "unknown") for p in equivalent_pairs}
        | {p[1].get("timing_origin", "unknown") for p in equivalent_pairs}
    )
    return {
        "equivalent_live_pairs_n": n_pairs,
        "provenance": ",".join(origins),
        DEFAULT_STT_MODEL: {
            "p50_ms": percentile(times_25, 0.5),
            "p95_ms": percentile(times_25, 0.95),
        },
        EXPERIMENTAL_STT_MODEL: {
            "p50_ms": percentile(times_30, 0.5),
            "p95_ms": percentile(times_30, 0.95),
        },
    }


def summarize_paired_comparison(pair_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Pure summary over all planned utterance-variant pairs and slices."""
    expected_pairs = len(pair_rows)
    complete_pairs = sum(
        1
        for r in pair_rows
        if r["models"].get(DEFAULT_STT_MODEL, {}).get("status") == "ok"
        and r["models"].get(EXPERIMENTAL_STT_MODEL, {}).get("status") == "ok"
    )

    overall = {
        "expected_pairs": expected_pairs,
        "complete_pairs": complete_pairs,
        "incomplete_pairs": expected_pairs - complete_pairs,
        "models": {model: _aggregate_model_slice(pair_rows, model) for model in COMPARE_MODELS},
        "paired_latency": _paired_live_latency(pair_rows),
    }

    by_variant: dict[str, Any] = {}
    for variant in sorted({r["variant"] for r in pair_rows}):
        sub = [r for r in pair_rows if r["variant"] == variant]
        by_variant[variant] = {
            "expected_pairs": len(sub),
            "complete_pairs": sum(
                1
                for r in sub
                if r["models"].get(DEFAULT_STT_MODEL, {}).get("status") == "ok"
                and r["models"].get(EXPERIMENTAL_STT_MODEL, {}).get("status") == "ok"
            ),
            "models": {m: _aggregate_model_slice(sub, m) for m in COMPARE_MODELS},
            "paired_latency": _paired_live_latency(sub),
        }

    def slice_by_optional_field(field: str) -> dict[str, Any]:
        values = sorted({r[field] for r in pair_rows if r.get(field)})
        out: dict[str, Any] = {}
        for val in values:
            sub = [r for r in pair_rows if r.get(field) == val]
            out[val] = {
                "expected_pairs": len(sub),
                "complete_pairs": sum(
                    1
                    for r in sub
                    if r["models"].get(DEFAULT_STT_MODEL, {}).get("status") == "ok"
                    and r["models"].get(EXPERIMENTAL_STT_MODEL, {}).get("status") == "ok"
                ),
                "models": {m: _aggregate_model_slice(sub, m) for m in COMPARE_MODELS},
            }
        return out

    return {
        "overall": overall,
        "by_variant": by_variant,
        "by_speech_type": slice_by_optional_field("speech_type"),
        "by_speaker_id": slice_by_optional_field("speaker_id"),
        "by_device_label": slice_by_optional_field("device_label"),
    }


def _fmt_pct(val: float | None) -> str:
    return f"{val:.1f}%" if val is not None else "N/A"


def format_comparison_markdown(
    summary: dict[str, Any],
    metadata: dict[str, Any],
) -> str:
    """Pure Markdown report formatter for paired Prisma v2.5 vs Prisma v3.0 evaluation."""
    overall = summary["overall"]
    lat = overall["paired_latency"]
    lines = [
        "# Paired STT Model Comparison: `prisma-v2.5` vs `prisma-v3.0`",
        "",
        f"- **Run mode**: `{metadata['run_mode']}` (cache source: `{metadata['cache_source']}`, status: `{metadata['status']}`)",  # noqa: E501 -- report text kept as a contiguous literal
        f"- **Expected pairs (planned denominator)**: {overall['expected_pairs']} | "
        f"**Complete pairs**: {overall['complete_pairs']} | "
        f"**Incomplete pairs**: {overall['incomplete_pairs']}",
        f"- **HTTP transport attempts used**: {metadata['transport_attempts_used']} "
        f"(new live clips: {metadata['live_cache_misses']}, cache hits: {metadata['cache_hits']})",
        "- **Diagnostic scope**: Parse equality against truth labels only. Production warning gates (G3/G6) "
        "and spoken worker confirmation were NOT executed. Do not infer statistical significance from small corpora "  # noqa: E501 -- report text kept as a contiguous literal
        "or automatically change `STT_MODEL` defaults.",
        "- **Timing scope**: Live STT latency wraps the HTTP POST request (including upload transfer, retries and waits). "  # noqa: E501 -- report text kept as a contiguous literal
        "Cached timings are historical; mock timings are excluded.",
        "",
        "## 1. Execution & Provenance Breakdown (All Planned Clips)",
        "",
        "| Model | Planned N | Success N | Missing Cache | Missing Variant | Provider Error | Model Mismatch | Unknown Identity | Verified Match |",  # noqa: E501 -- report text kept as a contiguous literal
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model in COMPARE_MODELS:
        m_sum = overall["models"][model]
        sc = m_sum["status_counts"]
        lines.append(
            f"| `{model}` | {m_sum['planned_n']} | {m_sum['success_n']} | "
            f"{sc['missing_cache']} | {sc['missing_variant']} | {sc['provider_error']} | "
            f"{sc['stt_model_mismatch']} | {sc['unknown_response_model']} | {sc['verified_match']} |"
        )

    lines += [
        "",
        "## 2. Overall Accuracy — Planned Denominator vs Conditional-on-Success",
        "",
        "| Model | Basis (Denominator) | N | Exact Amounts % | Employer % | Full Op+Date % | Intent % | Clarify % | Unflagged Mismatch % |",  # noqa: E501 -- report text kept as a contiguous literal
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model in COMPARE_MODELS:
        m_sum = overall["models"][model]
        p_rates = m_sum["planned_rates_pct"]
        c_rates = m_sum["conditional_on_success_rates_pct"]
        lines.append(
            f"| `{model}` | **Planned (all clips)** | {m_sum['planned_n']} | "
            f"{_fmt_pct(p_rates['exact_amounts'])} | {_fmt_pct(p_rates['employer_match'])} | "
            f"{_fmt_pct(p_rates['full_ops_with_date'])} | {_fmt_pct(p_rates['intent_match'])} | "
            f"{_fmt_pct(p_rates['clarification_flagged'])} | {_fmt_pct(p_rates['unflagged_mismatch'])} |"
        )
        lines.append(
            f"| `{model}` | Conditional on success | {m_sum['success_n']} | "
            f"{_fmt_pct(c_rates['exact_amounts'])} | {_fmt_pct(c_rates['employer_match'])} | "
            f"{_fmt_pct(c_rates['full_ops_with_date'])} | {_fmt_pct(c_rates['intent_match'])} | "
            f"{_fmt_pct(c_rates['clarification_flagged'])} | {_fmt_pct(c_rates['unflagged_mismatch'])} |"
        )

    lines += [
        "",
        "## 3. Variant Breakdown (Planned / Conditional-on-Success)",
        "",
        "| Variant | Model | Planned / Success N | Exact Amounts (Plan / Cond) | Employer (Plan / Cond) | Full Op+Date (Plan / Cond) | Unflagged Mismatch (Plan / Cond) |",  # noqa: E501 -- report text kept as a contiguous literal
        "|---|---|---:|---|---|---|---|",
    ]
    for variant, v_data in summary["by_variant"].items():
        for model in COMPARE_MODELS:
            m_sum = v_data["models"][model]
            p_r = m_sum["planned_rates_pct"]
            c_r = m_sum["conditional_on_success_rates_pct"]
            lines.append(
                f"| `{variant}` | `{model}` | {m_sum['planned_n']} / {m_sum['success_n']} | "
                f"{_fmt_pct(p_r['exact_amounts'])} / {_fmt_pct(c_r['exact_amounts'])} | "
                f"{_fmt_pct(p_r['employer_match'])} / {_fmt_pct(c_r['employer_match'])} | "
                f"{_fmt_pct(p_r['full_ops_with_date'])} / {_fmt_pct(c_r['full_ops_with_date'])} | "
                f"{_fmt_pct(p_r['unflagged_mismatch'])} / {_fmt_pct(c_r['unflagged_mismatch'])} |"
            )

    lines += [
        "",
        "## 4. Equivalent Successful Live Pair Latency",
        "",
        f"- **Equivalent non-mock successful pairs (N)**: {lat['equivalent_live_pairs_n']} (provenance: `{lat['provenance']}`)",  # noqa: E501 -- report text kept as a contiguous literal
        f"- **`prisma-v2.5` p50 / p95 ms**: {lat[DEFAULT_STT_MODEL]['p50_ms']} / {lat[DEFAULT_STT_MODEL]['p95_ms']}",  # noqa: E501 -- report text kept as a contiguous literal
        f"- **`prisma-v3.0` p50 / p95 ms**: {lat[EXPERIMENTAL_STT_MODEL]['p50_ms']} / {lat[EXPERIMENTAL_STT_MODEL]['p95_ms']}",  # noqa: E501 -- report text kept as a contiguous literal
    ]

    if summary["by_speech_type"] or summary["by_speaker_id"] or summary["by_device_label"]:
        lines += ["", "## 5. Anonymous Corpus Metadata Slices (Planned %)", ""]
        for slice_title, slice_map in (
            ("speech_type", summary["by_speech_type"]),
            ("speaker_id", summary["by_speaker_id"]),
            ("device_label", summary["by_device_label"]),
        ):
            for label_val, s_data in slice_map.items():
                for model in COMPARE_MODELS:
                    m_sum = s_data["models"][model]
                    p_r = m_sum["planned_rates_pct"]
                    lines.append(
                        f"- `{slice_title}={label_val}` | `{model}` (N={m_sum['planned_n']}, ok={m_sum['success_n']}): "  # noqa: E501 -- report text kept as a contiguous literal
                        f"Amounts {_fmt_pct(p_r['exact_amounts'])}, Employer {_fmt_pct(p_r['employer_match'])}, "  # noqa: E501 -- report text kept as a contiguous literal
                        f"Full Op+Date {_fmt_pct(p_r['full_ops_with_date'])}"
                    )

    return "\n".join(lines) + "\n"
