#!/usr/bin/env python3
"""Erzeugt datenschutz.html, impressum.html und nutzungsbedingungen.html
aus den Markdown-Rechtstexten der App (gleiche Quelle wie in der App).

Aufruf: python3 tool/build_legal.py <Ordner mit den .md-Dateien>
Beispiel: python3 tool/build_legal.py ../BonTresor/design/recht

Der Wortlaut wird nicht verändert. Nach dem Erzeugen prüft das Skript,
dass der sichtbare Text jeder Seite Wort für Wort dem Quelltext entspricht,
und bricht sonst ab.
"""

import html
import re
import sys
from pathlib import Path

SEITEN = {
    "datenschutz": "Datenschutzerklärung",
    "impressum": "Impressum",
    "nutzungsbedingungen": "Nutzungsbedingungen",
}

ZIEL = Path(__file__).resolve().parent.parent
FOOTER = (ZIEL / "tool" / "footer.html").read_text(encoding="utf-8")

URL = re.compile(r"https?://[^\s<]+")
FETT = re.compile(r"\*\*(.+?)\*\*")


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = FETT.sub(r"<strong>\1</strong>", out)

    def link(m: re.Match) -> str:
        url = m.group(0)
        rest = ""
        while url and url[-1] in ".,;:)":
            rest = url[-1] + rest
            url = url[:-1]
        return f'<a href="{url}">{url}</a>{rest}'

    return URL.sub(link, out)


def to_html(md: str) -> str:
    teile = []
    for block in re.split(r"\n\s*\n", md.strip()):
        zeilen = block.split("\n")
        if block.startswith("# "):
            teile.append(f"  <h1>{inline(block[2:].strip())}</h1>")
        elif block.startswith("## "):
            teile.append(f"  <h2>{inline(block[3:].strip())}</h2>")
        elif all(z.startswith("- ") for z in zeilen):
            items = "\n".join(f"    <li>{inline(z[2:].strip())}</li>" for z in zeilen)
            teile.append(f"  <ul>\n{items}\n  </ul>")
        elif block.startswith("Stand:") and len(zeilen) == 1:
            teile.append(f'  <p class="stand">{inline(block)}</p>')
        else:
            inhalt = "<br>\n  ".join(inline(z.strip()) for z in zeilen)
            teile.append(f"  <p>{inhalt}</p>")
    return "\n\n".join(teile)


def seite(titel: str, inhalt: str) -> str:
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nachweis: {titel}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap">
  <header class="top"><a href="index.html">Nachweis</a></header>

  <main>
{inhalt}
  </main>

{FOOTER}
</div>
</body>
</html>
"""


def woerter_md(md: str) -> list[str]:
    text = re.sub(r"^#{1,2} ", "", md, flags=re.M)
    text = re.sub(r"^- ", "", text, flags=re.M)
    text = text.replace("**", "")
    return text.split()


def woerter_html(inhalt: str) -> list[str]:
    text = re.sub(r"<[^>]+>", "", inhalt)
    return html.unescape(text).split()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    quelle = Path(sys.argv[1]).expanduser().resolve()
    for name, titel in SEITEN.items():
        md = (quelle / f"{name}.md").read_text(encoding="utf-8")
        inhalt = to_html(md)
        a, b = woerter_md(md), woerter_html(inhalt)
        if a != b:
            i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            print(f"{name}: Wortlaut weicht ab ab Wort {i}: {a[i:i+5]} / {b[i:i+5]}")
            return 1
        (ZIEL / f"{name}.html").write_text(seite(titel, inhalt), encoding="utf-8")
        print(f"{name}.html: {len(a)} Wörter, Wortlaut gleich")
    return 0


if __name__ == "__main__":
    sys.exit(main())
