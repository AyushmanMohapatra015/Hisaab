"""Run local deployment checks without creating resources or making speech calls."""

import subprocess
import sys
from datetime import datetime
from pathlib import Path
from shutil import which


def main():
    root = Path(__file__).resolve().parents[1]
    npm = which("npm.cmd") or which("npm")
    if npm is None:
        print("Install Node.js and npm, then retry.")
        return 1
    temporary = root / "data" / ("pytest-deploy-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    checks = [
        (
            "Backend tests",
            [sys.executable, "-m", "pytest", "backend/tests", "-q", f"--basetemp={temporary}"],
            root,
        ),
        ("Python lint", [sys.executable, "-m", "ruff", "check", "backend", "scripts", "eval"], root),
        ("Offline smoke test", [sys.executable, "scripts/smoke_test.py"], root),
        ("Frontend build", [npm, "run", "build"], root / "frontend"),
    ]
    for title, command, directory in checks:
        print(f"\n{title}", flush=True)
        result = subprocess.run(command, cwd=directory, check=False)
        if result.returncode:
            print(f"\nSTOP: {title} failed. Resolve it before deploying.")
            return result.returncode
    print("\nLocal checks passed. Hosting has not been created.")
    print("Next: docs/DEPLOYMENT_QUICKSTART.md")
    print("Phone acceptance, cloud persistence, media rights and billing still need review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
