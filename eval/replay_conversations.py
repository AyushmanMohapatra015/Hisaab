"""Run offline synthetic conversations through Hisaab's real API."""

import argparse
import asyncio
from pathlib import Path

from app.evaluation.conversations import load_scenarios, run_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=Path("eval/conversations"))
    parser.add_argument("--out", type=Path, default=Path("data/conversation_report.md"))
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        print(f"Validated {len(load_scenarios(args.scenarios))} scenarios")
        return 0
    report = asyncio.run(run_suite(args.scenarios, args.out))
    return int(any(s["status"] != "passed" for s in report["scenarios"]))


if __name__ == "__main__":
    raise SystemExit(main())
