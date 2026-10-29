"""Render synthetic Hindi specimens; run inside the PDF-enabled Docker image."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from app.pdf.statement import (
    WeasyPrintRenderer,
    render_statement_html,
    specimen_statements,
    strict_zero_url_fetcher,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    renderer = WeasyPrintRenderer()
    from weasyprint import HTML, __version__
    from weasyprint.text.fonts import FontConfiguration

    records = []
    for name, statement in specimen_statements().items():
        html = render_statement_html(statement)
        (args.out / f"{name}.html").write_text(html, encoding="utf-8")
        pdf = renderer.render_pdf(html)
        (args.out / f"{name}.pdf").write_bytes(pdf)
        pages = len(
            HTML(string=html, url_fetcher=strict_zero_url_fetcher)
            .render(
                font_config=FontConfiguration(),
            )
            .pages
        )
        if name == "multipage" and pages < 2:
            raise ValueError("Multi-page specimen unexpectedly fits on one page")
        records.append(
            dict(
                specimen=name,
                pages=pages,
                pdf_bytes=len(pdf),
                sha256=hashlib.sha256(pdf).hexdigest(),
                closing_inr=statement.closing_balance_inr,
            )
        )
        print(f"{name}: {len(pdf)} PDF bytes; visual inspection required")
    font = None
    if shutil.which("fc-match"):
        font = subprocess.run(
            ["fc-match", "-f", "%{family}", "Noto Sans Devanagari"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    (args.out / "verification.json").write_text(
        json.dumps(
            dict(
                weasyprint_version=__version__,
                resolved_devanagari_font=font,
                visual_review="PENDING: page counts and font resolution do not certify shaping",
                specimens=records,
            ),
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
