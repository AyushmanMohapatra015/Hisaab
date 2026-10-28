"""Bundle current source and unaccepted response into one correction upload."""

import hashlib
import json

from prepare_agent1_round2 import ROOT
from prepare_agent1_round2 import main as refresh


def main():
    # Explicitly refresh Part 2 only; its original Part 1 upload is preserved.
    import sys

    sys.argv = [sys.argv[0], "--part2-ready"]
    refresh()
    directory = ROOT / "Agent1" / "Round2"
    paths = [
        ROOT / "docs/agents/AGENT1_ROUND2_PART2_FOLLOWUP.md",
        ROOT / "docs/agents/AGENT1_ROUND2_PART2_TRIAGE.md",
        directory / "PART2_UPLOAD.md",
        ROOT / "Responses_Agent1/ROUND2_PART2_RESPONSE.txt",
    ]
    blocks, inventory = [], []
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError("Unsafe input")
        raw = path.read_bytes()
        label = path.relative_to(ROOT).as_posix()
        inventory.append(dict(path=label, sha256=hashlib.sha256(raw).hexdigest()))
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if path.name.endswith("RESPONSE.txt"):
            blocks.append("## Unaccepted previous proposal\n\n" + "`" * 12 + "\n" + text + "\n" + "`" * 12)
        else:
            blocks.append(f"## Attachment: {label}\n\n{text}")
    target = directory / "PART2_FOLLOWUP_UPLOAD.md"
    if target.is_symlink():
        raise ValueError("Unsafe output")
    target.write_text("# Correct Part 2 against current source\n\n" + "\n\n".join(blocks), encoding="utf-8")
    manifest = directory / "PART2_FOLLOWUP_MANIFEST.json"
    if manifest.is_symlink():
        raise ValueError("Unsafe manifest")
    manifest.write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(f"{target.relative_to(ROOT)}: {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
