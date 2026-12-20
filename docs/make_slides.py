"""Génère le support de soutenance (slides 16:9) en PDF — pur Python, hors-ligne.

Chaîne : HTML (une page = une slide) -> PDF via xhtml2pdf. Reprend l'identité
visuelle du rapport (navy EMSI + vert) et place les logos EMSI/Honoris sur la
slide de titre. Projetable en plein écran pour la soutenance.

Usage : python docs/make_slides.py   ->   docs/presentation.pdf
"""

import sys
from pathlib import Path

from xhtml2pdf import pisa

RACINE = Path(__file__).resolve().parent.parent
ASSETS = RACINE / "docs" / "assets"
EMSI = (ASSETS / "emsi.png").as_posix()
HONORIS = (ASSETS / "honoris.jpg").as_posix()

NAVY = "#10243e"
VERT = "#2e7d32"
GRIS = "#5b6670"

CSS = f"""
@page {{ size: 28cm 15.75cm; margin: 0; }}
body {{ font-family: Helvetica, Arial, sans-serif; color: #1a2330; }}
.slide {{ width: 28cm; height: 15.75cm; page-break-after: always; }}
.pad {{ padding: 1.1cm 1.4cm; }}

h1.t {{ font-size: 30pt; color: {NAVY}; margin: 0 0 6px 0; }}
.kicker {{ font-size: 12pt; color: {VERT}; font-weight: bold; letter-spacing: 1px; margin: 0 0 14px 0; }}
.big {{ font-size: 40pt; color: {NAVY}; font-weight: bold; }}
p, li {{ font-size: 15pt; line-height: 1.5; }}
li {{ margin-bottom: 7px; }}
.muted {{ color: {GRIS}; }}
code, pre {{ font-family: Courier, monospace; font-size: 12pt; background: #f1f3f5; }}
pre {{ padding: 10px; border: 1px solid #dde; }}

/* slide de titre (fond navy) */
.title-slide {{ background-color: {NAVY}; color: #fff; }}
.title-slide .logos {{ background:#fff; padding: 14px; width: 100%; }}
.title-slide .logos td {{ text-align:center; vertical-align:middle; border:none; }}
.title-slide h1 {{ font-size: 34pt; color:#fff; margin: 46px 0 10px 0; }}
.title-slide .sub {{ font-size: 17pt; color:#cadcfc; font-style: italic; }}
.title-slide .auth {{ font-size: 18pt; color:#fff; font-weight:bold; margin-top: 40px; }}
.title-slide .inst {{ font-size: 12pt; color:#9fb3d1; margin-top: 6px; }}

/* slide de section / conclusion (fond navy) */
.section-slide {{ background-color: {NAVY}; color:#fff; }}
.section-slide .kicker {{ color: #7fd18b; }}
.section-slide h1.t {{ color:#fff; }}
.section-slide p, .section-slide li {{ color:#e8eef7; }}

table.lay {{ width:100%; border-collapse:collapse; }}
table.lay td {{ border:none; vertical-align: top; }}

.card {{ background:#f4f7fb; padding: 14px 16px; }}
.card h3 {{ color:{NAVY}; font-size: 14pt; margin: 0 0 6px 0; }}
.card p {{ font-size: 12.5pt; margin: 0; }}

table.data {{ width:100%; border-collapse:collapse; font-size: 12.5pt; }}
table.data th {{ background:{NAVY}; color:#fff; padding:6px 8px; text-align:left; }}
table.data td {{ border:1px solid #c7ced6; padding:6px 8px; }}

.stat {{ text-align:center; }}
.stat .n {{ font-size: 34pt; color:{VERT}; font-weight:bold; }}
.stat .l {{ font-size: 11pt; color:{GRIS}; }}
.foot {{ position: absolute; }}
"""


def slide(inner, cls=""):
    return f'<div class="slide {cls}"><div class="pad">{inner}</div></div>'


def title_slide():
    return f"""
    <div class="slide title-slide">
      <table class="logos"><tr>
        <td style="width:55%"><img src="{EMSI}" style="width:300px"/></td>
        <td style="width:45%"><img src="{HONORIS}" style="width:230px"/></td>
      </tr></table>
      <div style="text-align:center">
        <div class="kicker" style="color:#7fd18b">PROJET DE CRYPTANALYSE — SUJET 15</div>
        <h1>Attaque par oracle de padding sur CBC</h1>
        <div class="sub">L'attaque de Vaudenay — EUROCRYPT 2002</div>
        <div class="auth">Walid BENHACHIMI &amp; Khalil AARABA</div>
        <div class="inst">EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities</div>
      </div>
    </div>
    """


