"""Génère le support de soutenance (slides 16:9) en PDF — pur Python, hors-ligne.

Chaîne : HTML (une page = une slide) -> PDF via xhtml2pdf. Reprend l'identité
visuelle du rapport (navy EMSI + vert) et place les logos EMSI/Honoris sur la
slide de titre. Projetable en plein écran pour la soutenance.

Usage : python docs/make_slides.py   ->   docs/presentation.pdf
"""

from pathlib import Path

from xhtml2pdf import pisa

RACINE = Path(__file__).resolve().parent.parent
ASSETS = RACINE / "docs" / "assets"
EMSI = (ASSETS / "emsi.png").as_posix()
HONORIS = (ASSETS / "honoris.jpg").as_posix()

NAVY = "#10243e"
VERT = "#2e7d32"
VERTC = "#7fd18b"
GRIS = "#5b6670"

CSS = f"""
@page {{ size: 28cm 15.75cm; margin: 0; }}
body {{ font-family: Helvetica, Arial, sans-serif; color: #1a2330; }}
.slide {{ width: 28cm; height: 15.75cm; page-break-after: always; }}
.pad {{ padding: 1.0cm 1.3cm; }}

h1.t {{ font-size: 29pt; color: {NAVY}; margin: 0 0 4px 0; }}
.kicker {{ font-size: 11.5pt; color: {VERT}; font-weight: bold; letter-spacing: 1px; margin: 0 0 10px 0; }}
.big {{ font-size: 40pt; color: {NAVY}; font-weight: bold; }}
p, li {{ font-size: 14.5pt; line-height: 1.45; }}
li {{ margin-bottom: 6px; }}
.muted {{ color: {GRIS}; }}
.sm {{ font-size: 12.5pt; }}
code, pre {{ font-family: Courier, monospace; font-size: 11.5pt; background: #f1f3f5; }}
pre {{ padding: 9px; border: 1px solid #dde; }}

.title-slide {{ background-color: {NAVY}; color: #fff; }}
.title-slide .logos {{ background:#fff; padding: 14px; width: 100%; }}
.title-slide .logos td {{ text-align:center; vertical-align:middle; border:none; }}
.title-slide h1 {{ font-size: 33pt; color:#fff; margin: 40px 0 10px 0; }}
.title-slide .sub {{ font-size: 16pt; color:#cadcfc; font-style: italic; }}
.title-slide .auth {{ font-size: 17pt; color:#fff; font-weight:bold; margin-top: 34px; }}
.title-slide .inst {{ font-size: 11.5pt; color:#9fb3d1; margin-top: 6px; }}

.section-slide {{ background-color: {NAVY}; color:#fff; }}
.section-slide .kicker {{ color: {VERTC}; }}
.section-slide h1.t {{ color:#fff; }}
.section-slide p, .section-slide li {{ color:#e8eef7; }}

table.lay {{ width:100%; border-collapse:collapse; }}
table.lay td {{ border:none; vertical-align: top; }}

.card {{ background:#f4f7fb; padding: 12px 15px; }}
.card h3 {{ color:{NAVY}; font-size: 13.5pt; margin: 0 0 5px 0; }}
.card p {{ font-size: 12pt; margin: 0; }}

table.data {{ width:100%; border-collapse:collapse; font-size: 12pt; }}
table.data th {{ background:{NAVY}; color:#fff; padding:5px 8px; text-align:left; }}
table.data td {{ border:1px solid #c7ced6; padding:5px 8px; }}

.stat {{ text-align:center; }}
.stat .n {{ font-size: 34pt; color:{VERT}; font-weight:bold; }}
.stat .l {{ font-size: 11pt; color:{GRIS}; }}

.tl td {{ border:none; vertical-align:top; padding:4px 0; }}
.tl .yr {{ color:{VERT}; font-weight:bold; font-size:13pt; width:3cm; }}
.tl .ev {{ font-size:12.5pt; }}
"""


def _slide(inner, cls=""):
    return f'<div class="slide {cls}"><div class="pad">{inner}</div></div>'


def _title():
    return f"""
    <div class="slide title-slide">
      <table class="logos"><tr>
        <td style="width:55%"><img src="{EMSI}" style="width:290px"/></td>
        <td style="width:45%"><img src="{HONORIS}" style="width:220px"/></td>
      </tr></table>
      <div style="text-align:center">
        <div class="kicker" style="color:{VERTC}">PROJET DE CRYPTANALYSE — SUJET 15</div>
        <h1>Attaque par oracle de padding sur CBC</h1>
        <div class="sub">L'attaque de Vaudenay — EUROCRYPT 2002</div>
        <div class="auth">Walid BENHACHIMI &amp; Khalil AARABA</div>
        <div class="inst">EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities</div>
      </div>
    </div>
    """


