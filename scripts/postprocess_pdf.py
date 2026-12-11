#!/usr/bin/env python3
"""Add page numbers, metadata and PDF bookmarks to a rendered PDF."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError:  # older PyMuPDF
    import fitz as pymupdf  # type: ignore

MM = 72.0 / 25.4
DEFAULT_FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "EBGaramond.ttf"


def add_footer(
    doc: "pymupdf.Document",
    template: str,
    title: str,
    skip_first: bool,
    start_number: int,
    font_path: Path | None,
) -> int:
    total = doc.page_count - (1 if skip_first else 0) + start_number - 1
    added = 0
    for index, page in enumerate(doc):
        if skip_first and index == 0:
            continue
        number = start_number + index - (1 if skip_first else 0)
        text = template.format(page=number, total=total, title=title)
        width, height = page.rect.width, page.rect.height
        box = pymupdf.Rect(14 * MM, height - 12.5 * MM, width - 14 * MM, height - 7 * MM)
        kwargs = dict(
            fontsize=7,
            color=(0.42, 0.34, 0.26),
            align=getattr(pymupdf, "TEXT_ALIGN_CENTER", 1),
        )
        if font_path and font_path.is_file():
            kwargs.update(fontname="EBGaramond", fontfile=str(font_path))
        else:
            kwargs.update(fontname="helv")
        page.insert_textbox(box, text, **kwargs)
        # subtle rule above the footer
        y = height - 13.5 * MM
        page.draw_line(
            pymupdf.Point(14 * MM, y),
            pymupdf.Point(width - 14 * MM, y),
            color=(0.72, 0.63, 0.50),
            width=0.35,
        )
        added += 1
    return added


def add_bookmarks(doc: "pymupdf.Document", bookmark_file: Path | None, start_page: int = 2) -> int:
    if not bookmark_file or not bookmark_file.is_file():
        return 0
    data = json.loads(bookmark_file.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("bookmarks", [])
    toc: list[list] = []
    for item in data:
        if isinstance(item, str):
            title, search, level = item, item, 1
        else:
            title = item.get("title", "")
            search = item.get("search", title)
            level = int(item.get("level", 1))
        if not title:
            continue
        needle = search[:80]
        needle_norm = re.sub(r"\s+", "", needle).casefold()
        # Skip the TOC page(s): otherwise a bookmark points at the table of contents.
        for page in range(min(start_page, doc.page_count), doc.page_count):
            if doc[page].search_for(needle):
                toc.append([level, title, page + 1])
                break
            # Fallback for letter-spaced headings (e.g. "C Z Ę Ś Ć II").
            page_norm = re.sub(r"\s+", "", doc[page].get_text("text")).casefold()
            if needle_norm and needle_norm in page_norm:
                toc.append([level, title, page + 1])
                break
    if toc:
        doc.set_toc(toc)
    return len(toc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Postprodukcja PDF: stopki, metadane, zakładki")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--title", default="")
    parser.add_argument("--subtitle", default="")
    parser.add_argument("--author", default="D&D 5e one-shot")
    parser.add_argument("--subject", default="Przygoda jednostrzałowa do D&D 5e (2014)")
    parser.add_argument("--keywords", default="D&D 5e, one-shot, przygoda, RPG")
    parser.add_argument("--footer", default="{title} · strona {page}")
    parser.add_argument("--skip-first", action="store_true", help="Nie numeruj okładki")
    parser.add_argument("--start-number", type=int, default=1)
    parser.add_argument("--no-page-numbers", action="store_true")
    parser.add_argument("--font", default=str(DEFAULT_FONT))
    parser.add_argument("--bookmarks", help="JSON z listą tytułów lub obiektów {title, search, level}")
    parser.add_argument("--bookmark-start-page", type=int, default=2,
                        help="Indeks strony PDF, od której szukać zakładek (0 = okładka; domyślnie 2)")
    args = parser.parse_args()

    path = Path(args.pdf).resolve()
    if not path.is_file():
        print(f"Brak pliku: {path}", file=sys.stderr)
        return 2

    doc = pymupdf.open(path)
    if not args.no_page_numbers:
        add_footer(
            doc,
            args.footer,
            args.title,
            skip_first=args.skip_first,
            start_number=args.start_number,
            font_path=Path(args.font) if args.font else None,
        )
    found = add_bookmarks(
        doc,
        Path(args.bookmarks) if args.bookmarks else None,
        start_page=args.bookmark_start_page,
    )
    doc.set_metadata(
        {
            "title": args.title or path.stem,
            "author": args.author,
            "subject": args.subject,
            "keywords": args.keywords,
            "creator": "dnd-one-shot skill",
            "producer": "dnd-one-shot skill (Edge + PyMuPDF)",
        }
    )

    tmp = path.with_name(path.stem + ".postprocess.tmp.pdf")
    doc.save(tmp, garbage=4, deflate=True)
    doc.close()
    os.replace(tmp, path)
    print(f"OK: {path} · strony: {pymupdf.open(path).page_count} · zakładki: {found}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
