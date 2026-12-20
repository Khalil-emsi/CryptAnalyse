"""Export d'un rapport Markdown vers PDF (pur Python, hors-ligne).

Chaîne : Markdown -> HTML (bibliothèque `markdown`, extensions tables/fenced)
-> PDF (`xhtml2pdf`). Tout est local, aucune dépendance système.

Les emojis sont retirés : les polices PDF par défaut ne les rendent pas
(carrés « tofu »). Le contenu technique, lui, est intégralement conservé.

Usage :
    python docs/export_pdf.py                 # exporte docs/rapport.md
    python docs/export_pdf.py docs/soutenance.md
"""

import re
import sys
from pathlib import Path

import markdown
from xhtml2pdf import pisa

# Plage d'emojis/symboles à retirer pour le rendu PDF.
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2705\u26A0\u2B1B\uFE0F]"
)

# Les polices PDF standard (Courier/Helvetica) ne couvrent pas les caractères
# semi-graphiques ni certains symboles. On les translittère en ASCII : les
# schémas restent parfaitement lisibles, et le .md garde sa version Unicode
# soignée pour l'affichage à l'écran.
_ASCII = {
    ord(c): r for c, r in {
        "─": "-", "═": "=", "│": "|", "┌": "+", "┐": "+", "└": "+", "┘": "+",
        "├": "+", "┤": "+", "┬": "+", "┴": "+", "┼": "+", "║": "|",
        "▼": "v", "▲": "^", "►": ">", "◄": "<", "→": "->", "←": "<-",
        "≈": "~", "≠": "!=", "∈": " dans ", "·": ".",
    }.items()
}

CSS = """
@page { size: A4; margin: 2cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; line-height: 1.4; color: #1a1a1a; }
h1 { font-size: 19pt; color: #10243e; border-bottom: 2px solid #10243e; padding-bottom: 4px; }
h2 { font-size: 14pt; color: #10243e; margin-top: 18px; border-bottom: 1px solid #ccc; }
h3 { font-size: 12pt; color: #223; }
code, pre { font-family: Courier, monospace; font-size: 8.5pt; background: #f4f4f4; }
pre { padding: 8px; border: 1px solid #ddd; }
table { width: 100%; font-size: 9.5pt; }
th, td { border: 1px solid #bbb; padding: 4px 6px; text-align: left; }
th { background: #10243e; color: #fff; }
blockquote { border-left: 3px solid #888; margin-left: 0; padding-left: 10px; color: #444; }
"""


def exporter(chemin_md: Path) -> Path:
    texte = chemin_md.read_text(encoding="utf-8")
    texte = _EMOJI.sub("", texte).translate(_ASCII)

    corps_html = markdown.markdown(
        texte, extensions=["tables", "fenced_code", "toc", "sane_lists"]
    )
    html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{corps_html}</body></html>"

    sortie = chemin_md.with_suffix(".pdf")
    with open(sortie, "wb") as f:
        resultat = pisa.CreatePDF(html, dest=f, encoding="utf-8")
    if resultat.err:
        raise RuntimeError(f"échec de l'export PDF ({resultat.err} erreurs)")
    return sortie


def main():
    args = sys.argv[1:] or ["docs/rapport.md"]
    racine = Path(__file__).resolve().parent.parent
    for arg in args:
        chemin = (racine / arg).resolve()
        if not chemin.is_file():
            print(f"introuvable : {chemin}")
            continue
        pdf = exporter(chemin)
        print(f"PDF écrit : {pdf}  ({pdf.stat().st_size // 1024} Kio)")


if __name__ == "__main__":
    main()
