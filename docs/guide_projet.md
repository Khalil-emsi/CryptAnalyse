# Comprendre et présenter le projet — Guide complet

**Projet de Cryptanalyse — Sujet 15** · Walid BENHACHIMI & Khalil AARABA
EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities

> Ce document explique **ce que fait le projet**, **comment nous l'avons
> construit**, et **tout ce qu'il faut pour le comprendre et le présenter à un
> jury**. Il se lit sans connaissance préalable : les notions sont vulgarisées,
> puis approfondies.

---

## 0. À quoi sert ce document

Trois documents accompagnent le projet, du plus court au plus détaillé :

| Document | Pour quoi |
|---|---|
| `fiche_revision.pdf` | Mémo express à réviser juste avant la soutenance. |
| `guide_projet.pdf` *(ce document)* | Tout comprendre et savoir présenter, sans prérequis. |
| `rapport.pdf` / `rapport.tex` | Rapport académique formel, complet et référencé. |

---

## 1. Le projet en clair : qu'avons-nous fait ?

### En une phrase
Nous avons **programmé et démontré une attaque célèbre** (l'attaque de **Serge
Vaudenay**, 2002) qui permet de **lire un message chiffré sans posséder la
clé** — simplement en posant beaucoup de fois à un serveur une question qui ne
rapporte **qu'un seul bit** d'information.

### Le problème de départ (l'analogie)
Imaginez un coffre-fort (le chiffrement) : on croit qu'un message enfermé
dedans est en sécurité. Mais le projet montre que si le destinataire **réagit
visiblement** à chaque tentative — par exemple en disant « ce colis est mal
emballé » ou « ok » — alors un attaquant peut, en bricolant le colis des
milliers de fois et en observant la réaction, **reconstituer le contenu** sans
jamais avoir la combinaison du coffre.

Autrement dit : **chiffrer protège la confidentialité, mais pas l'intégrité.**
Un message chiffré non authentifié peut être manipulé, et la **réaction** de
celui qui le reçoit suffit à le trahir.

### Ce que le projet démontre concrètement
- On chiffre un message avec **AES-CBC + PKCS#7** (le standard historique).
- Un **oracle** (le serveur) répond seulement : « bourrage valide ? oui/non ».
- Notre **attaquant**, qui **n'a pas la clé**, retrouve **tout le texte clair**.
- On **mesure** le coût : ~**128 requêtes par octet**, **linéaire**, et
  **indépendant de la clé**.
- On **explique les contre-mesures** modernes (AEAD, Encrypt-then-MAC…).

---

## 2. Les notions à connaître (vulgarisées puis précises)

### Chiffrement par blocs / AES
**AES** est l'algorithme de chiffrement standard. Il travaille sur des **blocs
de 16 octets** (128 bits). Seul, il ne sait chiffrer **qu'un seul bloc**. Pour
un message plus long, il faut un **mode d'opération** qui enchaîne les blocs.

