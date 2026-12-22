"""Export d'un rapport Markdown vers PDF (pur Python, hors-ligne).

Chaîne : Markdown -> HTML (bibliothèque `markdown`, extensions tables/fenced)
-> PDF (`xhtml2pdf`). Tout est local, aucune dépendance système.

Les emojis sont retirés : les polices PDF par défaut ne les rendent pas
(carrés « tofu »). Le contenu technique, lui, est intégralement conservé.

Le rapport reçoit une **page de garde** avec les logos EMSI et Honoris et les
auteurs. Utiliser --cover pour l'activer (automatique pour docs/rapport.md).

Usage :
    python docs/export_pdf.py                       # rapport.md (avec garde)
    python docs/export_pdf.py docs/soutenance.md    # sans page de garde
    python docs/export_pdf.py docs/rapport.md --cover
"""

import re
import sys
from pathlib import Path

import markdown
from xhtml2pdf import pisa

RACINE = Path(__file__).resolve().parent.parent
ASSETS = RACINE / "docs" / "assets"

AUTEURS = "Walid BENHACHIMI &amp; Khalil AARABA"
ANNEE = "Année universitaire 2025 – 2026"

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
        "≈": "~", "≠": "!=", "∈": " dans ", "·": ".", "−": "-",
        "⊕": " XOR ", "≤": "<=", "≥": ">=", "Δ": "Delta", "‖": " || ",
        "⟹": " => ", "⟸": " <= ", "×": "x",
    }.items()
}

CSS = """
@page { size: A4; margin: 2.3cm 2.2cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.55;
       color: #1b1f24; text-align: justify; }
p { margin: 0 0 10pt 0; }
h1, h2, h3 { text-align: left; }
h1 { font-size: 21pt; color: #10243e; border-bottom: 2px solid #10243e;
     padding-bottom: 6px; margin: 0 0 16pt 0; line-height: 1.2; }
h2 { font-size: 15.5pt; color: #10243e; margin: 2pt 0 13pt 0; padding-bottom: 5px;
     border-bottom: 1px solid #cdd6e0; line-height: 1.25; }
h3 { font-size: 12.5pt; color: #223; margin: 17pt 0 7pt 0; }
ul, ol { margin: 0 0 10pt 0; }
li { margin-bottom: 6pt; line-height: 1.5; }
code, pre { font-family: Courier, monospace; font-size: 8.5pt; background: #f4f6f8; }
pre { padding: 9px 11px; border: 1px solid #dde3ea; line-height: 1.4; margin: 2pt 0 13pt 0; }
pre code { background: transparent; }
table { width: 100%; font-size: 10pt; margin: 2pt 0 13pt 0; }
th, td { border: 1px solid #c4ccd6; padding: 5px 7px; text-align: left; vertical-align: top; }
th { background: #10243e; color: #fff; }
blockquote { border-left: 3px solid #9aa7b4; margin: 0 0 13pt 0; padding: 2pt 0 2pt 12px;
             color: #3a4350; }

/* Page de garde */
.cover { text-align: center; }
.cover table.logos { width: 100%; border: none; margin-bottom: 30px; }
.cover table.logos td { border: none; text-align: center; vertical-align: middle; }
.cover .subject { font-size: 13pt; color: #2e7d32; letter-spacing: 1px; margin-top: 60px; }
.cover .ptitle { font-size: 26pt; color: #10243e; font-weight: bold; margin: 18px 40px; }
.cover .psub { font-size: 14pt; color: #444; font-style: italic; margin-bottom: 50px; }
.cover .rule { border-top: 2px solid #10243e; width: 50%; margin: 20px auto; }
.cover .authors-label { font-size: 11pt; color: #666; margin-top: 40px; }
.cover .authors { font-size: 16pt; color: #10243e; font-weight: bold; }
.cover .year { font-size: 11pt; color: #666; margin-top: 70px; }
"""


def _lien_image(uri, rel):
    """Résout les chemins d'images pour xhtml2pdf (fichiers locaux)."""
    p = Path(uri)
    if p.is_file():
        return str(p)
    for base in (ASSETS, RACINE / "docs", RACINE):
        cand = base / uri
        if cand.is_file():
            return str(cand)
    return uri


def _page_de_garde() -> str:
    """Construit la page de garde HTML (logos EMSI + Honoris, titre, auteurs)."""
    emsi = (ASSETS / "emsi.png").as_posix()
    honoris = (ASSETS / "honoris.jpg").as_posix()
    return f"""
    <div class="cover">
      <table class="logos">
        <tr>
          <td style="width:50%"><img src="{emsi}" style="width:230px" /></td>
          <td style="width:50%"><img src="{honoris}" style="width:190px" /></td>
        </tr>
      </table>
      <div class="subject">PROJET DE CRYPTANALYSE — SUJET 15</div>
      <div class="ptitle">Attaque par oracle de padding sur CBC</div>
      <div class="psub">L'attaque de Vaudenay (EUROCRYPT 2002)</div>
      <div class="rule"></div>
      <div class="authors-label">Réalisé par</div>
      <div class="authors">{AUTEURS}</div>
      <div class="year">{ANNEE}</div>
    </div>
    <div style="page-break-after: always;"></div>
    """


def exporter(chemin_md: Path, cover: bool = False) -> Path:
    texte = chemin_md.read_text(encoding="utf-8")
    texte = _EMOJI.sub("", texte).translate(_ASCII)

    corps_html = markdown.markdown(
        texte, extensions=["tables", "fenced_code", "toc", "sane_lists"]
    )
    # Chaque grand titre (## -> <h2>) commence sur une nouvelle page. On insère
    # un saut de page avant chaque <h2> SAUF le premier, pour ne pas laisser le
    # bloc-titre seul sur une page quasi vide juste après la page de garde.
    segs = corps_html.split("<h2")
    if len(segs) > 2:
        corps_html = segs[0] + "<h2" + segs[1] + "".join(
            '<div style="page-break-before: always;"></div><h2' + s
            for s in segs[2:]
        )
    garde = _page_de_garde() if cover else ""
    html = (
        f"<html><head><meta charset='utf-8'><style>{CSS}</style></head>"
        f"<body>{garde}{corps_html}</body></html>"
    )

    sortie = chemin_md.with_suffix(".pdf")
    with open(sortie, "wb") as f:
        resultat = pisa.CreatePDF(
            html, dest=f, encoding="utf-8", link_callback=_lien_image
        )
    if resultat.err:
        raise RuntimeError(f"échec de l'export PDF ({resultat.err} erreurs)")
    return sortie


def main():
    argv = [a for a in sys.argv[1:] if a != "--cover"]
    cover_force = "--cover" in sys.argv[1:]
    args = argv or ["docs/rapport.md"]
    for arg in args:
        chemin = (RACINE / arg).resolve()
        if not chemin.is_file():
            print(f"introuvable : {chemin}")
            continue
        # Page de garde automatique pour le rapport.
        cover = cover_force or chemin.name == "rapport.md"
        pdf = exporter(chemin, cover=cover)
        print(f"PDF écrit : {pdf}  ({pdf.stat().st_size // 1024} Kio)"
              + ("  [page de garde]" if cover else ""))


if __name__ == "__main__":
    main()
