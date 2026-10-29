"""Financial warning boundaries, independent of confirmation-stage wiring."""

from datetime import UTC, date, datetime, timedelta

import pytest

from app.ledger.gates import GatePolicy, evaluate_gates
from app.ledger.validation import validate_operation

NOW = datetime(2026, 10, 29, 12, tzinfo=UTC)


def operation(kind="PAYMENT", employer="alpha", amount=100, **fields):
    raw = dict(kind=kind, employer=employer, date="2026-10-29")
    raw.update(fields if kind == "WORK" else dict(amount_inr=amount))
    return validate_operation(raw, today=date(2026, 10, 29))


def evaluate(ops, **kwargs):
    defaults = dict(policy=GatePolicy(), employer_balances={}, active_entries=[], current_time=NOW)
    defaults.update(kwargs)
    return evaluate_gates(ops, **defaults)


@pytest.mark.parametrize("field", list(GatePolicy.__dataclass_fields__))
def test_boolean_policy_is_rejected(field):
    with pytest.raises(ValueError):
        GatePolicy(**{field: True})


@pytest.mark.parametrize("rate,warning", [(99, True), (100, False), (3000, False), (3001, True)])
def test_inclusive_rate_bounds(rate, warning):
    result = evaluate([operation("WORK", days=1, rate_inr=rate)])
    assert result.needs_plausibility is warning


def test_receipts_aggregate_with_rounded_earnings_and_negative_opening():
    ops = [operation("WORK", days=0.5, rate_inr=101), operation(amount=50), operation("ADVANCE", amount=2)]
    result = evaluate(ops, employer_id="a", employer_balances={"a": -1})
    reason = result.plausibility_reasons[0]
    assert reason["batch_earnings_inr"] == 51
    assert reason["available_balance_inr"] == 50
    assert reason["receipts_inr"] == 52


def test_employer_balance_cannot_hide_another_employers_overpayment():
    ops = [operation(employer="alpha"), operation(employer="beta")]
    with pytest.raises(ValueError, match="mixed_employers"):
        evaluate(ops, employer_id="a", employer_balances={"a": 1000})
    result = evaluate(
        ops, employer_ids_by_norm={"alpha": "a", "beta": "b"}, employer_balances={"a": 1000, "b": 0}
    )
    assert [r["employer"] for r in result.plausibility_reasons] == ["beta"]


@pytest.mark.parametrize("age,expected", [(-1, False), (0, True), (600, True), (601, False)])
def test_duplicate_window_is_inclusive_and_excludes_future(age, expected):
    entry = dict(
        id="entry",
        employer_id="a",
        work_date="2026-10-29",
        amount_inr=100,
        created_at=(NOW - timedelta(seconds=age)).isoformat(),
        kind="WORK",
    )
    result = evaluate([operation()], employer_id="a", active_entries=[entry])
    assert result.needs_duplicate is expected


def test_batch_duplicates_keep_kind_and_employer_separate():
    result = evaluate([operation(), operation("ADVANCE"), operation(employer="beta"), operation()])
    assert len(result.duplicate_reasons) == 1
    assert result.duplicate_reasons[0]["first_op_index"] == 0
    assert result.duplicate_reasons[0]["op_index"] == 3


@pytest.mark.parametrize("days", [float("inf"), float("nan"), 0.75])
def test_invalid_policy_durations(days):
    with pytest.raises(ValueError):
        GatePolicy(max_days=days)
