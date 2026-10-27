"""Generate an updated one-file Agent 1 follow-up without replacing the old packet."""

import hashlib
import json
import subprocess

from prepare_agent1_packet import DESTINATION, ROOT, selected_files


def main():
    assignment = ROOT / "docs/agents/AGENT1_FOLLOWUP.md"
    extras = [
        assignment,
        ROOT / "docs/agents/AGENT1_RESPONSE_TRIAGE.md",
        ROOT / "docs/changes/parser-safety.md",
        ROOT / "docs/changes/audio-retention.md",
    ]
    sources = sorted(set(selected_files() + extras), key=lambda path: path.relative_to(ROOT).as_posix())
    base = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()
    manifest = []
    contents = []
    for source in sources:
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError("Missing or external source in follow-up")
        relative = source.relative_to(ROOT)
        if any(part in {".git", ".venv", "node_modules", "data", "__pycache__"} for part in relative.parts):
            raise ValueError("Excluded source in follow-up")
        if source.name.startswith(".env") and source.name != ".env.example":
            raise ValueError("Actual environment file excluded")
        content = source.read_text(encoding="utf-8")
        manifest.append(
            {"path": relative.as_posix(), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
        )
        contents.append(content)
    prompt = assignment.read_text(encoding="utf-8")
    output = (
        "# Updated Hisaab Agent 1 follow-up snapshot\n\n"
        f"Git base: `{base}`. Actual attached source/reference count: **{len(sources)}**.\n\n"
        "This attachment supersedes the earlier source snapshot for this follow-up. "
        "Use the actual file contents below; do not apply your earlier replacements.\n\n"
        + prompt
        + "\n\n## Snapshot inventory and hashes\n\n"
    )
    output += "\n".join(f"- `{item['path']}` — SHA256 `{item['sha256']}`" for item in manifest) + "\n\n"
    for item, content in zip(manifest, contents, strict=True):
        fence = "`" * max(4, max((len(t) for t in content.split() if set(t) == {"`"}), default=0) + 1)
        output += f"## FILE: {item['path']}\n\n{fence}\n{content}\n{fence}\n\n"
    DESTINATION.mkdir(exist_ok=True)
    target = DESTINATION / "FOLLOWUP_UPLOAD.md"
    target.write_text(output, encoding="utf-8")
    (DESTINATION / "FOLLOWUP_PROMPT.txt").write_text(prompt, encoding="utf-8")
    (DESTINATION / "FOLLOWUP_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    if target.read_text(encoding="utf-8").count("\n## FILE: ") != len(sources):
        raise ValueError("Follow-up inventory mismatch")
    print(f"Created FOLLOWUP_UPLOAD.md: {len(sources)} verified source/reference files, base {base}")
    print("Original UPLOAD_THIS.md and Agent1.zip were not replaced.")


if __name__ == "__main__":
    main()
