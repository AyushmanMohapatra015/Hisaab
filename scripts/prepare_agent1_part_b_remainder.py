"""Split the exact already-sent Part B snapshot at complete file boundaries."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "Agent1" / "Statements"


def main():
    original = DIRECTORY / "PART_B_UPLOAD.md"
    if original.is_symlink() or not original.resolve().is_relative_to(ROOT):
        raise ValueError("Unsafe source")
    raw = original.read_bytes()
    content = raw.decode("utf-8")
    start = content.index("## FILE: frontend/e2e/session-safety.spec.ts")
    remainder = content[start:]
    blocks = re.split(r"(?=^## FILE: )", remainder, flags=re.M)
    blocks = [block for block in blocks if block]
    groups = []
    group = []
    for block in blocks:
        if group and len("".join(group + [block]).encode("utf-8")) > 28000:
            groups.append(group)
            group = []
        group.append(block)
    if group:
        groups.append(group)
    assert "".join(block for group in groups for block in group) == remainder
    digest = hashlib.sha256(raw).hexdigest()
    for index, group in enumerate(groups, 1):
        target = DIRECTORY / f"PART_B_REMAINDER_{index:02}.md"
        if target.is_symlink():
            raise ValueError("Unsafe output")
        header = (
            f"# Original Part B remainder {index}/{len(groups)}\n\n"
            f"Original upload SHA256: {digest}\n\n"
            "These are complete files from the original supplied snapshot, not new revisions. "
            "Use these alongside the original assignment and inventory. "
            "Wait until all remainder parts are supplied before implementing.\n\n"
        )
        target.write_bytes((header + "".join(group)).encode("utf-8"))
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size:,} bytes")
    print(f"Verified exact remainder reconstruction: {len(blocks)} complete file blocks")


if __name__ == "__main__":
    main()
