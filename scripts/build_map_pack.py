#!/usr/bin/env python3
"""Build a landscape A4 map pack PDF from a manifest of SVG maps.

Manifest schema (mapy.json):
{
  "title": "Mapy — Latarnia",
  "subtitle": "Pakiet map do przygody",
  "maps": [
    {
      "id": "m1",
      "title": "Latarnia — parter",
      "dm": "mapy/m1-dm.svg",
      "player": "mapy/m1-player.svg",
      "notes": ["Wąskie przejście...", "Beczki dają półosłonę."]
    }
  ]
}
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

CSS = """
@font-face { font-family: "Cinzel"; src: url("assets/fonts/Cinzel.ttf"); font-weight: 400 900; }
@font-face { font-family: "EB Garamond"; src: url("assets/fonts/EBGaramond.ttf"); font-weight: 400 800; }
@font-face { font-family: "EB Garamond"; src: url("assets/fonts/EBGaramond-Italic.ttf"); font-weight: 400 800; font-style: italic; }
@font-face { font-family: "Alegreya Sans"; src: url("assets/fonts/AlegreyaSans-Regular.ttf"); font-weight: 400; }
@font-face { font-family: "Alegreya Sans"; src: url("assets/fonts/AlegreyaSans-Bold.ttf"); font-weight: 700; }
@font-face { font-family: "Alegreya Sans"; src: url("assets/fonts/AlegreyaSans-Italic.ttf"); font-weight: 400; font-style: italic; }
:root { --ink:#23180f; --paper:#ffffff; --paper-light:#ffffff; --rule:#d9c8ab; --red:#7b1f1f; --red-dark:#511313; --gold:#b0813a; --muted:#6b5744; }
@page { size: A4 landscape; margin: 0; }
html, body { margin:0; padding:0; background:#fff; color:var(--ink); font-family:"EB Garamond",Georgia,serif; }
.map-page { width:297mm; height:210mm; box-sizing:border-box; padding:8mm 10mm 12mm; background:var(--paper); break-after:page; display:flex; flex-direction:column; }
.map-page:last-child { break-after:auto; }
.map-head { display:flex; justify-content:space-between; align-items:baseline; border-bottom:1.2pt solid var(--gold); padding-bottom:1.4mm; margin-bottom:2.6mm; }
.map-head h1 { font-family:"Cinzel",Georgia,serif; font-size:15pt; color:var(--red-dark); margin:0; }
.map-head .tag { font-family:"Alegreya Sans",sans-serif; font-size:7.6pt; letter-spacing:.12em; text-transform:uppercase; color:var(--red); }
.map-body { flex:1; display:flex; gap:5mm; min-height:0; }
.map-canvas { flex:1; display:flex; align-items:center; justify-content:center; min-width:0; min-height:0; }
.map-canvas svg { display:block; max-width:100%; max-height:100%; width:auto; height:auto; border:0.8pt solid #4a3728; background:#f3ead6; }
.map-notes { width:52mm; font-family:"Alegreya Sans",sans-serif; font-size:8pt; line-height:1.4; color:var(--ink); overflow:hidden; }
.map-notes h2 { font-family:"Cinzel",Georgia,serif; font-size:10pt; color:var(--red-dark); margin:0 0 1.5mm; border:0; }
.map-notes p { margin:0 0 1.8mm; text-align:left; }
.map-notes ul { margin:0; padding-left:4mm; }
.map-notes li { margin-bottom:1.2mm; }
.map-foot { display:flex; justify-content:space-between; font-family:"Alegreya Sans",sans-serif; font-size:7pt; color:var(--muted); border-top:0.5pt solid var(--rule); padding-top:1.1mm; margin-top:1.8mm; }
.map-intro { width:297mm; height:210mm; box-sizing:border-box; padding:20mm 24mm; background:var(--paper); break-after:page; display:flex; flex-direction:column; justify-content:space-between; }
.map-intro .kicker { font-family:"Alegreya Sans",sans-serif; font-size:8pt; letter-spacing:.2em; text-transform:uppercase; color:var(--red); }
.map-intro h1 { font-family:"Cinzel",Georgia,serif; font-size:30pt; color:var(--red-dark); margin:3mm 0 2mm; }
.map-intro .sub { font-size:14pt; font-style:italic; color:var(--muted); margin-bottom:8mm; }
.map-intro .grid { display:grid; grid-template-columns:1.2fr .8fr; gap:12mm; }
.map-intro h2 { font-family:"Cinzel",Georgia,serif; font-size:12pt; color:var(--red-dark); border-bottom:1pt solid var(--gold); padding-bottom:1.2mm; }
.map-intro p, .map-intro li { font-size:10.5pt; line-height:1.45; }
.map-intro ul { padding-left:5mm; }
.map-intro .note { border-left:3pt solid var(--gold); padding:2mm 4mm; background:var(--paper-light); font-size:9.5pt; }
.map-intro .meta { font-family:"Alegreya Sans",sans-serif; font-size:8pt; color:var(--muted); border-top:0.8pt solid var(--gold); padding-top:2mm; }
"""


def inline_svg(path: Path) -> str:
    if not path.is_file():
        return f'<div style="padding:10mm;border:1pt dashed #a33;color:#7b1f1f;">Brak mapy: {html.escape(str(path))}</div>'
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
    return svg


def notes_html(notes: object) -> str:
    if not notes:
        return ""
    if isinstance(notes, str):
        return f"<p>{notes}</p>"
    out = []
    for item in notes:
        if isinstance(item, str):
            out.append(f"<p>{item}</p>")
        else:
            out.append(f"<p>{html.escape(str(item))}</p>")
    return "".join(out)


def build_html(manifest: dict, manifest_path: Path) -> str:
    base = manifest_path.parent
    maps = manifest.get("maps", [])
    title = manifest.get("title", "Mapy do przygody")
    subtitle = manifest.get("subtitle", "")

    intro_maps = "".join(
        f"<li><b>Mapa {index}.</b> {html.escape(str(m.get('title', '')))}</li>"
        for index, m in enumerate(maps, start=1)
    )

    pages = [
        f"""
<section class="map-intro">
  <div>
    <div class="kicker">Pakiet map · D&amp;D 5e (2014)</div>
    <h1>{html.escape(title)}</h1>
    <div class="sub">{html.escape(subtitle)}</div>
    <div class="grid">
      <div>
        <h2>Jak drukować</h2>
        <p>Każda strona to osobna mapa w orientacji poziomej A4. Drukuj w 100% (bez „dopasuj do strony”), najlepiej w kolorze. Kratka ma 5 stóp; skala jest podana w stopce mapy. Jeśli chcesz grać figurkami 1 cala, wydrukuj mapę na A3 lub powiększ ją do 200%.</p>
        <p>Wersja <b>DM</b> zawiera numery lokacji, sekretne drzwi, pułapki, zasięg światła i notatki. Wersja <b>dla graczy</b> jest czysta — pokazuj ją po odkryciu terenu.</p>
        <div class="note">Mapy są zaprojektowane tak, aby dawały co najmniej dwie trasy, osłony, wyniesienie i jedną interaktywną przeszkodę. Jeśli drużyna zdominuje starcie jedną taktyką, użyj opisanego w przygodzie kontrataku zamiast zmieniać mapę w trakcie gry.</div>
      </div>
      <div>
        <h2>Spis map</h2>
        <ul>{intro_maps}</ul>
        <h2>Legenda</h2>
        <p>Osłona: skrzynie, beczki, stoły, filary, drzewa. Trudny teren: gruz, błoto, woda. Zagrożenie: ogień, kolce, kwas. Kratki i strzałki oznaczają kierunki i strefy.</p>
      </div>
    </div>
  </div>
  <div class="meta">{html.escape(title)} · {len(maps)} map · materiał domowy, nieoficjalny</div>
</section>
"""
    ]

    for index, m in enumerate(maps, start=1):
        map_title = html.escape(str(m.get("title", f"Mapa {index}")))
        notes = notes_html(m.get("notes"))
        dm_path = base / m["dm"] if m.get("dm") else None
        player_path = base / m["player"] if m.get("player") else None
        if dm_path:
            pages.append(
                f"""
<section class="map-page">
  <div class="map-head"><h1>Mapa {index} · {map_title}</h1><span class="tag">Wersja DM</span></div>
  <div class="map-body">
    <div class="map-canvas">{inline_svg(dm_path)}</div>
    <aside class="map-notes"><h2>Klucz i taktyka</h2>{notes}</aside>
  </div>
  <div class="map-foot"><span>1 kratka = 5 stóp · {manifest.get('scale_note', 'do figurek 1 cala drukuj w 200% lub na A3')}</span><span>Mapa {index} z {len(maps)}</span></div>
</section>
"""
            )
        if player_path:
            pages.append(
                f"""
<section class="map-page">
  <div class="map-head"><h1>Mapa {index} · {map_title}</h1><span class="tag">Wersja dla graczy</span></div>
  <div class="map-body">
    <div class="map-canvas">{inline_svg(player_path)}</div>
  </div>
  <div class="map-foot"><span>1 kratka = 5 stóp · {manifest.get('scale_note', 'do figurek 1 cala drukuj w 200% lub na A3')}</span><span>Mapa {index} z {len(maps)}</span></div>
</section>
"""
            )

    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>{CSS}</style></head><body>{''.join(pages)}</body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Zbuduj pakiet map PDF z manifestu JSON")
    parser.add_argument("--manifest", required=True, help="Plik mapy.json")
    parser.add_argument("--out", required=True, help="Wyjściowy HTML")
    parser.add_argument("--pdf", help="Wyjściowy PDF (opcjonalnie)")
    parser.add_argument("--no-pdf", action="store_true")
    parser.add_argument("--skip-postprocess", action="store_true")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    out_html = Path(args.out).resolve()
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(build_html(manifest, manifest_path), encoding="utf-8")
    print(f"OK HTML: {out_html}")

    if args.no_pdf:
        return 0
    if not args.pdf:
        parser.error("Podaj --pdf albo użyj --no-pdf.")

    pdf = Path(args.pdf).resolve()
    build_pdf = Path(__file__).resolve().parent / "build_pdf.py"
    subprocess.run([sys.executable, str(build_pdf), "--html", str(out_html), "--out", str(pdf)], check=True)

    if not args.skip_postprocess:
        post = Path(__file__).resolve().parent / "postprocess_pdf.py"
        bookmarks = out_html.with_name("bookmarks-mapy.json")
        if bookmarks.is_file():
            subprocess.run(
                [sys.executable, str(post), "--pdf", str(pdf), "--title", manifest.get("title", "Mapy"),
                 "--skip-first", "--bookmarks", str(bookmarks)],
                check=True,
            )
        else:
            subprocess.run(
                [sys.executable, str(post), "--pdf", str(pdf), "--title", manifest.get("title", "Mapy"), "--skip-first"],
                check=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
