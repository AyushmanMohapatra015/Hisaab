"""Deployment must not accidentally spend credits or use ephemeral data."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "render_practice", Path(__file__).resolve().parents[2] / "scripts/run_render_practice.py"
)
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def environment():
    return dict(
        GNANI_MOCK="1",
        CREDIT_CALL_BUDGET="0",
        CONFIRM_BY_VOICE="0",
        DATA_DIR="/data/practice",
        DB_URL="sqlite:////data/practice/hisaab.db",
        DEMO_ACCESS_CODE="synthetic-test-access-code",
    )


def test_command_is_single_worker_and_never_contains_access_secret():
    env = environment()
    cmd = launcher.command(env)
    assert cmd[cmd.index("--workers") + 1] == "1"
    assert cmd[cmd.index("--port") + 1] == "8000"
    assert env["DEMO_ACCESS_CODE"] not in " ".join(cmd)


@pytest.mark.parametrize(
    "key,value",
    [
        ("GNANI_MOCK", "0"),
        ("CREDIT_CALL_BUDGET", "4"),
        ("CONFIRM_BY_VOICE", "1"),
        ("DATA_DIR", "/tmp/data"),
        ("DB_URL", "sqlite:///temporary.db"),
        ("DEMO_ACCESS_CODE", ""),
        ("DEMO_ACCESS_CODE", "short"),
    ],
)
def test_unsafe_deployment_fails_before_start(key, value):
    env = environment()
    env[key] = value
    with pytest.raises(ValueError):
        launcher.command(env)