SLIDES = [
    title_slide(),

    # Plan
    slide(f"""
      <div class="kicker">DÉROULÉ</div>
      <h1 class="t">Plan de la présentation</h1>
      <table class="lay"><tr>
        <td style="width:50%"><ul>
          <li><b>Le problème</b> — chiffrer ne suffit pas</li>
          <li><b>Rappels</b> — CBC et padding PKCS#7</li>
          <li><b>L'oracle</b> de padding</li>
          <li><b>Le principe</b> de l'attaque</li>
        </ul></td>
        <td style="width:50%"><ul>
          <li><b>Démonstration</b> live</li>
          <li><b>Résultats</b> et complexité</li>
          <li><b>Contre-mesures</b></li>
          <li><b>Conclusion</b> &amp; cadre éthique</li>
        </ul></td>
      </tr></table>
    """),

    # Problème
    slide(f"""
      <div class="kicker">ACCROCHE</div>
      <h1 class="t">Chiffrer n'est pas sécuriser</h1>
      <p>Et si, <b>sans jamais connaître la clé</b>, on pouvait lire un message
      chiffré — simplement en posant une question <b>oui / non</b> :</p>
      <p class="big" style="margin:18px 0; color:{VERT}">« Ce padding est-il correct ? »</p>
      <p>C'est ce que <b>Serge Vaudenay</b> a démontré en 2002. Descendants
      directs : <b>POODLE</b> (2014), <b>Lucky Thirteen</b> (2013).</p>
    """),

    # Rappels CBC + PKCS7
    slide(f"""
      <div class="kicker">RAPPELS</div>
      <h1 class="t">CBC et padding PKCS#7</h1>
      <table class="lay"><tr>
        <td style="width:52%">
          <p><b>Déchiffrement CBC</b> (bloc i) :</p>
          <pre>P_i = D_k(C_i) XOR C_(i-1)</pre>
          <p class="muted">Le bloc clair dépend du bloc précédent (chaînage).</p>
        </td>
        <td style="width:48%">
          <p><b>Padding PKCS#7</b> : n octets valant tous n.</p>
          <pre>.. 41 42 43 | 0d 0d .. 0d   (n=13)</pre>
          <p class="muted">Vérifié au déchiffrement, puis retiré.</p>
        </td>
      </tr></table>
    """),

    # Oracle
    slide(f"""
      <div class="kicker">LA FAILLE</div>
      <h1 class="t">Qu'est-ce qu'un oracle de padding</h1>
      <p>Un service qui <b>réagit différemment</b> selon la validité du padding :
      message d'erreur, <b>code HTTP</b>, ou même <b>temps de réponse</b>.</p>
      <table class="lay" style="margin-top:14px"><tr>
        <td style="width:50%"><div class="card"><h3>Notre oracle</h3>
          <p>POST /oracle → <b>200</b> (valide) / <b>403</b> (invalide)</p></div></td>
        <td style="width:50%"><div class="card"><h3>Fuite minimale</h3>
          <p>Un seul bit. Jamais le clair, jamais la cause.</p></div></td>
      </tr></table>
    """),

    # Principe 1
    slide(f"""
      <div class="kicker">PRINCIPE (1/2)</div>
      <h1 class="t">La valeur intermédiaire</h1>
      <p>On pose <code>I = D_k(C)</code>. Elle <b>ne dépend que de C</b>, pas du
      bloc précédent → l'attaquant peut falsifier un bloc <code>C'</code> :</p>
      <pre>P' = I XOR C'</pre>
      <p>En cherchant le <code>C'[15]</code> qui rend le padding valide, il force
      <code>P'[15] = 0x01</code>, donc :</p>
      <pre>I[15] = C'[15] XOR 0x01</pre>
      <p class="muted">Un octet de la valeur intermédiaire trouvé, sans la clé.</p>
    """),

    # Principe 2 + schéma
    slide(f"""
      <div class="kicker">PRINCIPE (2/2)</div>
      <h1 class="t">Octet par octet, de droite à gauche</h1>
      <table class="lay"><tr>
        <td style="width:50%">
          <p>On vise ensuite <code>0x02 0x02</code>, puis <code>0x03 0x03 0x03</code>…
          en forçant les octets déjà connus :</p>
          <pre>C'[j] = I[j] XOR pad
I[k] = C'[k] XOR pad</pre>
          <p>Puis le vrai clair :</p>
          <pre>P = I XOR C_(i-1)  (IV pour le 1er bloc)</pre>
        </td>
        <td style="width:50%">
          <pre>  C'            C_i
  [.. C'15]     [  C_i  ]
                   | D_k
                   v
                I = D_k(C_i)
        +---> XOR <---+
             |
             v
        P' = I XOR C'
        padding valide ? --> oracle (1 bit)</pre>
        </td>
      </tr></table>
    """),

    # Faux positif
    slide(f"""
      <div class="kicker">RIGUEUR</div>
      <h1 class="t">Le piège du faux positif</h1>
      <p>En visant <code>0x01</code>, l'oracle peut valider un padding
      <b>accidentellement</b> plus long (ex. <code>0x02 0x02</code>).</p>
      <div class="card" style="margin-top:12px"><h3>Comment on le lève</h3>
      <p>On <b>perturbe l'octet voisin</b> <code>C'[14]</code> et on re-teste : un
      vrai padding de longueur 1 reste valide, un faux positif tombe.</p></div>
      <p class="muted" style="margin-top:10px">Implémenté et testé de façon déterministe
      (bloc forcé avec I[14] = 0x02).</p>
    """),

    # Démo
    slide(f"""
      <div class="kicker">DÉMONSTRATION</div>
      <h1 class="t">L'attaque en direct</h1>
      <pre>python demo/demo_cli.py --mode local --message "Message secret EMSI"</pre>
      <ul>
        <li>clé / IV <b>aléatoires</b>, générés à l'instant ;</li>
        <li>l'attaque ne reçoit que l'<b>oracle</b>, l'IV et le chiffré ;</li>
        <li>le clair se <b>remplit octet par octet</b> sous nos yeux ;</li>
        <li>compteur d'appels + temps affichés en direct.</li>
      </ul>
      <p style="margin-top:8px"><b>Clôture :</b> clair récupéré, identique à
      l'original — <b>la clé n'a jamais quitté la victime</b>.</p>
    """),

    # Résultats
    slide(f"""
      <div class="kicker">RÉSULTATS</div>
      <h1 class="t">Complexité mesurée</h1>
      <table class="lay"><tr>
        <td style="width:58%">
          <table class="data">
            <tr><th>Clair (o)</th><th>Chiffré (o)</th><th>Appels</th><th>/ octet</th></tr>
            <tr><td>1</td><td>16</td><td>2066</td><td>129</td></tr>
            <tr><td>16</td><td>32</td><td>3965</td><td>124</td></tr>
            <tr><td>48</td><td>64</td><td>7557</td><td>118</td></tr>
            <tr><td>100</td><td>112</td><td>15482</td><td>138</td></tr>
          </table>
        </td>
        <td style="width:42%; text-align:center">
          <div class="stat"><div class="n">~128</div>
          <div class="l">appels à l'oracle par octet</div></div>
          <p class="muted" style="margin-top:16px">Linéaire en la taille du
          chiffré.<br/><b>Indépendant de la clé.</b><br/>81 tests verts.</p>
        </td>
      </tr></table>
    """),

    # Contre-mesures
    slide(f"""
      <div class="kicker">DÉFENSE</div>
      <h1 class="t">Contre-mesures</h1>
      <table class="lay"><tr>
        <td style="width:33%"><div class="card"><h3>1. Encrypt-then-MAC</h3>
          <p>Vérifier le MAC <b>avant</b> le padding → plus d'oracle.</p></div></td>
        <td style="width:33%"><div class="card"><h3>2. AEAD (AES-GCM)</h3>
          <p>Intégrité par construction, plus de padding. TLS 1.3.</p></div></td>
        <td style="width:33%"><div class="card"><h3>3. Temps constant</h3>
          <p>Erreurs indistinctes, sinon oracle temporel (Lucky 13).</p></div></td>
      </tr></table>
      <p style="margin-top:14px"><b>1 et 2 suppriment la cause ; 3 colmate le canal.</b>
      En pratique : préférer un AEAD.</p>
    """),

    # Conclusion
    slide(f"""
      <div class="kicker">CONCLUSION</div>
      <h1 class="t">Ce qu'il faut retenir</h1>
      <p class="big" style="font-size:26pt; margin:10px 0 18px 0">
      Chiffrer ne suffit pas : il faut <span style="color:#7fd18b">authentifier</span>,
      et dans le bon ordre.</p>
      <ul>
        <li>Un seul bit de fuite → déchiffrement complet, sans la clé.</li>
        <li>Coût linéaire (~128 requêtes/octet), reproductible.</li>
        <li><b>Cadre éthique</b> : tout en local, données de test, aucune cible réelle.</li>
      </ul>
    """, cls="section-slide"),

    # Merci
    slide(f"""
      <div style="text-align:center; margin-top:2.4cm">
        <div class="kicker" style="color:#7fd18b">MERCI DE VOTRE ATTENTION</div>
        <h1 class="t" style="color:#fff; font-size:34pt">Questions ?</h1>
        <p style="color:#cadcfc; margin-top:20px">Walid BENHACHIMI &amp; Khalil AARABA</p>
        <p style="color:#9fb3d1; font-size:12pt">EMSI · Honoris United Universities — Sujet 15</p>
      </div>
    """, cls="section-slide"),
]


def _lien_image(uri, rel):
    p = Path(uri)
    if p.is_file():
        return str(p)
    cand = ASSETS / uri
    return str(cand) if cand.is_file() else uri


def main():
    html = (
        f"<html><head><meta charset='utf-8'><style>{CSS}</style></head>"
        f"<body>{''.join(SLIDES)}</body></html>"
    )
    # Les polices PDF standard ne couvrent pas les flèches/semi-graphiques.
    html = html.translate({ord("→"): "->", ord("←"): "<-", ord("·"): "."})
    sortie = RACINE / "docs" / "presentation.pdf"
    with open(sortie, "wb") as f:
        res = pisa.CreatePDF(html, dest=f, encoding="utf-8", link_callback=_lien_image)
    if res.err:
        raise RuntimeError(f"échec export ({res.err} erreurs)")
    print(f"Slides écrites : {sortie}  ({sortie.stat().st_size // 1024} Kio, "
          f"{len(SLIDES)} slides)")


if __name__ == "__main__":
    main()
