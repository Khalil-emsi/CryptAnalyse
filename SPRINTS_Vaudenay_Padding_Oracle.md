# Projet de Cryptanalyse — Oracle de padding CBC : attaque de Vaudenay

> **Sujet 15** — BENHACHIMI Walid & AARABA Khalil
> Document de pilotage (sprints) destiné à **Claude Code** pour réaliser le projet pas à pas.

---

## 0. Contexte & objectif pédagogique

Ce projet implémente et démontre l'**attaque par oracle de padding** publiée par **Serge Vaudenay (EUROCRYPT 2002)** contre le mode d'opération **CBC** utilisé avec le padding **PKCS#7**.

L'objectif est de montrer qu'un attaquant **sans connaître la clé** peut **déchiffrer intégralement** un message, uniquement en observant si le déchiffrement produit un **padding valide ou invalide** (l'« oracle »).

Le livrable final comprend :
1. Une implémentation chiffrement/déchiffrement **AES-CBC + PKCS#7**.
2. Un **serveur/oracle vulnérable** qui ne révèle qu'un bit : *padding valide ?*
3. L'**attaque de Vaudenay** qui récupère le clair en interrogeant l'oracle.
4. Une **démonstration** visuelle (octet par octet) et des **tests** de validation.
5. Un **rapport** et un support de **soutenance**.

> ⚠️ **Cadre éthique** : code purement académique, exécuté en local sur des données de test. Aucune cible réelle, aucun service tiers. À mentionner explicitement dans le rapport.

---

## 1. Pile technique recommandée

| Élément | Choix | Justification |
|---|---|---|
| Langage | **Python 3.11+** | Rapide à écrire, lisible pour une soutenance, écosystème crypto mûr |
| Primitive AES | `cryptography` (ou `pycryptodome`) | AES-128 en mode CBC/ECB bas niveau pour le bloc |
| Padding | **Implémenté à la main** (PKCS#7) | C'est le cœur pédagogique : ne pas déléguer à la lib |
| Serveur oracle | `Flask` *ou* oracle local (fonction) | Deux modes : local (rapide) et HTTP (réaliste) |
| Tests | `pytest` | Validation automatisée |
| CLI / affichage | `rich` / `argparse` | Démo lisible octet par octet |
| Rapport | Markdown → PDF | Rendu propre |

> Claude Code peut proposer un autre langage (Go, Rust…) si justifié, mais **Python est le défaut**. Garder l'attaque **indépendante de l'implémentation** de l'oracle (interface claire).

---

## 2. Rappel théorique (à respecter dans le code)

**Déchiffrement CBC**, pour un bloc `i` de taille `B` (16 octets en AES) :

```
P_i = D_k(C_i) XOR C_{i-1}
```

On pose **la valeur intermédiaire** `I_i = D_k(C_i)` (inconnue, dépend de la clé). Donc :

```
P_i = I_i XOR C_{i-1}
```

**Padding PKCS#7** : le dernier bloc se termine par `n` octets valant tous `n` (n ∈ [1, B]).

**Idée de l'attaque** : l'attaquant contrôle `C_{i-1}` (bloc précédent, qu'il falsifie, noté `C'`). Pour un bloc cible `C_i`, il cherche l'octet `C'[B-1]` qui rend le padding valide → cela force `P'[B-1] = 0x01`. Il en déduit :

```
I_i[B-1] = C'[B-1] XOR 0x01
```

Puis, octet par octet (de droite à gauche), en forçant successivement un padding `0x02 0x02`, `0x03 0x03 0x03`, … il récupère **tout** `I_i`, et enfin le vrai clair :

```
P_i = I_i XOR C_{i-1}^{original}
```

**Piège à gérer** : faux positif sur le dernier octet (le padding `0x01` peut être « accidentellement » valide si l'avant-dernier octet vaut déjà `0x02`, etc.). → Vérifier en modifiant aussi l'octet précédent.

---

## 3. Architecture cible du dépôt

```
vaudenay-padding-oracle/
├── README.md
├── requirements.txt
├── src/
│   ├── crypto/
│   │   ├── padding.py        # PKCS#7 pad / unpad + validation
│   │   └── aes_cbc.py        # chiffrement/déchiffrement AES-CBC
│   ├── oracle/
│   │   ├── local_oracle.py   # oracle en mémoire (fonction)
│   │   └── http_oracle.py    # serveur Flask vulnérable
│   └── attack/
│       ├── decrypt_block.py  # attaque sur UN bloc
│       └── attack.py         # attaque complète multi-blocs
├── demo/
│   └── demo_cli.py           # démonstration octet par octet
├── tests/
│   ├── test_padding.py
│   ├── test_aes_cbc.py
│   └── test_attack.py
└── docs/
    ├── rapport.md
    └── soutenance.md
```

---

## 4. Plan de sprints

> Chaque sprint = **objectif**, **tâches**, **livrables**, **critères d'acceptation**.
> Claude Code doit terminer un sprint (tests verts) avant de passer au suivant.

---

### 🟦 Sprint 0 — Mise en place du projet
**Objectif** : squelette fonctionnel, environnement reproductible.

**Tâches**
- Initialiser le dépôt Git, créer l'arborescence de la section 3.
- `requirements.txt` (`cryptography`, `flask`, `pytest`, `rich`).
- `README.md` : titre, auteurs (Walid & Khalil), sujet, avertissement éthique, commandes d'installation/lancement.
- Configurer `pytest` (dossier `tests/`).

**Livrables** : dépôt installable (`pip install -r requirements.txt`), `pytest` s'exécute (0 test ou tests vides).

**Critères d'acceptation** : `python -c "import cryptography"` OK ; structure conforme.

---

### 🟦 Sprint 1 — Primitives : PKCS#7 + AES-CBC
**Objectif** : chiffrer/déchiffrer correctement, padding maison.

**Tâches**
- `padding.py` :
  - `pkcs7_pad(data: bytes, block_size=16) -> bytes`
  - `pkcs7_unpad(data: bytes, block_size=16) -> bytes` (lève une exception si invalide)
  - `is_padding_valid(data: bytes, block_size=16) -> bool`
- `aes_cbc.py` :
  - `encrypt(key, iv, plaintext) -> ciphertext` (pad puis AES-CBC)
  - `decrypt(key, iv, ciphertext) -> plaintext` (AES-CBC puis unpad)
  - Utiliser AES **bloc par bloc** (mode ECB de la lib) **OU** le CBC de la lib pour la partie non attaquée — mais garder le padding **manuel**.

**Livrables** : `tests/test_padding.py`, `tests/test_aes_cbc.py`.

**Critères d'acceptation**
- Aller-retour : `decrypt(key, iv, encrypt(key, iv, m)) == m` pour des messages de tailles variées (0, 1, 15, 16, 17, 100 octets).
- Cas de padding invalides correctement rejetés (`0x00`, longueur > bloc, octets incohérents).

---

### 🟦 Sprint 2 — L'oracle de padding (service vulnérable)
**Objectif** : exposer **uniquement** le bit « padding valide ? ».

**Tâches**
- `local_oracle.py` : classe `PaddingOracle` avec `query(iv, ciphertext) -> bool`. Compteur d'appels (`.calls`).
- `http_oracle.py` : serveur Flask, endpoint `POST /oracle` recevant `iv` + `ciphertext` (hex/base64), renvoyant **200 si padding valide**, **403/400 sinon** — sans jamais renvoyer le clair ni le message d'erreur détaillé.
- Interface commune `query(iv, ct) -> bool` pour que l'attaque ignore le transport (local vs HTTP).

**Livrables** : oracle local + oracle HTTP, interface unifiée.

**Critères d'acceptation** : l'oracle renvoie `True` pour un chiffré légitime, `False` après falsification d'un octet du bloc précédent (dans la majorité des cas).

> 🔒 L'oracle **ne doit pas** distinguer « padding invalide » de « déchiffrement incohérent » autrement que par le bit de validité — c'est tout l'intérêt.

---

### 🟦 Sprint 3 — Attaque sur un seul bloc
**Objectif** : récupérer `I_i` puis `P_i` d'un bloc, via l'oracle.

**Tâches**
- `decrypt_block.py` : `recover_intermediate(oracle, c_prev, c_target, block_size=16) -> bytes`
  - Boucle octet par octet, de droite à gauche.
  - Pour la position `k` (padding visé `pad = B-k`), brute-force sur `C'[k]` (0..255) jusqu'à padding valide.
  - **Gérer le faux positif** du dernier octet (modifier `C'[B-2]` et re-tester).
  - Reconstituer `C'` pour les octets déjà connus afin de forcer la bonne valeur de padding.
- `decrypt_one_block(oracle, c_prev, c_target) -> plaintext_block = I XOR c_prev`.

**Livrables** : fonction d'attaque sur un bloc + test dédié.

**Critères d'acceptation** : pour un bloc chiffré connu, le clair récupéré par l'attaque est **identique** au clair réel (clé jamais utilisée dans l'attaque).

---

### 🟦 Sprint 4 — Attaque complète (multi-blocs)
**Objectif** : déchiffrer un message entier.

**Tâches**
- `attack.py` : `attack(oracle, iv, ciphertext) -> plaintext`
  - Découper en blocs ; pour chaque bloc cible `C_i`, utiliser `C_{i-1}` (ou `IV` pour le 1er bloc) comme bloc précédent.
  - Concaténer les clairs, retirer le padding PKCS#7 final.
  - Mesurer le **nombre d'appels à l'oracle** (statistique pour le rapport : ~128 appels/octet en moyenne, ≤ 256·B par bloc).

**Livrables** : attaque bout-en-bout + `tests/test_attack.py`.

**Critères d'acceptation**
- Message multi-blocs (ex. ≥ 3 blocs) entièrement récupéré sans la clé.
- Fonctionne via l'oracle **local** et via l'oracle **HTTP**.

---

### 🟦 Sprint 5 — Démonstration & visualisation
**Objectif** : rendre l'attaque lisible pour la soutenance.

**Tâches**
- `demo_cli.py` (avec `rich`) :
  - Affiche en temps réel la progression **octet par octet** (valeur intermédiaire trouvée, clair partiel se remplissant).
  - Affiche le nombre d'appels à l'oracle et le temps écoulé.
  - Argument `--mode local|http`, `--message "..."`.
- Un scénario « clé en main » : génère une clé/IV aléatoires, chiffre un message secret, puis lance l'attaque **sans** passer la clé à l'attaquant.

**Livrables** : démo exécutable en une commande.

**Critères d'acceptation** : `python demo/demo_cli.py --message "Message secret EMSI"` affiche la récupération progressive puis le clair complet.

---

### 🟦 Sprint 6 — Tests, robustesse & bench
**Objectif** : fiabiliser et quantifier.

**Tâches**
- Couverture `pytest` sur padding, AES-CBC, attaque (messages de longueurs variées, blocs partiels, faux positifs).
- Tests de **cas limites** : message d'un seul bloc, padding complet (16 octets), octet du padding = `0x02` provoquant un faux positif.
- Petit **benchmark** : appels oracle moyens par octet, total, temps.

**Livrables** : suite de tests verte + tableau de perf pour le rapport.

**Critères d'acceptation** : `pytest` 100 % vert ; mesures de complexité reproductibles.

---

### 🟦 Sprint 7 — Rapport & soutenance
**Objectif** : documentation académique.

**Tâches**
- `docs/rapport.md` :
  - Introduction (CBC, PKCS#7, menace).
  - Principe mathématique de l'attaque (reprendre section 2, avec schéma XOR).
  - Architecture logicielle, choix techniques.
  - Résultats : captures de la démo, tableau de complexité (nb d'appels).
  - **Contre-mesures** : MAC-then-encrypt vs Encrypt-then-MAC, AEAD (AES-GCM), messages d'erreur constants, temps constant.
  - Conclusion + cadre éthique.
- `docs/soutenance.md` : plan d'exposé (10–15 min) + points de démo live.

**Livrables** : rapport + support de soutenance ; `rapport.md` exporté en PDF.

**Critères d'acceptation** : rapport complet, reproductible, avec section contre-mesures argumentée.

---

## 5. Instructions d'exécution pour Claude Code

1. **Travailler sprint par sprint**, dans l'ordre. Ne pas démarrer un sprint sans que les tests du précédent soient verts.
2. Après chaque sprint : commit Git avec un message clair (`feat(sprint-3): attaque sur un bloc`).
3. Écrire les **tests en même temps** que le code (pas à la fin).
4. Le module **`attack/`** ne doit **jamais** importer la clé : il ne connaît que l'oracle, l'IV et le chiffré.
5. Commenter le code en français ; nommer les variables selon la section 2 (`c_prev`, `I`, `pad`…).
6. En cas de choix d'implémentation non trivial, documenter brièvement dans le code et dans `rapport.md`.
7. Fournir à la fin une commande unique de démonstration reproductible.

---

## 6. Définition de « terminé » (Definition of Done)

- [ ] AES-CBC + PKCS#7 maison, aller-retour correct.
- [ ] Oracle local **et** HTTP ne révélant qu'un bit.
- [ ] Attaque récupérant un message multi-blocs **sans la clé**.
- [ ] Démo CLI octet par octet.
- [ ] `pytest` 100 % vert + benchmark des appels oracle.
- [ ] Rapport + soutenance avec section contre-mesures.
- [ ] README reproductible, avertissement éthique présent.
