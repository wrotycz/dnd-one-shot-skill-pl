#!/usr/bin/env python3
"""Render PDF pages to PNG and flag suspiciously empty pages."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf  # type: ignore


def main() -> int:
    parser = argparse.ArgumentParser(description="QA render PDF -> PNG + wykrywanie pustych stron")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--outdir", required=True)
    parser.add_argument("--dpi", type=int, default=100)
    parser.add_argument("--blank-chars", type=int, default=60,
                        help="Strony z mniejszą liczbą znaków są oznaczane jako podejrzane")
    parser.add_argument("--pages", help="Zakres stron, np. 1-5,8 (domyślnie wszystkie)")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf_path)

    selected: set[int] = set()
    if args.pages:
        for part in args.pages.split(","):
            part = part.strip()
            if "-" in part:
                start, end = part.split("-", 1)
                selected.update(range(int(start), int(end) + 1))
            else:
                selected.add(int(part))
    else:
        selected = set(range(1, doc.page_count + 1))

    suspicious = []
    for index, page in enumerate(doc, start=1):
        if index not in selected:
            continue
        text = page.get_text("text").strip()
        image = outdir / f"page-{index:02d}.png"
        page.get_pixmap(dpi=args.dpi).save(image)
        if len(text) < args.blank_chars:
            suspicious.append((index, len(text)))

    print(f"PDF: {pdf_path} · stron: {doc.page_count} · wyrenderowano: {len(selected)}")
    if suspicious:
        print("Podejrzanie puste strony (sprawdź ręcznie, mapy/handouty mogą być OK):")
        for index, length in suspicious:
            print(f"  str. {index}: {length} znaków")
    else:
        print("Brak podejrzanie pustych stron.")
    print(f"PNG: {outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
