"""Strict economic-operation validation, independent of speech interpretation."""

import math
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

MAX_SQLITE_INTEGER = 2**63 - 1


@dataclass(frozen=True)
class ValidatedOperation:
    kind: str
    employer: str
    work_date: str
    days: float | None
    rate_inr: int | None
    amount_inr: int

    def pending_dict(self) -> dict:
        result = dict(kind=self.kind, employer=self.employer, date=self.work_date)
        if self.kind == "WORK":
            result.update(days=self.days, rate_inr=self.rate_inr)
        else:
            result["amount_inr"] = self.amount_inr
        return result


def positive_rupees(value) -> int:
    # bool is an int subclass; never coerce it, floats or numeric strings.
    if type(value) is not int or not 1 <= value <= MAX_SQLITE_INTEGER:
        raise ValueError("invalid_integer_rupees")
    return value


def validate_operations(ops, *, today: date) -> list[ValidatedOperation]:
    if type(ops) is not list or not ops:
        raise ValueError("nonempty_operations_required")
    return [validate_operation(op, today=today) for op in ops]


def validate_operation(op, *, today: date) -> ValidatedOperation:
    if (
        type(op) is not dict
        or type(op.get("kind")) is not str
        or op["kind"] not in {"WORK", "PAYMENT", "ADVANCE"}
    ):
        raise ValueError("invalid_operation")
    work = op["kind"] == "WORK"
    expected = {"kind", "employer", "date"} | ({"days", "rate_inr"} if work else {"amount_inr"})
    if set(op) != expected:
        raise ValueError("invalid_operation_fields")
    employer = op["employer"]
    if type(employer) is not str or not employer.strip():
        raise ValueError("invalid_employer")
    raw_date = op["date"]
    if type(raw_date) is not str:
        raise ValueError("invalid_work_date")
    try:
        work_date = date.fromisoformat(raw_date)
    except ValueError:
        raise ValueError("invalid_work_date") from None
    if raw_date != work_date.isoformat() or not 0 <= (today - work_date).days <= 31:
        raise ValueError("invalid_work_date")
    if work:
        raw_days = op["days"]
        if type(raw_days) not in {int, float}:
            raise ValueError("invalid_days")
        try:
            days = float(raw_days)
        except (OverflowError, ValueError):
            raise ValueError("invalid_days") from None
        if not math.isfinite(days) or days <= 0:
            raise ValueError("invalid_days")
        if Decimal(str(days)) != Decimal(str(raw_days)):
            raise ValueError("unrepresentable_days")
        half_days = Decimal(str(raw_days)) * 2
        if half_days != half_days.to_integral_value():
            raise ValueError("invalid_days")
        rate = positive_rupees(op["rate_inr"])
        # Independent of binary floating point: round half a rupee upward.
        amount = (int(half_days) * rate + 1) // 2
        positive_rupees(amount)
        return ValidatedOperation("WORK", employer, raw_date, days, rate, amount)
    return ValidatedOperation(op["kind"], employer, raw_date, None, None, positive_rupees(op["amount_inr"]))
