import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import run_local_mock  # noqa: E402


def test_inherited_live_settings_cannot_enable_provider_calls(monkeypatch, capsys):
    monkeypatch.setenv("GNANI_MOCK", "0")
    monkeypatch.setenv("CREDIT_CALL_BUDGET", "999")
    monkeypatch.setenv("DATA_DIR", "do-not-use-production")
    monkeypatch.setattr(sys, "argv", ["run_local_mock.py", "--port", "8020"])
    captured = {}

    def launch(command, *, cwd, env):
        captured.update(command=command, cwd=cwd, env=env)
        return 0

    monkeypatch.setattr(run_local_mock.subprocess, "call", launch)
    assert run_local_mock.main() == 0
    assert captured["env"]["GNANI_MOCK"] == "1"
    assert captured["env"]["CREDIT_CALL_BUDGET"] == "0"
    assert captured["env"]["DATA_DIR"] == "./data/landing-local-preview"
    assert "127.0.0.1" in captured["command"]
    assert json.loads(capsys.readouterr().out)["live_attempt_budget"] == 0


def test_check_never_launches_server(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["run_local_mock.py", "--check"])
    monkeypatch.setattr(run_local_mock.shutil, "which", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        run_local_mock.subprocess, "call", lambda *args, **kwargs: pytest.fail("launched server")
    )
    assert run_local_mock.main() == 1
    assert json.loads(capsys.readouterr().out)["ffmpeg_available"] is False
