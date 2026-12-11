#!/usr/bin/env python3
"""Fill TOC page numbers in the HTML from a rendered PDF.

The HTML contains spans like:
    <span class="toc-page" data-search="Obsada">—</span>

We search the PDF for the heading text, compute the printed page number and
write it back into the HTML. Run this after a first render, then render again.

Page numbering convention: the cover is page 1 (unnumbered); the first printed
number is 2 on the front matter page, so PDF page index + 1 == printed number.
"""

from __future__ import annotations

import argparse
import html as html_module
import re
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf  # type: ignore

PATTERN = re.compile(r'<span class="toc-page" data-search="([^"]+)">(.*?)</span>', re.S)


def main() -> int:
    parser = argparse.ArgumentParser(description="Uzupełnij numery stron w spisie treści")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--html", required=True)
    parser.add_argument("--start-page", type=int, default=2,
                        help="Indeks strony PDF, od której szukać (0 = okładka; domyślnie 2)")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    html_path = Path(args.html)
    if not pdf_path.is_file() or not html_path.is_file():
        print("Brak PDF lub HTML.", file=sys.stderr)
        return 2

    doc = pymupdf.open(pdf_path)
    source = html_path.read_text(encoding="utf-8-sig")
    updated = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal updated
        raw_search = match.group(1)
        search = html_module.unescape(raw_search)
        needle = search[:80]
        needle_norm = re.sub(r"\s+", "", needle).casefold()
        for index in range(min(args.start_page, doc.page_count), doc.page_count):
            if doc[index].search_for(needle):
                updated += 1
                return f'<span class="toc-page" data-search="{raw_search}">s. {index + 1}</span>'
            # Fallback for letter-spaced headings (e.g. "Ś C I Ą G A D M").
            page_norm = re.sub(r"\s+", "", doc[index].get_text("text")).casefold()
            if needle_norm and needle_norm in page_norm:
                updated += 1
                return f'<span class="toc-page" data-search="{raw_search}">s. {index + 1}</span>'
        return match.group(0)

    result = PATTERN.sub(replace, source)
    doc.close()
    if result != source:
        html_path.write_text(result, encoding="utf-8")
    print(f"OK: zaktualizowano {updated} wpisów spisu treści w {html_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
