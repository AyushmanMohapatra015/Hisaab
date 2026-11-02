"""No-call preflight for the owner's explicitly capped local live demo."""

import json
import os
import sqlite3
import subprocess
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
PREVIOUSLY_USED = 6
AUTHORIZED_ADDITIONAL = 20
TOTAL_CAP = PREVIOUSLY_USED + AUTHORIZED_ADDITIONAL


def check() -> dict:
    usage = ROOT / "data" / "live-check" / "usage.db"
    if usage.is_symlink() or not usage.is_file():
        raise ValueError("Existing live usage.db is required; do not create or reset it")
    with sqlite3.connect(usage.resolve().as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Existing usage.db failed integrity check")
        row = db.execute("SELECT calls FROM usage WHERE id=1").fetchone()
    used = row[0] if row else None
    if type(used) is not int or not PREVIOUSLY_USED <= used < TOTAL_CAP:
        raise ValueError("Existing cumulative attempt count is missing or outside approved range")

    env_file = ROOT / ".env"
    if not env_file.is_file() or env_file.is_symlink():
        raise ValueError("A private regular .env with GNANI_API_KEY is required")
    key = os.environ.get("GNANI_API_KEY") or dotenv_values(env_file).get("GNANI_API_KEY")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("GNANI_API_KEY is missing; keep its value private")

    command = [
        "docker", "compose", "-f", "docker-compose.thursday-live.yml",
        "config", "--format", "json",
    ]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError("Docker Compose configuration could not be validated")
    try:
        service = json.loads(result.stdout)["services"]["hisaab"]
        env = service["environment"]
        ports = service["ports"]
        volumes = service["volumes"]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Docker Compose configuration is incomplete") from error
    required = {
        "GNANI_MOCK": "0",
        "CREDIT_CALL_BUDGET": str(TOTAL_CAP),
        "CONFIRM_BY_VOICE": "0",
        "STT_DUAL_PASS": "0",
        "LLM_PROVIDER": "none",
        "DATA_DIR": "/data",
        "DB_URL": "sqlite:////data/demo-thursday-20261105.db",
    }
    if any(str(env.get(name)) != value for name, value in required.items()):
        raise ValueError("Live demo safety configuration does not match the approved cap")
    if not any(p.get("published") == "8030" and p.get("host_ip") == "127.0.0.1" for p in ports):
        raise ValueError("Live demo must remain bound to localhost port 8030")
    expected_source = (ROOT / "data" / "live-check").resolve()
    if not any(
        v.get("type") == "bind"
        and v.get("target") == "/data"
        and Path(v.get("source", "")).resolve() == expected_source
        for v in volumes
    ):
        raise ValueError("Existing live usage data must be mounted at /data")
    if service.get("restart") != "no":
        raise ValueError("Live demo must not auto-restart")
    return {
        "preflight": "PASS_NO_PROVIDER_CALLS",
        "prior_cumulative_attempts": used,
        "new_attempts_authorized": AUTHORIZED_ADDITIONAL,
        "cumulative_cap": TOTAL_CAP,
        "attempts_left_under_cap": TOTAL_CAP - used,
        "url": "http://127.0.0.1:8030/app/",
        "separate_demo_ledger": True,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(check(), indent=2))
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(json.dumps({"preflight": "STOP", "reason": str(exc)}))
        raise SystemExit(1) from None