### Le mode CBC (l'analogie de la chaîne)
**CBC** enchaîne les blocs : avant de chiffrer un bloc, on le **mélange (XOR)**
avec le bloc chiffré précédent. Le tout premier bloc est mélangé avec un
**IV** (vecteur d'initialisation), un bloc public et aléatoire qui amorce la
chaîne.

- Chiffrement : `C_i = E_k(P_i ⊕ C_{i-1})` (avec `C_0 = IV`)
- Déchiffrement : `P_i = D_k(C_i) ⊕ C_{i-1}`

**Conséquence importante (la malléabilité) :** si on modifie un octet du bloc
**chiffré précédent**, on modifie **le même octet** du **clair** déchiffré, de
façon **prévisible**. C'est le levier de l'attaque.

### Le bourrage PKCS#7 (pourquoi il existe)
Un message fait rarement un multiple exact de 16 octets. On **complète** le
dernier bloc : s'il manque `p` octets, on ajoute `p` octets valant tous `p`.

```
… 03 03 03     (il manquait 3 octets)
… 02 02        (il en manquait 2)
… 01           (il en manquait 1)
```

À la réception, on **retire** ce bourrage — et surtout on **vérifie** qu'il est
correct. **C'est cette vérification qui va fuir.**

### La valeur intermédiaire `I` (le cœur)
On appelle `I = D_k(C)` la sortie **brute** du déchiffrement d'un bloc,
**avant** le XOR de chaînage. On a alors `P = I ⊕ C_précédent`.

> **Le point clé :** `I` ne dépend **que** du bloc `C` et de la clé. Il **ne
> dépend pas** du bloc précédent. Donc si l'attaquant **remplace** le bloc
> précédent par un bloc `C'` de son choix, `I` ne bouge pas — seul le résultat
> du XOR change. L'attaquant peut ainsi **fabriquer** le clair qu'il veut, sans
> la clé.

### L'oracle de padding
C'est le serveur (ou tout système) qui **laisse deviner** si le bourrage est
valide. Il n'a pas besoin de le vouloir : un **code HTTP** différent (200 vs
403), un message d'erreur, une exception, ou même un **temps de réponse**
différent suffisent. Un seul **bit** qui fuit, et c'est fini.

---

## 3. Comment marche l'attaque (pas à pas, accessible)

**But : retrouver `I` octet par octet, de droite à gauche, sans la clé.**

### 3.1 L'intuition
L'attaquant envoie `C' ‖ C_cible` : un bloc **falsifié** `C'` suivi du bloc
qu'il veut casser. Le serveur déchiffre et obtient `P' = I ⊕ C'`. En
choisissant `C'`, l'attaquant **contrôle** `P'`. S'il arrive à rendre le
bourrage de `P'` valide, il en déduit `I`.

