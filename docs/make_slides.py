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
    _title(),

    # 2. Plan
    _slide(f"""
      <div class="kicker">DÉROULÉ</div>
      <h1 class="t">Plan de la présentation</h1>
      <table class="lay"><tr>
        <td style="width:50%"><ul>
          <li><b>Contexte</b> — chiffrer n'est pas sécuriser</li>
          <li><b>Rappels</b> — CBC, PKCS#7, malléabilité</li>
          <li><b>Modèle de menace</b> &amp; l'oracle</li>
          <li><b>Le principe</b> de l'attaque</li>
          <li><b>Exemple numérique</b> complet</li>
        </ul></td>
        <td style="width:50%"><ul>
          <li><b>Algorithme</b> &amp; faux positif</li>
          <li><b>Démonstration</b> live</li>
          <li><b>Résultats</b> &amp; complexité</li>
          <li><b>Impact réel</b> &amp; contre-mesures</li>
          <li><b>Conclusion</b> &amp; éthique</li>
        </ul></td>
      </tr></table>
    """),

    # 3. Contexte
    _slide(f"""
      <div class="kicker">CONTEXTE</div>
      <h1 class="t">Le chiffrement par blocs est partout</h1>
      <p>AES chiffre des blocs de <b>128 bits</b>. Pour un message de taille
      quelconque, on l'emploie dans un <b>mode d'opération</b> (CBC) et l'on
      complète le dernier bloc par un <b>bourrage</b> (PKCS#7).</p>
      <table class="lay" style="margin-top:12px"><tr>
        <td style="width:50%"><div class="card"><h3>Omniprésent</h3>
          <p>TLS, VPN/IPSEC, cookies, chiffrement de disque, bases de données…</p></div></td>
        <td style="width:50%"><div class="card"><h3>La cible de Vaudenay</h3>
          <p>La combinaison <b>CBC + PKCS#7</b>, au cœur de SSL/TLS pendant 15 ans.</p></div></td>
      </tr></table>
    """),

    # 4. Confidentialité != intégrité
    _slide(f"""
      <div class="kicker">LE PROBLÈME</div>
      <h1 class="t">Chiffrer n'est pas sécuriser</h1>
      <p>Le chiffrement assure la <b>confidentialité</b> (on ne peut pas lire).
      Il n'assure ni l'<b>intégrité</b> (détecter une modification) ni
      l'<b>authenticité</b> (garantir l'origine).</p>
      <p class="big" style="font-size:24pt; margin:16px 0; color:{VERT}">
      « Ce padding est-il correct ? » — un seul bit, et tout s'effondre.</p>
      <p class="muted">Serge Vaudenay, 2002. Descendants : BEAST, Lucky Thirteen, POODLE.</p>
    """),

    # 5. CBC chiffrement / déchiffrement
    _slide(f"""
      <div class="kicker">RAPPELS (1/3)</div>
      <h1 class="t">Le mode CBC</h1>
      <table class="lay"><tr>
        <td style="width:50%">
          <p><b>Chiffrement</b> (chaînage par XOR) :</p>
          <pre>C_0 = IV
C_i = E_k( P_i XOR C_(i-1) )</pre>
        </td>
        <td style="width:50%">
          <p><b>Déchiffrement</b> :</p>
          <pre>P_i = D_k(C_i) XOR C_(i-1)</pre>
          <p class="sm muted">Le bloc clair dépend du bloc chiffré précédent.</p>
        </td>
      </tr></table>
      <pre style="margin-top:6px">P1      P2      P3
 |       |       |
IV->XOR  +->XOR  +->XOR      (chaque bloc melange le precedent)
 |       |       |
E_k     E_k     E_k
 |       |       |
C1 -----+ C2 ---+ C3</pre>
    """),

    # 6. PKCS7
    _slide(f"""
      <div class="kicker">RAPPELS (2/3)</div>
      <h1 class="t">Le bourrage PKCS#7</h1>
      <table class="lay"><tr>
        <td style="width:52%">
          <p><b>p</b> octets manquants → on ajoute <b>p</b> octets valant tous <b>p</b>.</p>
          <table class="data" style="margin-top:8px">
            <tr><th>Octets utiles</th><th>Bourrage</th></tr>
            <tr><td>15</td><td><code>01</code></td></tr>
            <tr><td>14</td><td><code>02 02</code></td></tr>
            <tr><td>13</td><td><code>03 03 03</code></td></tr>
            <tr><td>0 (bloc plein)</td><td><code>10 × 16</code></td></tr>
          </table>
        </td>
        <td style="width:48%">
          <div class="card"><h3>Toujours présent</h3>
          <p>Si le message est déjà aligné, on ajoute un <b>bloc entier</b>.
          Le retrait n'est jamais ambigu.</p></div>
          <p class="sm muted" style="margin-top:10px">La réception <b>vérifie</b> ce
          bourrage avant de le retirer — c'est ce test qui fuit.</p>
        </td>
      </tr></table>
    """),

    # 7. Malléabilité
    _slide(f"""
      <div class="kicker">RAPPELS (3/3)</div>
      <h1 class="t">CBC est malléable</h1>
      <p>Puisque <code>P_i = I_i XOR C_(i-1)</code>, modifier un octet du bloc
      précédent modifie <b>exactement</b> le même octet du clair :</p>
      <pre>C_(i-1)[j]  XOR= Δ     ⟹     P_i[j]  XOR= Δ</pre>
      <p>L'attaquant ne <b>lit</b> pas le clair, mais il peut le <b>forcer</b>
      octet par octet — donc fabriquer à volonté des bourrages valides ou non.</p>
      <p class="muted sm">(Le bloc P_(i-1), lui, est détruit — mais l'attaque s'en moque.)</p>
    """),

    # 8. Modèle de menace
    _slide(f"""
      <div class="kicker">HYPOTHÈSES</div>
      <h1 class="t">Modèle de menace</h1>
      <table class="lay"><tr>
        <td style="width:50%"><div class="card"><h3>L'attaquant possède</h3>
          <p>• un chiffré intercepté (IV, C1…Cn)<br/>
             • l'accès à l'<b>oracle</b> de padding</p></div></td>
        <td style="width:50%"><div class="card"><h3>Il ne connaît PAS</h3>
          <p>• la clé k<br/>• le clair<br/>• la valeur intermédiaire I</p></div></td>
      </tr></table>
      <p style="margin-top:12px"><b>But :</b> récupérer le clair complet. <b>Un oracle</b> =
      toute différence observable : erreur, code HTTP, ou même <b>temps de réponse</b>.</p>
    """),

    # 9. L'oracle
    _slide(f"""
      <div class="kicker">LA FAILLE</div>
      <h1 class="t">L'oracle de padding</h1>
      <p>Notre oracle détient la clé et n'expose qu'<b>un bit</b> :</p>
      <pre>POST /oracle  {{ iv, ciphertext }}
   -> 200   padding valide
   -> 403   padding invalide</pre>
      <table class="lay" style="margin-top:6px"><tr>
        <td style="width:50%"><div class="card"><h3>Fuite minimale</h3>
          <p>Jamais le clair, jamais la cause de l'échec.</p></div></td>
        <td style="width:50%"><div class="card"><h3>Transport transparent</h3>
          <p>Interface <code>query(iv, ct) → bool</code> : local ou HTTP, identique.</p></div></td>
      </tr></table>
    """),

    # 10. Valeur intermédiaire
    _slide(f"""
      <div class="kicker">PRINCIPE (1/3)</div>
      <h1 class="t">La valeur intermédiaire</h1>
      <p>On pose <code>I = D_k(C)</code>. Elle <b>ne dépend que de C</b> et de la
      clé — <b>pas</b> du bloc précédent. L'attaquant peut donc le falsifier :</p>
      <pre>P' = I XOR C'          (C' choisi par l'attaquant)</pre>
      <p>En cherchant le <code>C'[15]</code> qui rend le padding valide, il force
      <code>P'[15] = 0x01</code>, d'où :</p>
      <pre>I[15] = C'[15] XOR 0x01</pre>
      <p class="muted sm">Un octet de I trouvé, sans la clé. Au pire 256 essais, 128 en moyenne.</p>
    """),

    # 11. Récupération dernier octet + schéma
    _slide(f"""
      <div class="kicker">PRINCIPE (2/3)</div>
      <h1 class="t">Forcer un padding valide</h1>
      <table class="lay"><tr>
        <td style="width:46%">
          <p>On essaie <code>C'[15]</code> = 00, 01, … jusqu'à ce que
          l'oracle accepte. Alors <code>P'[15] = 0x01</code>.</p>
          <p class="sm">Puis on remonte : <code>0x02 0x02</code>,
          <code>0x03 0x03 0x03</code>…</p>
        </td>
        <td style="width:54%">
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

    # 12. Exemple numérique (worked, real)
    _slide(f"""
      <div class="kicker">PRINCIPE (3/3) — EXEMPLE RÉEL</div>
      <h1 class="t">Un octet, pas à pas</h1>
      <pre>Message  = "ATTACK AT DAWN!!"      (chiffré, clé inconnue de l'attaque)
IV       = 0f1e2d3c4b5a69788796a5b4c3d2e1f0
C1       = 1ab7c9bf86f839d8a4d56544bbfe93f9   (bloc cible)

Recherche de C'[15] : une seule valeur acceptée -> C'[15] = d0
   I1[15] = d0 XOR 01 = d1
   P1[15] = I1[15] XOR IV[15] = d1 XOR f0 = 21 = '!'

... en répétant sur 16 positions :
   P1 = I1 XOR IV = "ATTACK AT DAWN!!"   <-- retrouvé sans la clé</pre>
    """),

    # 13. Octet par octet (formules)
    _slide(f"""
      <div class="kicker">GÉNÉRALISATION</div>
      <h1 class="t">De l'octet au message</h1>
      <table class="lay"><tr>
        <td style="width:50%">
          <p>Pour la position k (padding visé <code>pad = B-k</code>) :</p>
          <pre>pour j > k : C'[j] = I[j] XOR pad
brute-force C'[k]
I[k] = C'[k] XOR pad</pre>
          <p>Puis le vrai clair : <code>P = I XOR C_(i-1)</code>.</p>
        </td>
        <td style="width:50%">
          <div class="card"><h3>Du bloc au message</h3>
          <p>On répète sur chaque bloc Ci avec C(i-1) (ou l'IV) comme chaînage,
          puis on retire le bourrage final.</p></div>
          <p class="sm muted" style="margin-top:8px">Blocs indépendants →
          attaque parallélisable.</p>
        </td>
      </tr></table>
    """),

    # 14. Faux positif
    _slide(f"""
      <div class="kicker">RIGUEUR</div>
      <h1 class="t">Le piège du faux positif</h1>
      <p>En visant <code>0x01</code>, l'oracle peut valider un padding
      <b>accidentellement</b> plus long (ex. <code>0x02 0x02</code>) — si
      l'octet voisin déchiffré vaut déjà <code>0x02</code>.</p>
      <div class="card" style="margin-top:10px"><h3>Comment on le lève</h3>
      <p>On <b>perturbe l'octet voisin</b> <code>C'[14]</code> et on re-teste :
      un vrai padding de longueur 1 reste valide ; un faux positif tombe.</p></div>
      <p class="muted sm" style="margin-top:8px">Testé de façon déterministe
      (bloc forcé avec I[14] = 0x02).</p>
    """),

    # 15. Algorithme
    _slide(f"""
      <div class="kicker">SYNTHÈSE</div>
      <h1 class="t">L'algorithme</h1>
      <pre>pour k de 15 à 0 :
    pad = 16 - k
    pour j > k : C'[j] = I[j] XOR pad          # forcer les octets connus
    pour candidat de 0 à 255 :
        C'[k] = candidat
        si oracle(C', C) valide :
            si k==0 ou CONFIRMER(C', k) :       # lever le faux positif
                I[k] = candidat XOR pad ; suivant
P = I XOR bloc_precedent                        # le vrai clair</pre>
    """),

    # 16. Architecture
    _slide(f"""
      <div class="kicker">IMPLÉMENTATION</div>
      <h1 class="t">Architecture logicielle</h1>
      <table class="lay"><tr>
        <td style="width:34%"><div class="card"><h3>crypto/</h3>
          <p>PKCS#7 + AES-CBC faits main</p></div></td>
        <td style="width:33%"><div class="card"><h3>oracle/</h3>
          <p>local + HTTP, un seul bit</p></div></td>
        <td style="width:33%"><div class="card"><h3>attack/</h3>
          <p>un bloc → multi-blocs</p></div></td>
      </tr></table>
      <p style="margin-top:12px"><b>Invariant de sécurité :</b> le module
      <code>attack/</code> n'importe <b>jamais</b> la clé — un test inspecte le
      code source pour le garantir.</p>
      <p class="sm muted">81 tests pytest, tous verts. CBC maison conforme au CBC de référence.</p>
    """),

    # 17. Démo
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

    # 18. Résultats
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
        </td>
        <td style="width:42%; text-align:center">
          <div class="stat"><div class="n">~128</div>
          <div class="l">appels à l'oracle par octet</div></div>
          <p class="muted sm" style="margin-top:14px">Linéaire en la taille du
          chiffré.<br/><b>Indépendant de la clé.</b></p>
        </td>
      </tr></table>
    """),

    # 19. Impact réel (timeline)
    _slide(f"""
      <div class="kicker">IMPACT RÉEL</div>
      <h1 class="t">Une lignée d'attaques</h1>
      <table class="lay tl">
        <tr><td class="yr">2002</td><td class="ev"><b>Vaudenay</b> — le principe, contre SSL/IPSEC/WTLS</td></tr>
        <tr><td class="yr">2010</td><td class="ev">Attaques web pratiques (ASP.NET) — cookies, jetons</td></tr>
        <tr><td class="yr">2011</td><td class="ev"><b>BEAST</b> — IV prévisibles en CBC (TLS 1.0)</td></tr>
        <tr><td class="yr">2013</td><td class="ev"><b>Lucky Thirteen</b> — oracle <b>temporel</b></td></tr>
        <tr><td class="yr">2014</td><td class="ev"><b>POODLE</b> — repli forcé vers SSL 3.0</td></tr>
        <tr><td class="yr">2018</td><td class="ev"><b>TLS 1.3</b> supprime CBC, impose l'AEAD</td></tr>
      </table>
      <p class="sm muted" style="margin-top:6px">À chaque fois : AES n'est pas cassé — c'est la
      <b>composition</b> qui cède.</p>
    """),

    # 20. Contre-mesures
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
      <p style="margin-top:12px"><b>1 et 2 suppriment la cause ; 3 colmate le canal.</b>
      En pratique : préférer un AEAD.</p>
    """),

    # 21. Conclusion
    _slide(f"""
      <div class="kicker">CONCLUSION</div>
      <h1 class="t">Ce qu'il faut retenir</h1>
      <p class="big" style="font-size:25pt; margin:8px 0 16px 0">
      Chiffrer ne suffit pas : il faut <span style="color:{VERTC}">authentifier</span>,
      et dans le bon ordre.</p>
      <ul>
        <li>Un seul bit de fuite → déchiffrement complet, sans la clé.</li>
        <li>Coût linéaire (~128 requêtes/octet), reproductible, 81 tests verts.</li>
        <li>La faille est <b>structurelle</b> (mode + protocole), pas dans AES.</li>
        <li><b>Cadre éthique</b> : tout en local, données de test, aucune cible réelle.</li>
      </ul>
    """, cls="section-slide"),

    # 22. Merci
    _slide(f"""
      <div style="text-align:center; margin-top:2.2cm">
        <div class="kicker" style="color:{VERTC}">MERCI DE VOTRE ATTENTION</div>
        <h1 class="t" style="color:#fff; font-size:34pt">Questions ?</h1>
        <p style="color:#cadcfc; margin-top:18px">Walid BENHACHIMI &amp; Khalil AARABA</p>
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
