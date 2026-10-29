"""Validate actual environment settings before numeric coercion."""

import pytest

from app.config import Settings

INTEGER_FIELDS = (
    "plausibility_min_rate_inr",
    "plausibility_max_rate_inr",
    "plausibility_max_payment_inr",
    "duplicate_window_seconds",
)
DAY_FIELDS = ("plausibility_min_days", "plausibility_max_days")


@pytest.mark.parametrize("field", INTEGER_FIELDS + DAY_FIELDS)
@pytest.mark.parametrize("value", [True, False, "true", "false", "NaN", "Infinity"])
def test_invalid_gate_settings_fail_before_coercion(field, value):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **{field: value})


@pytest.mark.parametrize("field", INTEGER_FIELDS)
@pytest.mark.parametrize("value", [1.0, 1.5, "1.5", "1e3"])
def test_integer_bounds_reject_float_and_fractional_spellings(field, value):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **{field: value})


@pytest.mark.parametrize(
    "kwargs",
    [
        {"plausibility_min_rate_inr": 3001},
        {"plausibility_min_days": 32},
        {"plausibility_max_days": 1.25},
        {"duplicate_window_seconds": 0},
        {"plausibility_max_payment_inr": 2**63},
    ],
)
def test_inconsistent_or_unrepresentable_policy_fails_at_startup(kwargs):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **kwargs)


def test_numeric_environment_strings_construct_exact_policy(monkeypatch):
    monkeypatch.setenv("PLAUSIBILITY_MIN_RATE_INR", "150")
    monkeypatch.setenv("PLAUSIBILITY_MAX_RATE_INR", "2500")
    monkeypatch.setenv("PLAUSIBILITY_MIN_DAYS", "0.5")
    monkeypatch.setenv("PLAUSIBILITY_MAX_DAYS", "30.5")
    monkeypatch.setenv("PLAUSIBILITY_MAX_PAYMENT_INR", "90000")
    monkeypatch.setenv("DUPLICATE_WINDOW_SECONDS", "300")
    settings = Settings(_env_file=None)
    assert settings.gate_policy().to_dict() == dict(
        min_rate_inr=150,
        max_rate_inr=2500,
        min_days=0.5,
        max_days=30.5,
        max_payment_inr=90000,
        duplicate_window_seconds=300,
    )
