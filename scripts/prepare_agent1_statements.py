"""Build explicit, secret-free statement assignment previews for the web agent."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "Agent1" / "Statements"
SOURCES = [
    "AGENTS.md",
    "Hisaab Build Plan and Agent Brief.md",
    "docs/STATUS.md",
    "docs/DECISIONS.md",
    "docs/changes/employer-resolution.md",
    "docs/changes/privacy-lifecycle.md",
    "docs/changes/retry-limits.md",
    "docs/changes/staged-warnings.md",
    "docs/changes/statements-part-a.md",
    "backend/app/pdf/__init__.py",
    "backend/app/pdf/statement.py",
    "backend/app/pdf/templates/statement.html",
    "backend/tests/test_statement_pdf.py",
    "scripts/render_statement_specimens.py",
    "backend/pyproject.toml",
    "Dockerfile",
    "docker-compose.yml",
    ".env.example",
    "backend/app/main.py",
    "backend/app/config.py",
    "backend/app/api/media.py",
    "backend/app/api/locks.py",
    "backend/app/api/schemas.py",
    "backend/app/ledger/service.py",
    "backend/app/ledger/gates.py",
    "backend/app/nlu/employers.py",
    "backend/app/nlu/grounding.py",
    "backend/app/nlu/normalize.py",
    "backend/app/nlu/parse.py",
    "backend/app/ledger/models.py",
    "backend/app/ledger/hashchain.py",
    "backend/app/ledger/validation.py",
    "backend/app/ledger/provenance.py",
    "backend/app/ledger/migrations.py",
    "backend/app/nlu/templates_hi.py",
    "backend/app/nlu/words_hi.py",
    "backend/tests/test_ledger.py",
    "backend/tests/test_api.py",
    "backend/tests/test_retention.py",
    "backend/tests/test_cache_lifecycle.py",
    "backend/tests/test_gates.py",
    "backend/tests/test_gate_settings.py",
    "frontend/AGENTS.md",
    "frontend/package.json",
    "frontend/playwright.config.ts",
    "frontend/src/worker/App.tsx",
    "frontend/src/worker/style.css",
    "frontend/src/strings.hi.ts",
    "frontend/src/api.ts",
    "frontend/src/pwa.ts",
    "frontend/vite.config.ts",
    "frontend/e2e/hisaab.spec.ts",
    "frontend/e2e/session-safety.spec.ts",
    "ruff.toml",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part-a-ready", action="store_true")
    parser.add_argument("--part-b-ready", action="store_true")
    args = parser.parse_args()
    if DESTINATION.is_symlink() or not DESTINATION.resolve().is_relative_to(ROOT):
        raise ValueError("Unsafe destination")
    DESTINATION.mkdir(parents=True, exist_ok=True)
    base = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()
    for part in ("A", "B"):
        ready = (part == "A" and args.part_a_ready) or (part == "B" and args.part_b_ready)
        status = "READY" if ready else "PREVIEW"
        assignment = f"docs/agents/AGENT1_STATEMENTS_PART_{part}.md"
        inventory, blocks = [], []
        for relative in sorted(set(SOURCES + [assignment])):
            source = ROOT / relative
            if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"Missing or unsafe source: {relative}")
            if source.name.startswith(".env") and source.name != ".env.example":
                raise ValueError("Secrets excluded")
            raw = source.read_bytes()
            content = raw.decode("utf-8").replace("\r\n", "\n")
            inventory.append(dict(path=relative, sha256=hashlib.sha256(raw).hexdigest()))
            fence = "`" * max(4, max((len(m[0]) for m in re.finditer(r"`+", content)), default=0) + 1)
            blocks.append(f"## FILE: {relative}\n\n{fence}\n{content}\n{fence}\n")
        text = (
            f"# Hisaab statements — Part {part} {status}\n\n"
            + (
                f"Ready for Part {part} implementation against the supplied accepted source. "
                "Part A backend is integrated; inspect STATUS for remaining visual checks.\n\n"
                if ready
                else "Queued assignment: refresh Part B after Part A integration. "
                "This preview is not the next upload.\n\n"
            )
            + f"Git HEAD: {base}. Attached files include any current local changes. "
            "Only supplied source is authoritative; never restore old whole-file adapters.\n\n"
            + (ROOT / assignment).read_text(encoding="utf-8")
            + "\n\n## Source inventory\n\n"
            + "\n".join(f"- {item['path']}: {item['sha256']}" for item in inventory)
            + "\n\n"
            + "\n".join(blocks)
        )
        target = DESTINATION / (f"PART_{part}_UPLOAD.md" if ready else f"PART_{part}_PREVIEW_UPLOAD.md")
        manifest = DESTINATION / f"PART_{part}_MANIFEST.json"
        for path in (target, manifest):
            if path.is_symlink():
                raise ValueError("Unsafe output file")
        if any(
            hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() != item["sha256"]
            for item in inventory
        ):
            raise ValueError("Source changed; regenerate snapshot")
        target.write_text(text, encoding="utf-8")
        manifest.write_text(json.dumps(dict(status=status, files=inventory), indent=2), encoding="utf-8")
        print(f"{target.relative_to(ROOT)}: {len(inventory)} source files, {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