SLIDES = [
    # 1. Titre
    _title(),

    # 2. Le problème (accroche)
    _slide(f"""
      <div class="kicker">LE PROBLÈME</div>
      <h1 class="t">Chiffrer n'est pas sécuriser</h1>
      <p>Le chiffrement assure la <b>confidentialité</b> (on ne peut pas lire),
      mais ni l'<b>intégrité</b> ni l'<b>authenticité</b>. Un attaquant peut
      <b>modifier</b> un chiffré sans le comprendre et observer la réaction.</p>
      <p class="big" style="font-size:23pt; margin:16px 0; color:{VERT}">
      « Ce padding est-il correct ? » — un seul bit, et tout s'effondre.</p>
      <p class="muted">Serge Vaudenay, EUROCRYPT 2002. Descendants : BEAST, Lucky Thirteen, POODLE.</p>
    """),

    # 3. Rappels CBC + PKCS#7 + malléabilité
    _slide(f"""
      <div class="kicker">RAPPELS</div>
      <h1 class="t">CBC et padding PKCS#7</h1>
      <table class="lay"><tr>
        <td style="width:50%">
          <p><b>Déchiffrement CBC</b> :</p>
          <pre>P_i = D_k(C_i) XOR C_(i-1)</pre>
          <p class="sm"><b>PKCS#7</b> : p octets valant tous p
          (<code>01</code> ; <code>02 02</code> ; … ; <code>10 × 16</code>).
          Vérifié à la réception.</p>
        </td>
        <td style="width:50%">
          <div class="card"><h3>CBC est malléable</h3>
          <p>Modifier un octet de C_(i-1) modifie <b>le même</b> octet du clair :</p>
          <p style="margin-top:6px"><code>C_(i-1)[j] XOR= Δ  ⟹  P_i[j] XOR= Δ</code></p>
          <p style="margin-top:6px">On ne <b>lit</b> pas le clair, on le <b>force</b>.</p></div>
        </td>
      </tr></table>
    """),

    # 4. Modèle de menace + oracle
    _slide(f"""
      <div class="kicker">LA FAILLE</div>
      <h1 class="t">L'oracle de padding</h1>
      <table class="lay"><tr>
        <td style="width:50%"><div class="card"><h3>L'attaquant</h3>
          <p>Possède : un chiffré (IV, C1…Cn) + l'accès à l'oracle.<br/>
          Ignore : la clé, le clair, la valeur intermédiaire.</p></div></td>
        <td style="width:50%"><div class="card"><h3>L'oracle (1 bit)</h3>
          <p><code>POST /oracle → 200</code> (valide) / <code>403</code> (invalide).
          Jamais le clair, jamais la cause.</p></div></td>
      </tr></table>
      <p style="margin-top:12px" class="sm"><b>Un oracle</b> = toute différence observable :
      message d'erreur, code HTTP, ou même <b>temps de réponse</b> (oracle temporel).
      Interface unique <code>query(iv, ct) → bool</code> : local ou HTTP, identique.</p>
    """),

    # 5. Principe de l'attaque
    _slide(f"""
      <div class="kicker">PRINCIPE</div>
      <h1 class="t">Récupérer la valeur intermédiaire</h1>
      <table class="lay"><tr>
        <td style="width:48%">
          <p><code>I = D_k(C)</code> ne dépend <b>que de C</b>. On falsifie C' :
          <code>P' = I XOR C'</code>.</p>
          <pre>cherche C'[15] tq padding valide
=> P'[15] = 0x01
=> I[15] = C'[15] XOR 0x01</pre>
          <p class="sm">Octet par octet (<code>02 02</code>, <code>03 03 03</code>…),
          puis <code>P = I XOR C_(i-1)</code>.</p>
        </td>
        <td style="width:52%">
          <pre>  C' (falsifié)   C (cible)
  [.. .. C'15]    [   C   ]
                     | D_k
                     v
                  I = D_k(C)
          +--> XOR <--+
               |
               v
          P' = I XOR C'
          padding valide ? --> oracle</pre>
        </td>
      </tr></table>
    """),

    # 6. Exemple numérique réel
    _slide(f"""
      <div class="kicker">EXEMPLE RÉEL</div>
      <h1 class="t">Un octet, pas à pas</h1>
      <pre>Message  = "ATTACK AT DAWN!!"      (chiffré, clé inconnue de l'attaque)
IV       = 0f1e2d3c4b5a69788796a5b4c3d2e1f0
C1       = 1ab7c9bf86f839d8a4d56544bbfe93f9   (bloc cible)

Recherche de C'[15] : une seule valeur acceptée -> C'[15] = d0
   I1[15] = d0 XOR 01 = d1
   P1[15] = I1[15] XOR IV[15] = d1 XOR f0 = 21 = '!'

... en répétant sur 16 positions :
   P1 = I1 XOR IV = "ATTACK AT DAWN!!"   <-- retrouvé sans la clé</pre>
      <p class="sm muted">Piège levé : un faux positif (padding <code>02 02</code>
      accidentel) est écarté en perturbant l'octet voisin.</p>
    """),

    # 7. Démonstration
    _slide(f"""
      <div class="kicker">DÉMONSTRATION</div>
      <h1 class="t">L'attaque en direct</h1>
      <pre>python demo/demo_cli.py --mode local --message "Message secret EMSI"</pre>
      <ul>
        <li>clé / IV <b>aléatoires</b>, générés à l'instant ;</li>
        <li>l'attaque ne reçoit que l'<b>oracle</b>, l'IV et le chiffré ;</li>
        <li>le clair se <b>remplit octet par octet</b> sous nos yeux ;</li>
        <li>compteur d'appels + temps affichés en direct.</li>
      </ul>
      <p style="margin-top:6px"><b>Clôture :</b> clair récupéré, identique à
      l'original — <b>la clé n'a jamais quitté la victime</b>.</p>
    """),

    # 8. Résultats
    _slide(f"""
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
          <p class="sm muted" style="margin-top:8px">81 tests verts · attaque
          sans la clé (invariant vérifié).</p>
        </td>
        <td style="width:42%; text-align:center">
          <div class="stat"><div class="n">~128</div>
          <div class="l">appels à l'oracle par octet</div></div>
          <p class="muted sm" style="margin-top:14px">Linéaire en la taille du
          chiffré.<br/><b>Indépendant de la clé.</b></p>
        </td>
      </tr></table>
    """),

    # 9. Contre-mesures (+ impact)
    _slide(f"""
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
      <p style="margin-top:10px" class="sm"><b>1 et 2 suppriment la cause ; 3 colmate le canal.</b>
      Lignée réelle : BEAST (2011), Lucky Thirteen (2013), POODLE (2014) →
      <b>TLS 1.3</b> supprime CBC et impose l'AEAD.</p>
    """),

    # 10. Conclusion + questions
    _slide(f"""
      <div class="kicker">CONCLUSION</div>
      <h1 class="t">Ce qu'il faut retenir</h1>
      <p class="big" style="font-size:24pt; margin:8px 0 14px 0">
      Chiffrer ne suffit pas : il faut <span style="color:{VERTC}">authentifier</span>,
      et dans le bon ordre.</p>
      <ul>
        <li>Un seul bit de fuite → déchiffrement complet, sans la clé (~128 req./octet).</li>
        <li>La faille est <b>structurelle</b> (mode + protocole), pas dans AES.</li>
        <li><b>Cadre éthique</b> : tout en local, données de test, aucune cible réelle.</li>
      </ul>
      <p style="margin-top:22px; color:{VERTC}; font-weight:bold; font-size:17pt">
      Merci de votre attention — Questions ?</p>
      <p class="sm" style="color:#9fb3d1">Walid BENHACHIMI &amp; Khalil AARABA · EMSI · Honoris United Universities</p>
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
    html = html.translate({
        ord("→"): "->", ord("←"): "<-", ord("·"): ".", ord("⟹"): "=>",
        ord("Δ"): "delta", ord("⊕"): " XOR ", ord("≤"): "<=", ord("‖"): " || ",
    })
    sortie = RACINE / "docs" / "presentation.pdf"
    with open(sortie, "wb") as f:
        res = pisa.CreatePDF(html, dest=f, encoding="utf-8", link_callback=_lien_image)
    if res.err:
        raise RuntimeError(f"échec export ({res.err} erreurs)")
    print(f"Slides écrites : {sortie}  ({sortie.stat().st_size // 1024} Kio, "
          f"{len(SLIDES)} slides)")


if __name__ == "__main__":
    main()
