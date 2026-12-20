# Oracle de padding CBC — Attaque de Vaudenay

> **Sujet 15 — Projet de Cryptanalyse**
> **Réalisé par :** Walid BENHACHIMI & Khalil AARABA
> **EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities**

Implémentation pédagogique de l'**attaque par oracle de padding** publiée par
**Serge Vaudenay (EUROCRYPT 2002)** contre le mode **CBC** utilisé avec le
padding **PKCS#7**.

L'attaque démontre qu'un adversaire **qui ne connaît pas la clé** peut
déchiffrer intégralement un message, en n'observant qu'**un seul bit**
d'information par requête : *le padding est-il valide ?*

---

## ⚠️ Cadre éthique

Ce code est **strictement académique**. Il s'exécute **en local**, sur des
données de test générées par le projet lui-même. Il ne vise **aucune cible
réelle** et n'interroge **aucun service tiers**. L'oracle HTTP fourni est un
serveur volontairement vulnérable, écrit pour la démonstration, et destiné à
être lancé sur `127.0.0.1` uniquement.

---

## Structure du dépôt

```
.
├── README.md
├── requirements.txt
├── pyproject.toml            # configuration pytest
├── src/
│   ├── crypto/
│   │   ├── padding.py        # PKCS#7 pad / unpad / validation (fait main)
│   │   └── aes_cbc.py        # chiffrement / déchiffrement AES-CBC
│   ├── oracle/
│   │   ├── local_oracle.py   # oracle en mémoire
│   │   └── http_oracle.py    # serveur Flask vulnérable
│   └── attack/
│       ├── decrypt_block.py  # attaque sur UN bloc
│       └── attack.py         # attaque complète multi-blocs
├── demo/
│   └── demo_cli.py           # démonstration octet par octet
├── tests/                    # suite pytest
└── docs/
    ├── rapport.md
    └── soutenance.md
```

---

## Installation

Le projet est autonome : l'environnement virtuel vit **dans le dossier du
projet** (`.venv/`).

```bash
# Depuis la racine du dépôt
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Lancer les tests

```bash
python -m pytest
```

## Lancer la démonstration

```bash
# Oracle local (en mémoire) — rapide
python demo/demo_cli.py --mode local --message "Message secret EMSI"

# Oracle HTTP (serveur Flask vulnérable) — réaliste
python demo/demo_cli.py --mode http --message "Message secret EMSI"
```

## Benchmark

```bash
python demo/benchmark.py        # écrit docs/benchmark.md
```

## Rapport & soutenance

- [docs/rapport.md](docs/rapport.md) — rapport académique complet (principe,
  architecture, résultats, contre-mesures, éthique).
- [docs/soutenance.md](docs/soutenance.md) — plan d'exposé 10–15 min + démo.

Génération des livrables PDF (pur Python, hors-ligne) :

```bash
python docs/export_pdf.py docs/rapport.md docs/soutenance.md  # rapport.pdf (page
                                                              # de garde + logos)
python docs/make_slides.py                                    # presentation.pdf
                                                              # (13 slides 16:9)
```

Les logos EMSI et Honoris (page de garde du rapport, slide de titre) sont dans
[docs/assets/](docs/assets/). Les PDF sont des artefacts régénérables (ignorés
par Git).

Coût mesuré (oracle local) : **~120–140 appels à l'oracle par octet de
chiffré** (attendu ~128), indépendant de la clé. Détail dans
[docs/benchmark.md](docs/benchmark.md).

---

## État d'avancement (sprints)

| Sprint | Objet | État |
|---|---|---|
| 0 | Mise en place du projet | ✅ |
| 1 | Primitives PKCS#7 + AES-CBC | ✅ |
| 2 | Oracle de padding (local + HTTP) | ✅ |
| 3 | Attaque sur un bloc | ✅ |
| 4 | Attaque complète multi-blocs | ✅ |
| 5 | Démonstration & visualisation | ✅ |
| 6 | Tests, robustesse & benchmark | ✅ |
| 7 | Rapport & soutenance | ✅ |

---

## Référence

Serge Vaudenay, *Security Flaws Induced by CBC Padding — Applications to SSL,
IPSEC, WTLS...*, EUROCRYPT 2002, LNCS 2332, pp. 534–545.
