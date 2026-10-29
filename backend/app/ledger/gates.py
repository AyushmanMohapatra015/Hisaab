"""Pure configurable G3 plausibility/overpayment and G6 duplicate policy evaluation."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.nlu.grounding import source_time
from app.nlu.normalize import normalize

from .validation import MAX_SQLITE_INTEGER, ValidatedOperation


def _strict_positive_int(value: object, name: str) -> int:
    if type(value) is not int or not 1 <= value <= MAX_SQLITE_INTEGER:
        raise ValueError(f"invalid_{name}")
    return value


def _strict_half_days(value: object, name: str) -> float:
    if type(value) not in {int, float}:
        raise ValueError(f"invalid_{name}")
    try:
        days = float(value)
        dec = Decimal(str(value))
    except Exception as exc:
        raise ValueError(f"invalid_{name}") from exc
    if not dec.is_finite() or days < 0.5 or Decimal(str(days)) != dec:
        raise ValueError(f"invalid_{name}")
    half_days = dec * 2
    if half_days != half_days.to_integral_value():
        raise ValueError(f"invalid_{name}")
    return days


@dataclass(frozen=True)
class GatePolicy:
    min_rate_inr: int = 100
    max_rate_inr: int = 3000
    min_days: float = 0.5
    max_days: float = 31.0
    max_payment_inr: int = 100000
    duplicate_window_seconds: int = 600

    def __post_init__(self):
        min_rate = _strict_positive_int(self.min_rate_inr, "min_rate_inr")
        max_rate = _strict_positive_int(self.max_rate_inr, "max_rate_inr")
        if min_rate > max_rate:
            raise ValueError("invalid_rate_bounds")
        min_d = _strict_half_days(self.min_days, "min_days")
        max_d = _strict_half_days(self.max_days, "max_days")
        if min_d > max_d:
            raise ValueError("invalid_days_bounds")
        _strict_positive_int(self.max_payment_inr, "max_payment_inr")
        _strict_positive_int(self.duplicate_window_seconds, "duplicate_window_seconds")
        object.__setattr__(self, "min_days", min_d)
        object.__setattr__(self, "max_days", max_d)

    def to_dict(self) -> dict[str, int | float]:
        return dict(
            min_rate_inr=self.min_rate_inr,
            max_rate_inr=self.max_rate_inr,
            min_days=self.min_days,
            max_days=self.max_days,
            max_payment_inr=self.max_payment_inr,
            duplicate_window_seconds=self.duplicate_window_seconds,
        )


@dataclass(frozen=True)
class GateEvaluation:
    plausibility_reasons: tuple[dict[str, Any], ...] = ()
    duplicate_reasons: tuple[dict[str, Any], ...] = ()

    @property
    def needs_plausibility(self) -> bool:
        return bool(self.plausibility_reasons)

    @property
    def needs_duplicate(self) -> bool:
        return bool(self.duplicate_reasons)


def evaluate_gates(
    ops: Sequence[ValidatedOperation],
    *,
    policy: GatePolicy,
    employer_id: str | None = None,
    employer_ids_by_norm: Mapping[str, str | None] | None = None,
    employer_balances: Mapping[str, int],
    active_entries: Sequence[Mapping[str, Any]],
    current_time: datetime,
) -> GateEvaluation:
    """
    Evaluate G3 plausibility (rate, duration, payment ceiling, per-employer overpayment)
    and G6 duplicate protection (active history within window + intra-batch identical ops).
    Pure function: never queries or mutates the database.
    """
    if not isinstance(policy, GatePolicy):
        raise ValueError("invalid_gate_policy")
    current_ist = source_time(current_time.isoformat()) if isinstance(current_time, datetime) else None
    if current_ist is None:
        raise ValueError("invalid_current_time")

    grouped_employers: list[tuple[str, str]] = []
    seen_norms: set[str] = set()
    for op in ops:
        norm_emp = normalize(op.employer)
        if norm_emp not in seen_norms:
            seen_norms.add(norm_emp)
            grouped_employers.append((norm_emp, op.employer))

    if employer_id is not None and len(grouped_employers) > 1:
        raise ValueError("mixed_employers_with_single_id")

    def resolve_id_for_norm(norm_emp: str) -> str | None:
        if employer_ids_by_norm is not None and norm_emp in employer_ids_by_norm:
            return employer_ids_by_norm[norm_emp]
        if len(grouped_employers) == 1:
            return employer_id
        return None

    plausibility: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []

    # 1. Per-operation G3 rate, duration, and single-receipt amount checks in operation order.
    for index, op in enumerate(ops):
        if op.kind == "WORK":
            if op.rate_inr is not None and not (policy.min_rate_inr <= op.rate_inr <= policy.max_rate_inr):
                plausibility.append(
                    dict(
                        code="rate_out_of_bounds",
                        op_index=index,
                        employer=op.employer,
                        rate_inr=op.rate_inr,
                    )
                )
            if op.days is not None and not (policy.min_days <= op.days <= policy.max_days):
                plausibility.append(
                    dict(
                        code="days_out_of_bounds",
                        op_index=index,
                        employer=op.employer,
                        days=op.days,
                    )
                )
        else:
            if op.amount_inr > policy.max_payment_inr:
                plausibility.append(
                    dict(
                        code="payment_exceeds_limit",
                        op_index=index,
                        kind=op.kind,
                        employer=op.employer,
                        amount_inr=op.amount_inr,
                    )
                )

    # 2. Per-employer aggregate G3 overpayment check (never clamping zero or negative balances).
    for norm_emp, display_emp in grouped_employers:
        emp_ops = [op for op in ops if normalize(op.employer) == norm_emp]
        emp_id = resolve_id_for_norm(norm_emp)
        batch_earnings = sum(op.amount_inr for op in emp_ops if op.kind == "WORK")
        batch_receipts = sum(op.amount_inr for op in emp_ops if op.kind in {"PAYMENT", "ADVANCE"})
        if batch_receipts > 0:
            if emp_id is not None and emp_id in employer_balances:
                opening_balance = int(employer_balances[emp_id])
            elif norm_emp in employer_balances:
                opening_balance = int(employer_balances[norm_emp])
            elif display_emp in employer_balances:
                opening_balance = int(employer_balances[display_emp])
            else:
                opening_balance = 0
            available_balance = opening_balance + batch_earnings
            if batch_receipts > available_balance:
                plausibility.append(
                    dict(
                        code="overpayment",
                        employer_id=emp_id,
                        employer=display_emp,
                        opening_balance_inr=opening_balance,
                        batch_earnings_inr=batch_earnings,
                        available_balance_inr=available_balance,
                        receipts_inr=batch_receipts,
                    )
                )

    # 3. G6 duplicate check against active confirmed history within [0, duplicate_window_seconds].
    for index, op in enumerate(ops):
        op_emp_id = resolve_id_for_norm(normalize(op.employer))
        if op_emp_id is None:
            continue
        matched_ids: list[str] = []
        for entry in active_entries:
            if (
                entry.get("employer_id") != op_emp_id
                or entry.get("work_date") != op.work_date
                or entry.get("amount_inr") != op.amount_inr
            ):
                continue
            created_raw = entry.get("created_at")
            if not isinstance(created_raw, str):
                continue
            age_seconds = (current_ist - source_time(created_raw)).total_seconds()
            if 0.0 <= age_seconds <= float(policy.duplicate_window_seconds):
                entry_id = entry.get("id")
                if isinstance(entry_id, str) and entry_id:
                    matched_ids.append(entry_id)
        if matched_ids:
            duplicates.append(
                dict(
                    code="historical_duplicate",
                    op_index=index,
                    employer_id=op_emp_id,
                    work_date=op.work_date,
                    amount_inr=op.amount_inr,
                    matched_entry_ids=sorted(set(matched_ids)),
                )
            )

    # 4. G6 intra-batch duplicate check for repeated identical operations in the same proposal.
    seen_ops: dict[tuple[str, str, str, int], int] = {}
    for index, op in enumerate(ops):
        key = (normalize(op.employer), op.kind, op.work_date, op.amount_inr)
        if key in seen_ops:
            duplicates.append(
                dict(
                    code="batch_duplicate",
                    first_op_index=seen_ops[key],
                    op_index=index,
                    kind=op.kind,
                    work_date=op.work_date,
                    amount_inr=op.amount_inr,
                )
            )
        else:
            seen_ops[key] = index

    return GateEvaluation(
        plausibility_reasons=tuple(plausibility),
        duplicate_reasons=tuple(duplicates),
    )