### 3.2 Récupérer le dernier octet
On fait varier le **dernier** octet de `C'` de `00` à `FF`. Pour une valeur,
l'oracle dit « valide » — presque toujours parce que `P'[15] = 0x01`
(bourrage de longueur 1). On en déduit :

```
I[15] = C'[15] ⊕ 0x01
```

### 3.3 Remonter le bloc
Pour viser un bourrage `02 02`, on **force** l'octet déjà connu à donner `02`,
puis on brute-force l'octet suivant. En général, pour la position `k` (bourrage
visé `pad = 16 − k`) :

```
Pour chaque octet déjà connu j > k :  C'[j] = I[j] ⊕ pad   (force P'[j] = pad)
Brute-force C'[k] jusqu'à "valide"  →  I[k] = C'[k] ⊕ pad
```

On répète de `k = 15` jusqu'à `k = 0` : tout le bloc `I` est récupéré.

### 3.4 Du `I` au vrai clair
Une fois `I` connu, on XOR avec le **vrai** bloc précédent (celui du chiffré
original, ou l'IV pour le premier bloc) : `P = I ⊕ C_précédent_réel`.

### 3.5 Le piège du faux positif
Au tout dernier octet (`pad = 1`), l'oracle peut accepter non à cause de `01`,
mais d'un bourrage **accidentel** `02 02`. **Solution :** on **perturbe l'octet
voisin** et on re-demande. Si c'était bien `01`, ça reste valide (confirmé) ;
si c'était `02 02`, on casse le 2e octet et ça devient invalide (on rejette).

### 3.6 Du bloc au message
On répète l'attaque sur chaque bloc (ils sont **indépendants**), on concatène
les clairs, et on retire le bourrage final. Terminé.

---

## 4. Comment nous l'avons construit (le making-of)

Le projet a été développé **sprint par sprint**, en écrivant les **tests en
même temps** que le code.

| Sprint | Ce qui a été fait |
|---|---|
| **0** | Mise en place : structure du dépôt, venv, dépendances, premiers tests. |
| **1** | Primitives faites main : **PKCS#7** (pad/unpad/validation) et **AES-CBC**. |
| **2** | L'**oracle** de padding : version en mémoire, puis serveur **HTTP (Flask)**. |
| **3** | L'attaque sur **un bloc** (récupération de `I`, gestion du faux positif). |
| **4** | L'attaque **complète multi-blocs** (local + HTTP). |
| **5** | La **démo CLI** `rich` : reconstruction octet par octet, en temps réel. |
| **6** | **Robustesse** : cas limites (un seul bloc, bloc plein) + **benchmark**. |
| **7** | **Rapport** académique, **soutenance**, export **PDF**. |

### Choix techniques (et pourquoi)
- **Python 3** : lisible, idéal pour expliquer en soutenance.
- **Bourrage et CBC faits main** : ce sont précisément les éléments attaqués ;
  les déléguer à une bibliothèque les masquerait. On les a donc **réécrits**.
- **AES via ECB comme boîte noire « 1 bloc »** : pour appliquer `E_k`/`D_k` sur
  un seul bloc de 16 octets, on utilise la primitive AES en mode ECB —
  **uniquement** comme brique élémentaire. Le chaînage et le bourrage sont
  écrits à la main. **⚠️ L'avertissement de sécurité sur ECB est donc attendu
  et normal** ; ECB n'est jamais le mode de chiffrement du message.
- **Flask** : un oracle HTTP réaliste et minimal, pour prouver que l'attaque
  marche **à travers le réseau**, pas seulement en mémoire.
- **pytest** : **81 tests** automatisés, exécutés à chaque étape.

### L'invariant central : « l'attaque ignore la clé »
Le module de l'attaque (`src/attack/`) **n'importe jamais la clé**. Mieux : un
test (`test_cle_jamais_dans_l_attaque`) **lit le code source** du module et
**échoue** si le mot `key` y apparaît. C'est la **preuve** que le clair est
retrouvé sans aucune connaissance de la clé — tout l'intérêt pédagogique.

### Difficultés rencontrées (et comment on les a réglées)
- **Faux positifs** du dernier octet → test de confirmation en perturbant
  l'octet voisin (section 3.5).
- **Épuisement des ports Windows** en mode HTTP (des milliers de requêtes) →
  réutilisation de connexion avec `requests.Session` (keep-alive) et serveur
  `threaded=True`.
- **Console Windows (cp1252)** qui plantait sur les emojis → forçage de la
  sortie en **UTF-8**.
- **Rendu PDF** des symboles mathématiques/semi-graphiques → translittération
  ASCII à l'export (le `.md` garde sa version Unicode soignée).

---

## 5. L'architecture du code (visite guidée)

```
src/
  crypto/
    padding.py        PKCS#7 : pad / unpad / is_padding_valid        (fait main)
    aes_cbc.py        encrypt / decrypt — CBC reconstruit à la main
  oracle/
    local_oracle.py   PaddingOracle.query(iv, ct) -> bool            (en mémoire)
    http_oracle.py    serveur Flask vulnérable + client HttpOracle
  attack/
    decrypt_block.py  récupère I d'UN bloc (cœur de l'attaque)
    attack.py         attaque multi-blocs complète
demo/
  demo_cli.py         démonstration rich, octet par octet
  benchmark.py        mesure appels oracle / octet / temps
docs/
  rapport.md / rapport.tex / fiche_revision.md / guide_projet.md
  make_pptx.py        génère le support PowerPoint animé
  presentation/       deck HTML animé (hors-ligne)
tests/                81 tests pytest
```

**Principe d'architecture :** trois mondes séparés — les **primitives**
(`crypto/`), le **service vulnérable** (`oracle/`), et l'**attaquant**
(`attack/`). L'attaque parle à l'oracle par **une seule interface**,
`query(iv, ciphertext) → bool`, qu'il soit local ou HTTP : le code de l'attaque
est donc **indépendant du transport**.

---

## 6. Faire tourner le projet (la démo)

```bash
# INTERFACE WEB (recommandée pour le jury) : ouvre une page dans le navigateur
# où l'on tape un message et où l'attaque se reconstruit en direct, octet par
# octet, dans une grille animée. 100 % local (127.0.0.1).
python demo/web_app.py            # puis ouvrir http://127.0.0.1:5001

