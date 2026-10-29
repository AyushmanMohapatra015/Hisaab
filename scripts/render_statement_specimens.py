"""Render synthetic Hindi specimens; run inside the PDF-enabled Docker image."""

import argparse
from pathlib import Path

from app.pdf.statement import WeasyPrintRenderer, render_statement_html, specimen_statements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    renderer = WeasyPrintRenderer()
    for name, statement in specimen_statements().items():
        html = render_statement_html(statement)
        (args.out / f"{name}.html").write_text(html, encoding="utf-8")
        pdf = renderer.render_pdf(html)
        (args.out / f"{name}.pdf").write_bytes(pdf)
        print(f"{name}: {len(pdf)} PDF bytes; visual inspection required")


if __name__ == "__main__":
    main()
