"""Package speech Part A in small complete-file attachments; Part B stays queued."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "AGENTS.md",
    ".env.example",
    "backend/app/config.py",
    "backend/app/gnani/stt.py",
    "backend/app/gnani/transport.py",
    "backend/app/gnani/errors.py",
    "backend/app/gnani/mock.py",
    "backend/app/gnani/credits.py",
    "backend/app/audio/convert.py",
    "backend/tests/test_gnani.py",
    "backend/tests/test_eval.py",
    "backend/tests/test_corpus_validation.py",
    "backend/app/evaluation/corpus.py",
    "eval/run_eval.py",
    "eval/corpus/README.md",
    "docs/api-findings.md",
    "docs/gnani-live-readiness.md",
)


def main():
    destination = ROOT / "Agent1" / "Speech"
    if destination.is_symlink() or not destination.resolve().is_relative_to(ROOT):
        raise ValueError("Unsafe destination")
    destination.mkdir(parents=True, exist_ok=True)
    groups, group, size = [], [], 0
    for relative in SOURCES:
        path = ROOT / relative
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError("Unsafe source")
        raw = path.read_bytes()
        content = raw.decode("utf-8").replace("\r\n", "\n")
        fence = "`" * max(4, max((len(m[0]) for m in re.finditer(r"`+", content)), default=0) + 1)
        block = (
            f"## FILE: {relative}\nSHA256: {hashlib.sha256(raw).hexdigest()}\n\n{fence}\n{content}\n{fence}\n"
        )
        length = len(block.encode("utf-8"))
        if group and size + length > 22000:
            groups.append(group)
            group, size = [], 0
        group.append(block)
        size += length
    if group:
        groups.append(group)
    instruction = (ROOT / "docs/agents/AGENT1_SPEECH_PART_A.md").read_text(encoding="utf-8")
    for index, blocks in enumerate(groups, 1):
        target = destination / f"PART_A_{index:02}.md"
        if target.is_symlink():
            raise ValueError("Unsafe output")
        header = f"# Speech Part A attachment {index}/{len(groups)}\n\n"
        if index == 1:
            header += instruction + "\n\n"
        header += "Read ALL attachments before implementation. Source includes current local changes.\n\n"
        target.write_bytes((header + "\n".join(blocks)).encode("utf-8"))
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size} bytes")


if __name__ == "__main__":
    main()
