"""Build complete-file upload attachments for the external conversation replay web agent."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "AGENTS.md",
    "docs/STATUS.md",
    "docs/changes/speech-part-b1.md",
    "backend/pyproject.toml",
    "ruff.toml",
    "backend/app/config.py",
    "backend/app/main.py",
    "backend/app/api/schemas.py",
    "backend/app/api/locks.py",
    "backend/app/ledger/service.py",
    "backend/app/ledger/models.py",
    "backend/app/ledger/provenance.py",
    "backend/app/ledger/validation.py",
    "backend/app/ledger/migrations.py",
    "backend/app/ledger/hashchain.py",
    "backend/app/ledger/gates.py",
    "backend/app/nlu/parse.py",
    "backend/app/nlu/grounding.py",
    "backend/app/nlu/templates_hi.py",
    "backend/app/nlu/numbers_hi.py",
    "backend/app/nlu/employers.py",
    "backend/app/nlu/normalize.py",
    "backend/app/audio/convert.py",
    "backend/app/audio/retention.py",
    "backend/app/audio/tts_retention.py",
    "backend/app/api/media.py",
    "backend/app/gnani/mock.py",
    "backend/app/gnani/stt.py",
    "backend/app/gnani/stt_contract.py",
    "backend/app/gnani/tts.py",
    "backend/app/gnani/credits.py",
    "backend/app/gnani/transport.py",
    "backend/app/gnani/errors.py",
    "backend/app/evaluation/runtime.py",
    "backend/tests/test_api.py",
    "backend/tests/test_gates.py",
    "backend/tests/test_employer_api.py",
    "backend/tests/test_provenance.py",
    "backend/tests/fixtures/stt.json",
)


def main():
    destination = ROOT / "Agent1" / "Speech" / "B2"
    if destination.is_symlink() or not destination.resolve().is_relative_to(ROOT):
        raise ValueError("Unsafe output directory")
    destination.mkdir(parents=True, exist_ok=True)
    instructions = (ROOT / "docs/agents/AGENT1_SPEECH_PART_B2.md").read_text(encoding="utf-8")
    groups, group, size = [], [], len(instructions.encode("utf-8"))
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
        if group and size + length > 56000:
            groups.append(group)
            group, size = [], 0
        group.append(block)
        size += length
    if group:
        groups.append(group)
    for index, blocks in enumerate(groups, 1):
        target = destination / f"PART_B2_{index:02}.md"
        if target.is_symlink():
            raise ValueError("Unsafe output")
        header = f"# Speech B2 upload {index}/{len(groups)}\n\n"
        header += "Read ALL numbered attachments before proposing changes. Tests are UNRUN.\n\n"
        if index == 1:
            header += instructions + "\n\n## Source inventory\n\n"
            header += "\n".join("- " + name for name in SOURCES) + "\n\n"
        target.write_bytes((header + "\n".join(blocks)).encode("utf-8"))
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size} bytes")
    print(f"{len(SOURCES)} complete source files. No secrets or recordings included.")


if __name__ == "__main__":
    main()
