"""Fail-closed Render practice launcher. Never enables live speech."""

import os
import sys
import tempfile
from pathlib import Path


def command(environment):
    required = {
        "GNANI_MOCK": "1",
        "CREDIT_CALL_BUDGET": "0",
        "CONFIRM_BY_VOICE": "0",
        "DATA_DIR": "/data/practice",
        "DB_URL": "sqlite:////data/practice/hisaab.db",
    }
    for key, value in required.items():
        if environment.get(key) != value:
            raise ValueError(f"Practice deployment requires {key}={value}")
    if len(environment.get("DEMO_ACCESS_CODE", "").strip()) < 16:
        raise ValueError("Set a private DEMO_ACCESS_CODE of at least 16 characters")
    return [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
        "--workers",
        "1",
        "--no-access-log",
    ]


def main():
    args = command(os.environ)
    data = Path(os.environ["DATA_DIR"])
    data.mkdir(parents=True, exist_ok=True)
    # Mounted disk ownership can differ from the image's build-time ownership.
    # Fail clearly rather than falling back to ephemeral storage.
    with tempfile.TemporaryFile(dir=data):
        pass
    print("Starting protected practice service; live attempt budget=0", flush=True)
    os.execv(args[0], args)


if __name__ == "__main__":
    raise SystemExit(main())