# Démo locale (instantanée) : le clair se reconstruit octet par octet
python demo/demo_cli.py --mode local --message "ATTACK AT DAWN!!"

# Démo via l'oracle HTTP réel (~25 s) : on VOIT l'attaque progresser en direct
python demo/demo_cli.py --mode http  --message "Message secret EMSI"

# Les 81 tests
pytest -q

# Le banc de mesure (coût par octet)
python demo/benchmark.py
```

**Ce que l'on voit** : un panneau « Préparation (côté victime) » (message, IV,
« Clé : jamais transmise à l'attaque »), puis le **clair qui se remplit**
position par position avec le compteur d'appels à l'oracle, et enfin
« Identique au secret original : OUI ✅ ». Pour une démo **visible**, préférer
le mode **http** (le mode local est trop rapide, ~0,08 s).

**Pour la soutenance, le plus parlant est l'interface web** (`python
demo/web_app.py`) : une page dans le navigateur où le clair se reconstruit dans
une **grille animée**, avec le compteur d'appels à l'oracle qui grimpe et le
rappel « Clé : jamais transmise à l'attaque ». La vitesse est réglable par un
curseur.

---

## 7. Les résultats (ce que ça prouve)

Oracle local, moyenne sur 5 répétitions par taille :

| Clair (o) | Chiffré (o) | Appels oracle (moy.) | Appels / octet | Temps (ms) |
|---|---|---|---|---|
| 1   | 16  | ~2100  | ~131 | ~50  |
| 16  | 32  | ~4000  | ~125 | ~90  |
| 48  | 64  | ~8000  | ~128 | ~160 |
| 100 | 112 | ~15000 | ~135 | ~300 |

**Lecture :** le coût mesuré (**118–138 appels / octet**) encadre la prédiction
théorique de **128** (moyenne d'un brute-force sur 256 valeurs). Il croît
**linéairement** avec la taille, et reste **indépendant de la clé** : AES-128,
192 ou 256 donnent le même coût. → La faille est **structurelle** (le mode et
le protocole), **jamais dans AES**, qui n'est pas cassé.

---

## 8. Les contre-mesures (la partie « défense »)

L'attaque n'est possible que si **(1)** on vérifie le bourrage avant toute
authentification **et (2)** on laisse fuir le résultat. On neutralise la menace
à trois niveaux :

| Niveau | Mesure | Effet |
|---|---|---|
| Supprime la cause | **Encrypt-then-MAC** | Vérifier le MAC **avant** le padding : chiffré falsifié rejeté → **pas de déchiffrement, pas d'oracle**. |
| Supprime la cause | **AEAD (AES-GCM)** | Intégrité par construction, **plus de bourrage** → oracle impossible. **TLS 1.3**. |
| Colmate le canal | Erreurs identiques + **temps constant** | Ne plus distinguer « bad padding » de « bad MAC », même en **temps** (sinon → Lucky Thirteen). |

**En pratique :** préférer un **AEAD** ; à défaut, **Encrypt-then-MAC** avec
vérifications à temps constant. **À ne pas faire :** croire que « c'est chiffré
donc sûr », renvoyer une erreur « bad padding » explicite, ou ne corriger que
le message en laissant fuir le **temps**.

---

## 9. Portée réelle (pourquoi ce n'est pas qu'un exercice)

L'attaque de Vaudenay a fondé une lignée d'attaques réelles :

- **2002 — Vaudenay** : le principe, applicable à SSL, IPSEC, WTLS.
- **2010** : attaques pratiques sur des frameworks web (ex. ASP.NET).
- **2011 — BEAST** : exploite les IV prévisibles de CBC (TLS 1.0).
- **2013 — Lucky Thirteen** : un oracle **temporel** (quelques microsecondes).
- **2014 — POODLE** : force un repli vers SSL 3.0.
- **2018 — TLS 1.3** : **supprime CBC**, impose l'**AEAD**, normalise les
  erreurs. C'est la réponse de l'industrie.

**Leçon commune :** à chaque fois, le chiffrement n'était pas cassé ; c'est la
**composition** mode + bourrage + protocole + gestion des erreurs qui a cédé.

---

## 10. Comment présenter au jury

### Plan de soutenance (10–12 min)
1. **Accroche** (30 s) : « On va lire un message chiffré **sans la clé**. »
2. **Le problème** (1 min) : confidentialité ≠ intégrité.
3. **Rappels** CBC + PKCS#7 (2 min) : la malléabilité, le bourrage.
4. **L'oracle** (1 min) : un seul bit qui fuit.
5. **Le principe** (2 min) : la valeur intermédiaire `I`, `P' = I ⊕ C'`.
6. **Démo live** (2 min) : lancer le mode `http`, montrer le clair se remplir.
7. **Résultats** (1 min) : ~128/octet, linéaire, indépendant de la clé.
8. **Contre-mesures** (1,5 min) : Encrypt-then-MAC, AEAD, temps constant.
9. **Conclusion** (30 s) : « La réponse tient en un mot : **AEAD**. »

### Qui dit quoi (indicatif)
- **Walid** : sections 1 à 5 (contexte, théorie, principe, exemple).
- **Khalil** : sections 6 à 9 (démo, résultats, contre-mesures, conclusion).

### La démo live (conseils)
- Lancer **à l'avance** l'environnement (venv activé) pour éviter l'attente.
- Utiliser le mode **http** : l'animation octet par octet est **visible**.
- Prévoir une **capture d'écran** de secours si le vidéoprojecteur pose souci.

### Questions probables du jury (+ réponses courtes)
- *« L'attaque casse-t-elle AES ? »* → **Non.** La faille est dans la
  **composition** (mode + protocole), pas dans AES.
- *« Combien d'info par requête ? »* → **1 bit** (valide/invalide).
- *« Pourquoi 128 par octet ? »* → Moyenne d'un brute-force sur 0–255.
- *« Et sans l'IV ? »* → On récupère tout **sauf le 1er bloc**.
- *« La meilleure défense ? »* → **AEAD** (AES-GCM) ; sinon Encrypt-then-MAC à
  temps constant.
- *« Pourquoi commencer par le dernier octet ? »* → PKCS#7 se vérifie par la
  **fin** ; `01` est le cas le plus simple à provoquer.

### Phrases à retenir
- Ouverture : *« Chiffrer un message ne suffit pas à le protéger. »*
- Fermeture : *« Un seul bit de fuite déchiffre tout, sans la clé. La faille est
  structurelle — la réponse tient en un mot : AEAD. »*

---

## 11. Cadre éthique

Ce travail est **strictement académique**. Tout s'exécute **en local**, sur des
données **générées par le projet lui-même**. L'oracle HTTP est un serveur
**volontairement vulnérable**, lié à l'adresse de bouclage `127.0.0.1`. **Aucune
cible réelle, aucun service tiers, aucune donnée personnelle.** La finalité est
**défensive par l'exemple** : comprendre la faille est la condition pour savoir
la prévenir. C'est d'ailleurs la publication de ces attaques (Vaudenay,
Paterson…) qui a conduit à l'adoption des contre-mesures d'aujourd'hui.

---

## 12. Glossaire express

| Terme | Définition courte |
|---|---|
| **AES** | Chiffrement par blocs de 16 octets. Jamais cassé ici. |
| **CBC** | Mode enchaînant les blocs par XOR. |
| **IV** | Bloc public et imprévisible amorçant le chaînage. |
| **PKCS#7** | Bourrage : `p` octets valant tous `p`. |
| **Oracle de padding** | Système révélant si un bourrage est valide. |
| **Valeur intermédiaire `I`** | `I = D_k(C)`, sortie brute avant XOR. La cible de l'attaque. |
| **Malléabilité** | Modifier le chiffré modifie le clair de façon prévisible. |
| **MAC** | Code d'authentification de message (ex. HMAC). |
| **AEAD** | Chiffrement authentifié (ex. AES-GCM) : la contre-mesure moderne. |
| **Encrypt-then-MAC** | Authentifier le **chiffré** : la bonne construction. |
