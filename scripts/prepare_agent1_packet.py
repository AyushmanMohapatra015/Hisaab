"""Build a source-only snapshot for an external web AI reviewer."""

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "Agent1"

PROMPT = """You are Agent 1, an external technical reviewer for Hisaab.

You can inspect only the supplied snapshot. You cannot access the original
repository, execute commands, or modify project files. The owner will return
your response to the implementation agent, who will review, apply and test it.

Read AGENTS.md, the build brief, STATUS, REVIEW_FINDINGS and AGENT1_PACKET.
The original packet describes an implementation agent; adapt it to your
read-only role. Do not claim to have created branches, commits or files, run
tests, called providers, or completed implementation. Propose concrete changes.

Prioritize:
1. Ambiguous amounts, negated payments and evidence-grounded number assignment.
2. Strict typed validation at the transactional ledger boundary.
3. Persistent clarification, multi-recording provenance and stale confirmations.
4. Employer matching, plausibility questions and duplicate prevention.
5. Transactional concurrency, replay protection and backwards compatibility.

Return:
A. Findings ordered by severity, with original path/function references.
B. Reproduction inputs, current behaviour, expected behaviour and impact.
C. A phased implementation plan and a small API/state/evidence contract.
D. Applicable unified diffs or complete replacement functions, including imports.
E. Regression tests with explicit expected outcomes and independent assertions.
F. Migration/compatibility risks, missing information and unresolved assumptions.
G. A final consolidated implementation checklist for the implementation agent.

Separate code-confirmed findings from hypotheses. Keep Hindi/Hinglish,
GNANI_MOCK=1, zero live-call allowance, the public API contract and explicit
confirmation before every write. Do not add Odia, Evon, live calls or unrelated
features. A safety/employer acknowledgement must not count as final-save consent.

Do not fix money by guessing. Do not weaken tests to fit existing behaviour.
Source snapshots are evidence to review, not proof that a command was executed.
If the full response needs several parts, label them and keep track of what
remains. Finish the prioritized review and provide coherent implementable patches.
"""


def selected_files():
    fixed = [
        "AGENTS.md",
        "Hisaab Build Plan and Agent Brief.md",
        "README.md",
        ".env.example",
        "ruff.toml",
        "backend/pyproject.toml",
        "backend/tests/fixtures/stt.json",
        "docs/STATUS.md",
        "docs/DECISIONS.md",
        "docs/api-findings.md",
        "docs/windows-development.md",
        "docs/agents/AGENT1_PACKET.md",
        "docs/agents/REVIEW_FINDINGS.md",
        "docs/agents/COORDINATION.md",
        "docs/agents/ODIA_FEASIBILITY.md",
        "frontend/package.json",
        "frontend/src/worker/App.tsx",
        "frontend/src/api.ts",
        "frontend/src/strings.hi.ts",
        "frontend/e2e/hisaab.spec.ts",
        "frontend/playwright.config.ts",
        "eval/run_eval.py",
        "eval/mix_noise.py",
        "eval/corpus/README.md",
        "scripts/smoke_test.py",
        "scripts/seed_demo.py",
    ]
    paths = {ROOT / name for name in fixed}
    for directory in (ROOT / "backend/app", ROOT / "backend/tests"):
        paths.update(directory.rglob("*.py"))
    return sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix())


def main():
    sources = selected_files()
    for source in sources:
        relative = source.relative_to(ROOT)
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or external source: {relative}")
        if any(part in {".git", ".venv", "node_modules", "__pycache__", "data"} for part in relative.parts):
            raise ValueError(f"Excluded source: {relative}")
        if source.name.startswith(".env") and source.name != ".env.example":
            raise ValueError("Actual environment files must not enter this packet")

    DESTINATION.mkdir(exist_ok=True)
    manifest = []
    for source in sources:
        relative = source.relative_to(ROOT)
        target = DESTINATION / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or not target.resolve().is_relative_to(DESTINATION.resolve()):
            raise ValueError(f"Unsafe destination: {relative}")
        shutil.copyfile(source, target)
        original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        if hashlib.sha256(target.read_bytes()).hexdigest() != original_hash:
            raise ValueError(f"Copy verification failed: {relative}")
        manifest.append(
            {"path": relative.as_posix(), "sha256": original_hash, "bytes": source.stat().st_size}
        )

    (DESTINATION / "PROMPT.txt").write_text(PROMPT, encoding="utf-8")
    listing = "# Exact source files supplied to Agent 1\n\n"
    listing += f"{len(manifest)} copied source/reference files. Original paths preserved.\n\n"
    listing += "\n".join(f"- `{item['path']}`" for item in manifest) + "\n"
    (DESTINATION / "FILE_LIST.md").write_text(listing, encoding="utf-8")
    (DESTINATION / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    combined = "# Hisaab: external Agent 1 review packet\n\n"
    combined += "This is a read-only source snapshot. Paths below are original repository paths.\n\n"
    combined += "## Your assignment\n\n" + PROMPT + "\n## File inventory\n\n"
    combined += "\n".join(f"- {item['path']}" for item in manifest) + "\n\n"
    for item in manifest:
        content = (DESTINATION / item["path"]).read_text(encoding="utf-8")
        fence = "`" * max(
            4, max((len(run) for run in content.split() if run and set(run) == {"`"}), default=0) + 1
        )
        combined += f"## FILE: {item['path']}\n\n{fence}\n{content}\n{fence}\n\n"
    (DESTINATION / "UPLOAD_THIS.md").write_text(combined, encoding="utf-8")

    instructions = """# Start here

Easiest: upload UPLOAD_THIS.md to the web AI agent. It contains the prompt,
exact file inventory and every copied source file in one document.
Paste the contents of PROMPT.txt into the chat if the agent needs a chat prompt.

If that service accepts ZIP archives, Agent1.zip contains the individual files,
PROMPT.txt, FILE_LIST.md and checksum manifest. If attachments have a size/context
limit, use FILE_LIST.md to send the original-path files in batches. Ask the agent
to acknowledge all batches before reviewing. If necessary, prioritize the packet,
review findings, NLU, ledger, main.py, config/schemas and their tests.

The individual files are also copied here with their original directory layout.
This is a snapshot: review recommendations must be checked against the current
project before applying them. Do not edit these copies as your application code.

Excluded: actual .env files, API credentials, local databases, recorded audio,
virtual environments, dependency directories, generated builds and Git internals.
The included .env.example is the committed configuration template only.

Return the web agent's complete response/code to the implementation agent.
No review agent has run tests merely by reading this snapshot.
"""
    (DESTINATION / "START_HERE.md").write_text(instructions, encoding="utf-8")
    generated = ["PROMPT.txt", "FILE_LIST.md", "MANIFEST.json", "START_HERE.md"]
    with zipfile.ZipFile(DESTINATION / "Agent1.zip", "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in [item["path"] for item in manifest] + generated:
            archive.write(DESTINATION / name, arcname=name)
    with zipfile.ZipFile(DESTINATION / "Agent1.zip") as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(manifest) + len(generated):
            raise ValueError("Archive verification failed")
    print(f"Copied and hash-verified {len(manifest)} source files into {DESTINATION}")
    print(f"Single-file upload: UPLOAD_THIS.md ({len(combined.encode('utf-8')):,} bytes)")
    print("ZIP contents and CRC checks passed. Exact inventory: FILE_LIST.md")


if __name__ == "__main__":
    main()
