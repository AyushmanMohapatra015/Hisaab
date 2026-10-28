"""Create two focused one-file snapshots for the external web Agent 1."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "Agent1" / "Round2"
COMMON = [
    "AGENTS.md",
    "Hisaab Build Plan and Agent Brief.md",
    "docs/STATUS.md",
    "docs/DECISIONS.md",
    "docs/changes/number-grounding.md",
    "docs/changes/multi-recording-provenance.md",
    "docs/changes/ledger-validation.md",
    "docs/changes/balance-clarification.md",
    "docs/changes/privacy-lifecycle.md",
    "docs/changes/retry-limits.md",
    "backend/pyproject.toml",
    "ruff.toml",
    ".env.example",
    "backend/app/main.py",
    "backend/app/config.py",
    "backend/app/api/schemas.py",
    "backend/app/api/locks.py",
    "backend/app/audio/tts_retention.py",
    "backend/app/gnani/tts.py",
    "backend/app/ledger/service.py",
    "backend/app/ledger/validation.py",
    "backend/app/ledger/models.py",
    "backend/app/ledger/migrations.py",
    "backend/app/ledger/provenance.py",
    "backend/app/ledger/hashchain.py",
    "backend/app/nlu/parse.py",
    "backend/app/nlu/grounding.py",
    "backend/app/nlu/normalize.py",
    "backend/app/nlu/numbers_hi.py",
    "backend/app/nlu/templates_hi.py",
    "backend/app/nlu/words_hi.py",
    "backend/tests/test_grounding.py",
    "backend/tests/test_grounding_api.py",
    "backend/tests/test_provenance.py",
    "backend/tests/test_api.py",
    "backend/tests/test_retry_limits.py",
    "backend/tests/test_cache_lifecycle.py",
    "backend/tests/test_profile_locks.py",
    "backend/tests/test_tts_retention.py",
    "backend/tests/fixtures/stt.json",
    "frontend/src/worker/App.tsx",
    "frontend/src/api.ts",
    "frontend/src/strings.hi.ts",
]
SPECIFIC = {
    1: ["backend/tests/test_parse.py", "backend/tests/test_balance_clarification.py"],
    2: ["backend/tests/test_ledger.py", "backend/tests/test_ledger_validation.py"],
}
PART1_INTEGRATED = [
    "backend/app/nlu/employers.py",
    "backend/tests/test_employers.py",
    "backend/tests/test_employer_ledger.py",
    "backend/tests/test_employer_api.py",
    "docs/changes/employer-resolution.md",
]


def save(filename, content):
    target = DESTINATION / filename
    if target.is_symlink() or not target.resolve().is_relative_to(DESTINATION.resolve()):
        raise ValueError("Unsafe packet file")
    target.write_text(content, encoding="utf-8")
    return target


def build(part, base, part2_ready=False):
    assignment = f"docs/agents/AGENT1_ROUND2_PART{part}.md"
    integrated = [relative for relative in PART1_INTEGRATED if (ROOT / relative).is_file()]
    paths = sorted(set(COMMON + SPECIFIC[part] + integrated + [assignment]))
    manifest, blocks = [], []
    for relative in paths:
        source = ROOT / relative
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or external source: {relative}")
        if any(
            piece in {".git", ".venv", "data", "node_modules", "__pycache__"}
            for piece in source.relative_to(ROOT).parts
        ):
            raise ValueError(f"Excluded source: {relative}")
        if source.name.startswith(".env") and source.name != ".env.example":
            raise ValueError("Actual environment files are excluded")
        raw = source.read_bytes()
        content = raw.decode("utf-8").replace("\r\n", "\n")
        item = dict(path=relative, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        manifest.append(item)
        fence = "`" * max(4, max((len(match[0]) for match in re.finditer(r"`+", content)), default=0) + 1)
        blocks.append(f"## FILE: {relative}\n\n{fence}\n{content}\n{fence}\n")
    fingerprint = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    status = "READY TO SEND" if part == 1 or part2_ready else "PREVIEW: REFRESH AFTER PART 1 IS INTEGRATED"
    content = (
        f"# Hisaab Agent 1 Round 2 — Part {part}\n\n**{status}**\n\n"
        f"Git HEAD: `{base}`. Actual current files, including uncommitted changes, are supplied below. "
        f"Snapshot fingerprint: `{fingerprint}`.\n\n"
        "Only these attached contents are authoritative. Old uploads/replies are superseded. "
        "Hashes describe raw workspace files; fenced source uses normalized LF newlines. "
        "No real environment files, recordings, databases or secrets are attached.\n\n"
        + (ROOT / assignment).read_text(encoding="utf-8")
        + "\n\n## Snapshot inventory\n\n"
        + "\n".join(
            f"- `{item['path']}` — {item['bytes']} bytes — SHA256 `{item['sha256']}`" for item in manifest
        )
        + "\n\n"
        + "\n".join(blocks)
    )
    filename = (
        "PART1_UPLOAD.md" if part == 1 else ("PART2_UPLOAD.md" if part2_ready else "PART2_PREVIEW_UPLOAD.md")
    )
    target = save(filename, content)
    inventory = dict(part=part, git_head=base, status=status, fingerprint=fingerprint, files=manifest)
    save(f"PART{part}_MANIFEST.json", json.dumps(inventory, indent=2) + "\n")
    if target.read_text(encoding="utf-8").count("\n## FILE: ") != len(paths):
        raise ValueError("Upload inventory mismatch")
    for item in manifest:
        if hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Source changed while snapshot was being generated; rerun")
    print(f"{target.relative_to(ROOT)}: {len(paths)} source files, {target.stat().st_size:,} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part2-ready",
        action="store_true",
        help="Coordinator only: regenerate Part 2 after Part 1 has been integrated and verified",
    )
    args = parser.parse_args()
    if args.part2_ready:
        missing = [relative for relative in PART1_INTEGRATED if not (ROOT / relative).is_file()]
        if missing:
            raise ValueError(
                "Part 2 is not ready: Part 1 implementation/test files are missing: "
                + ", ".join(missing)
                + ". Integrate, review and test Part 1 before marking Part 2 ready."
            )
    if not DESTINATION.resolve().is_relative_to(ROOT):
        raise ValueError("Unsafe packet destination")
    DESTINATION.mkdir(parents=True, exist_ok=True)
    base = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()
    # Preserve the exact original Part 1 upload that produced the response.
    for part in (2,) if args.part2_ready else (1, 2):
        build(part, base, args.part2_ready if part == 2 else False)
    part = 2 if args.part2_ready else 1
    upload = "PART2_UPLOAD.md" if args.part2_ready else "PART1_UPLOAD.md"
    next_step = (
        ""
        if args.part2_ready
        else (
            "PART2_PREVIEW_UPLOAD.md shows the next task. Do not send it yet: "
            "the coordinator will refresh Part 2 after accepting Part 1.\n"
        )
    )
    save(
        "START_HERE.md",
        "# Agent 1 Round 2\n\n"
        f"Upload only {upload} to Agent 1 now. Its assignment and source snapshot are inside.\n\n"
        f"Prompt: Complete Part {part} in the attachment. Return integration-ready code and "
        "tests, clearly marked unrun. Preserve the attached G1/provenance contract.\n\n"
        f"Save the response as Responses_Agent1/ROUND2_PART{part}_RESPONSE.txt. "
        "Then return to the coordinator.\n\n" + next_step,
    )


if __name__ == "__main__":
    main()
