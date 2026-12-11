#!/usr/bin/env python3
"""Render an HTML file to PDF with headless Edge or Chrome.

The HTML must be self-contained enough to load from file:// (relative CSS,
fonts and images are fine). Comments of the form

    <!-- INLINE_SVG: mapy/mapa-1.svg -->

are replaced with the SVG file's content before rendering. This keeps maps
crisp and avoids file:// image-loading quirks.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

INLINE_SVG_RE = re.compile(r"<!--\s*INLINE_SVG:\s*(.+?)\s*-->", re.IGNORECASE)

BROWSER_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_browser() -> Path:
    env = os.environ
    candidates = list(BROWSER_CANDIDATES)
    for base in (env.get("PROGRAMFILES(X86)"), env.get("PROGRAMFILES"), env.get("LOCALAPPDATA")):
        if base:
            candidates.append(str(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"))
            candidates.append(str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"))
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Nie znaleziono Edge ani Chrome. Zainstaluj Microsoft Edge albo wskaż "
        "przeglądarkę przez --browser."
    )


def inline_svgs(html: str, base_dir: Path) -> tuple[str, list[str]]:
    missing: list[str] = []

    def replace(match: re.Match[str]) -> str:
        rel = match.group(1).strip().strip("\"'")
        path = (base_dir / rel).resolve()
        if not path.is_file():
            missing.append(str(path))
            return '<div style="border:1pt dashed #a33; padding:4mm; color:#7b1f1f;">Brak mapy: ' + rel + "</div>"
        svg = path.read_text(encoding="utf-8")
        svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
        return svg

    return INLINE_SVG_RE.sub(replace, html), missing


def render(
    html_path: Path,
    out_path: Path,
    browser: Path | None = None,
    timeout: int = 180,
    keep_html: bool = False,
    inline: bool = True,
) -> Path:
    html_path = html_path.resolve()
    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    html = html_path.read_text(encoding="utf-8")
    if inline:
        html, missing = inline_svgs(html, html_path.parent)
        for item in missing:
            print(f"UWAGA: brak pliku SVG: {item}", file=sys.stderr)

    tmp_html = html_path.with_name(f".{html_path.stem}.build-{os.getpid()}.html")
    tmp_html.write_text(html, encoding="utf-8")
    profile = Path(tempfile.mkdtemp(prefix="dnd_oneshot_pdf_"))
    browser = browser or find_browser()

    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-networking",
        "--disable-sync",
        "--no-pdf-header-footer",
        f"--print-to-pdf={out_path}",
        "--allow-file-access-from-files",
        f"--user-data-dir={profile}",
        "--virtual-time-budget=15000",
        "--run-all-compositor-stages-before-draw",
    ]

    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        result = subprocess.run(
            cmd + [tmp_html.as_uri()],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=creationflags,
        )
        if result.returncode != 0 or not out_path.is_file() or out_path.stat().st_size < 1000:
            stderr = (result.stderr or "").strip()
            stdout = (result.stdout or "").strip()
            raise RuntimeError(
                f"Renderowanie PDF nie powiodło się (kod {result.returncode}).\n"
                f"STDOUT:\n{stdout}\nSTDERR:\n{stderr}"
            )
        return out_path
    finally:
        if keep_html:
            print(f"Zachowano tymczasowy HTML: {tmp_html}")
        else:
            tmp_html.unlink(missing_ok=True)
        shutil.rmtree(profile, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="HTML -> PDF przez headless Edge/Chrome")
    parser.add_argument("--html", required=True, help="Plik HTML do wyrenderowania")
    parser.add_argument("--out", required=True, help="Ścieżka wynikowego PDF")
    parser.add_argument("--browser", help="Ścieżka do msedge.exe lub chrome.exe")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--keep-html", action="store_true", help="Zostaw tymczasowy HTML")
    parser.add_argument("--no-inline-svg", action="store_true", help="Nie podmieniaj INLINE_SVG")
    args = parser.parse_args()

    out = render(
        Path(args.html),
        Path(args.out),
        Path(args.browser) if args.browser else None,
        timeout=args.timeout,
        keep_html=args.keep_html,
        inline=not args.no_inline_svg,
    )
    size = out.stat().st_size
    print(f"OK: {out} ({size / 1024:.0f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
