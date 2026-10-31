"""Run the local review app with an optional local FFmpeg binary; always mock, never live."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8018)
    parser.add_argument(
        "--check", action="store_true", help="Check the local runtime without starting a server"
    )
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    env = os.environ.copy()
    local_bin = ROOT / "data" / "runtime" / "bin"
    env["PATH"] = str(local_bin) + os.pathsep + env.get("PATH", "")
    env.update(
        GNANI_MOCK="1",
        CREDIT_CALL_BUDGET="0",
        DEMO_ACCESS_CODE="",
        DATA_DIR="./data/landing-local-preview",
        DB_URL="sqlite:///./data/landing-local-preview/app.db",
    )
    executable = shutil.which("ffmpeg", path=env["PATH"])
    print(
        json.dumps(
            {
                "mock": True,
                "live_attempt_budget": 0,
                "ffmpeg_available": bool(executable),
                "url": f"http://127.0.0.1:{args.port}/",
            }
        ),
        flush=True,
    )
    if args.check:
        return 0 if executable else 1
    # Fixed host and forced mock budget cannot be overridden by CLI flags.
    return subprocess.call(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.port),
            "--no-access-log",
        ],
        cwd=ROOT,
        env=env,
    )


if __name__ == "__main__":
    raise SystemExit(main())
