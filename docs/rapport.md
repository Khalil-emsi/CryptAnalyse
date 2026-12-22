# Attaque par oracle de padding sur CBC — l'attaque de Vaudenay

**Projet de Cryptanalyse — Sujet 15** · **Réalisé par :** Walid BENHACHIMI & Khalil AARABA
EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities

---

## Remerciements

Nous tenons à remercier chaleureusement notre encadrant(e) ainsi que l'ensemble
du corps professoral de l'**EMSI** pour leur accompagnement et leurs conseils
tout au long de ce projet. Nos remerciements s'adressent également aux
**membres du jury** qui nous font l'honneur d'évaluer ce travail. Enfin, ce
projet doit beaucoup aux travaux fondateurs de **Serge Vaudenay** et de la
communauté cryptographique : ce sont leurs publications qui ont rendu possible
la compréhension — et la correction — des failles étudiées ici.

---

## Résumé

Ce projet implémente et démontre, de bout en bout, l'**attaque par oracle de
padding** publiée par **Serge Vaudenay** à EUROCRYPT 2002 contre le mode
d'opération **CBC** (*Cipher Block Chaining*) associé au schéma de bourrage
**PKCS#7**. L'attaque établit un résultat contre-intuitif et lourd de
conséquences : un adversaire qui **ne connaît pas la clé secrète** peut
**déchiffrer intégralement** un message chiffré, en n'obtenant du système
cible qu'**un seul bit d'information par requête** — la réponse à la question
« le message déchiffré se termine-t-il par un bourrage valide ? ».

Notre implémentation, écrite en Python avec AES-128, comprend : les primitives
AES-CBC et PKCS#7 reconstruites à la main, un oracle de padding en deux
variantes (en mémoire et exposé en HTTP), l'attaque complète sur messages
multi-blocs, une démonstration visuelle octet par octet, une suite de
**81 tests automatisés** et un banc de mesure. Les mesures confirment la
prédiction théorique : le coût de l'attaque est d'environ **128 requêtes à
l'oracle par octet** de texte clair, **linéaire** en la taille du message et
**totalement indépendant de la clé**.

Au-delà de la démonstration offensive, ce rapport analyse en profondeur les
**contre-mesures** — chiffrement authentifié (AEAD), ordre correct entre
chiffrement et authentification (Encrypt-then-MAC), vérifications à temps
constant — et replace l'attaque dans son **contexte historique** (SSL/TLS,
BEAST, POODLE, Lucky Thirteen). La leçon centrale, encore valable aujourd'hui,
est que **chiffrer ne suffit pas : il faut aussi authentifier, et dans le bon
ordre**.

---

## Abstract

This project implements and demonstrates, end to end, the **CBC padding-oracle
attack** published by **Serge Vaudenay** (EUROCRYPT 2002) against AES-CBC with
PKCS#7 padding. We show that an adversary who **does not know the secret key**
can **fully decrypt** a ciphertext while obtaining only **a single bit of
information per query** — the answer to the question "does the decrypted message
end with valid padding?".

Our Python implementation includes hand-built AES-CBC and PKCS#7 primitives, a
padding oracle in two variants (in-memory and exposed over HTTP), the full
multi-block attack, a byte-by-byte visual demonstration, a suite of **81
automated tests** and a benchmark. Measurements confirm the theory: the cost is
about **128 oracle queries per plaintext byte**, linear in the message length
and fully independent of the key.

Beyond the offensive proof, the report analyses the **countermeasures** —
authenticated encryption (AEAD), Encrypt-then-MAC, constant-time verification —
and places the attack in its historical context (SSL/TLS, BEAST, POODLE, Lucky
Thirteen). The central lesson, still valid today, is that encryption alone is
not enough: data must also be **authenticated, and in the right order**.

**Keywords:** padding oracle, CBC, PKCS#7, AES, Vaudenay, AEAD, authenticated
encryption, cryptanalysis.

---

## Table des matières

1. [Introduction](#1-introduction)
2. [Fondements théoriques](#2-fondements-théoriques)
3. [Le modèle de menace](#3-le-modèle-de-menace)
4. [L'attaque de Vaudenay](#4-lattaque-de-vaudenay)
5. [Exemple numérique complet](#5-exemple-numérique-complet)
6. [Architecture logicielle](#6-architecture-logicielle)
7. [Validation et tests](#7-validation-et-tests)
8. [Résultats expérimentaux](#8-résultats-expérimentaux)
9. [Contre-mesures](#9-contre-mesures)
10. [Portée historique et impact réel](#10-portée-historique-et-impact-réel)
11. [Limites et extensions](#11-limites-et-extensions)
12. [Conclusion](#12-conclusion)
13. [Cadre éthique](#13-cadre-éthique)
14. [Glossaire](#14-glossaire)
15. [Références](#15-références)

---

## 1. Introduction

### 1.1 Contexte

Le chiffrement symétrique par blocs est l'un des piliers de la sécurité
informatique moderne : il protège le trafic réseau (TLS), les disques
(BitLocker, LUKS), les bases de données et les communications applicatives.
L'algorithme de référence, **AES** (*Advanced Encryption Standard*), chiffre des
blocs de **128 bits** (16 octets). Mais un algorithme de bloc ne sait, à lui
seul, chiffrer qu'**un seul bloc** de taille fixe. Pour traiter un message de
longueur arbitraire, on l'emploie dans un **mode d'opération** qui enchaîne les
blocs, et l'on complète le dernier bloc par un **bourrage** (*padding*).

Pendant des décennies, le mode le plus répandu a été **CBC**, et le bourrage le
plus courant **PKCS#7**. C'est précisément cette combinaison, omniprésente dans
SSL/TLS, IPSEC et d'innombrables protocoles applicatifs, que Vaudenay a mise en
défaut en 2002.

### 1.2 La problématique : confidentialité n'est pas intégrité

Une intuition dangereuse consiste à croire que, parce qu'un message est
**chiffré**, il est **protégé**. En réalité, le chiffrement n'assure que la
**confidentialité** (un tiers ne peut pas *lire* le message). Il n'assure ni
l'**intégrité** (détecter une modification) ni l'**authenticité** (garantir
l'origine). Un attaquant peut tout à fait **modifier** un chiffré sans le
comprendre, et observer comment le destinataire réagit.

L'attaque de Vaudenay exploite exactement cette faille conceptuelle : le mode
CBC est **malléable** (une modification contrôlée du chiffré produit une
modification prévisible du clair), et le destinataire **trahit**, par sa
réaction, le résultat d'une vérification interne (la validité du bourrage). La
combinaison des deux est fatale.

### 1.3 Objectifs du projet

1. Implémenter correctement **AES-CBC + PKCS#7**, avec le bourrage écrit à la
   main (c'est l'objet d'étude).
2. Construire un **oracle de padding** réaliste, ne révélant qu'un bit.
3. Réaliser l'**attaque complète** qui récupère le clair sans la clé.
4. **Démontrer** visuellement l'attaque et **mesurer** son coût.
5. Analyser les **contre-mesures** et documenter le tout dans un rapport
   et un support de soutenance.

---

## 2. Fondements théoriques

### 2.1 Chiffrement par blocs et notations

On note :

- `B` la taille de bloc en octets (**B = 16** pour AES) ;
- `k` la clé secrète ;
- `E_k(X)` le chiffrement d'**un** bloc `X` de 16 octets ;
- `D_k(Y)` le déchiffrement d'**un** bloc `Y` ; par définition `D_k(E_k(X)) = X` ;
- `P_1, P_2, …, P_n` les blocs de **clair** (après bourrage) ;
- `C_1, C_2, …, C_n` les blocs de **chiffré** ;
- `IV` le vecteur d'initialisation (un bloc, public mais imprévisible) ;
- `⊕` l'opération **OU exclusif** (XOR) octet par octet.

### 2.2 Le mode CBC

**Chiffrement.** Chaque bloc clair est combiné par XOR avec le bloc chiffré
précédent avant de passer dans `E_k`. L'`IV` joue le rôle de « bloc chiffré
numéro 0 » :

```
C_0 = IV
C_i = E_k(P_i ⊕ C_{i-1})          pour i = 1 … n
```

**Déchiffrement.** On inverse :

```
P_i = D_k(C_i) ⊕ C_{i-1}          pour i = 1 … n   (C_0 = IV)
```

Le chaînage assure que deux messages identiques chiffrés avec des IV différents
produisent des chiffrés différents, et qu'un bloc clair dépend de **tout**
l'historique précédent.

### 2.3 La valeur intermédiaire

Introduisons une quantité qui est la clé de voûte de l'attaque. Pour un bloc
chiffré `C_i`, on appelle **valeur intermédiaire** :

```
I_i = D_k(C_i)
```

C'est la sortie brute du déchiffrement de bloc, **avant** le XOR de chaînage.
La relation de déchiffrement se réécrit alors :

```
P_i = I_i ⊕ C_{i-1}
```

**Observation fondamentale :** `I_i` ne dépend que de `C_i` et de la clé `k`.
Elle **ne dépend absolument pas** du bloc précédent `C_{i-1}`. Un attaquant qui
remplace `C_{i-1}` par un bloc de son choix `C'` **ne change pas** `I_i` ; il ne
change que le résultat du XOR final. C'est ce levier qui rend l'attaque possible.

### 2.4 Le bourrage PKCS#7

Comme le dernier bloc clair n'a presque jamais exactement 16 octets utiles, on
le complète selon **PKCS#7** (RFC 5652, §6.3) : si `p` octets manquent
(`1 ≤ p ≤ B`), on ajoute `p` octets valant tous `p`.

| Octets utiles dans le dernier bloc | Bourrage ajouté |
|---|---|
| 15 | `01` |
| 14 | `02 02` |
| 13 | `03 03 03` |
| … | … |
| 1 | `0f × 15` |
| 0 (bloc déjà plein) | `10 × 16` (**un bloc entier**) |

Règle cruciale : si le message est **déjà** un multiple de `B`, on ajoute un
**bloc entier** de bourrage. Ainsi le bourrage est **toujours présent**, et son
retrait n'est jamais ambigu. La validation à la réception vérifie que le dernier
octet `p` est dans `[1, B]` **et** que les `p` derniers octets valent tous `p`.

### 2.5 La malléabilité de CBC

Puisque `P_i = I_i ⊕ C_{i-1}`, si l'attaquant modifie l'octet `j` du bloc
précédent, `C_{i-1}[j] → C_{i-1}[j] ⊕ Δ`, alors le clair correspondant subit
**exactement** la même modification : `P_i[j] → P_i[j] ⊕ Δ`. Le bloc `P_{i-1}`,
lui, est totalement détruit (car `C_{i-1}` entre dans `D_k`), mais l'attaque de
Vaudenay se moque du bloc détruit : elle ne s'intéresse qu'au **dernier** bloc
manipulé et à la validité de son bourrage.

Cette malléabilité « chirurgicale » est ce qui permet de **forcer** la valeur
d'octets précis du clair déchiffré, et donc de fabriquer à volonté des bourrages
valides ou invalides.

---

## 3. Le modèle de menace

Un modèle de menace précise ce que l'attaquant **connaît**, **peut faire**, et
**cherche à obtenir**.

**Ce que l'attaquant connaît / possède :**
- un chiffré complet `IV, C_1, …, C_n` qu'il a intercepté ;
- l'accès à un **oracle de padding** : il peut soumettre un couple `(IV', C')`
  de son choix et apprendre si le déchiffrement produit un bourrage valide.

**Ce que l'attaquant NE connaît PAS :**
- la clé `k` ;
- le texte clair ;
- la valeur intermédiaire `I_i`.

**Ce qu'il cherche :** le texte clair complet.

**Ce qui constitue un oracle.** Toute différence observable entre « bourrage
valide » et « bourrage invalide » suffit : un message d'erreur distinct, un
**code de statut HTTP** différent (200 vs 403), une exception, une fermeture de
connexion, ou même un **temps de réponse** différent (oracle *temporel*). Le
protocole n'a pas besoin de *vouloir* révéler cette information : il suffit qu'il
la laisse fuir involontairement.

Dans notre projet, l'oracle est volontairement explicite (il renvoie `200`/`403`)
mais il est conçu pour ne **rien** révéler d'autre que ce bit — ni le clair, ni
la cause de l'invalidité. C'est le scénario minimal, et il est déjà suffisant.

---

## 4. L'attaque de Vaudenay

L'attaque se décompose en trois niveaux : récupérer un **octet**, puis un
**bloc**, puis le **message** entier.

### 4.1 Récupérer le dernier octet d'un bloc

Soit `C_i` le bloc cible. L'attaquant fabrique un bloc précédent falsifié `C'`
(initialement nul) et soumet à l'oracle le chiffré à deux blocs `C' ‖ C_i`.
L'oracle déchiffre et évalue le bourrage de :

```
P' = I_i ⊕ C'
```

Il fait alors **varier le dernier octet** `C'[B-1]` de `0x00` à `0xFF`. Pour (au
moins) une valeur, l'oracle répond « valide ». Le cas de loin le plus fréquent
est un bourrage de **longueur 1**, c'est-à-dire `P'[B-1] = 0x01`. On a alors :

```
P'[B-1] = I_i[B-1] ⊕ C'[B-1] = 0x01
⟹  I_i[B-1] = C'[B-1] ⊕ 0x01
```

L'octet de la valeur intermédiaire est **découvert sans la clé**. Au pire 256
essais, 128 en moyenne.

### 4.2 Remonter octet par octet

Connaissant `I_i[B-1]`, on vise un bourrage de **longueur 2**, soit `0x02 0x02`.
On force d'abord l'octet déjà connu à produire `0x02` :

```
C'[B-1] = I_i[B-1] ⊕ 0x02        (pour que P'[B-1] = 0x02)
```

puis on brute-force `C'[B-2]` jusqu'à validité, d'où `I_i[B-2] = C'[B-2] ⊕ 0x02`.

En généralisant à la position `k` (bourrage visé `pad = B - k`) :

```
Pour chaque octet déjà connu j > k :
    C'[j] = I_i[j] ⊕ pad          (force P'[j] = pad)
Brute-force C'[k] ∈ [0, 255] jusqu'à ce que l'oracle réponde « valide »
⟹  I_i[k] = C'[k] ⊕ pad
```

On procède ainsi de `k = B-1` jusqu'à `k = 0`, récupérant **toute** la valeur
intermédiaire `I_i`.

### 4.3 Du I au clair réel

La valeur intermédiaire est intrinsèque au bloc cible : une fois connue, on
récupère le **vrai** clair en XOR-ant avec le **vrai** bloc précédent (celui du
chiffré original, ou l'`IV` pour le premier bloc) :

```
P_i = I_i ⊕ C_{i-1}^{original}
```

### 4.4 Du bloc au message

Pour un message de `n` blocs, on répète l'attaque sur chaque bloc cible `C_i`,
en utilisant `C_{i-1}` (ou l'`IV`) comme bloc de chaînage réel. On concatène les
clairs et on retire le bourrage PKCS#7 final. Chaque bloc est indépendant, ce
qui rend l'attaque trivialement parallélisable.

### 4.5 Le piège du faux positif

Il existe une subtilité au tout dernier octet (`pad = 1`). Quand l'oracle
accepte une valeur de `C'[B-1]`, c'est **généralement** parce que `P'[B-1] =
0x01`. Mais il se peut que l'acceptation vienne d'un bourrage **accidentellement
plus long** : si l'avant-dernier octet déchiffré vaut déjà `0x02`, alors la
valeur de `C'[B-1]` qui produit `P'[B-1] = 0x02` crée le bourrage valide
`0x02 0x02` — un **faux positif**.

Formellement, pendant la phase `pad = 1`, les octets `C'[j]` pour `j < B-1` sont
nuls, donc `P'[B-2] = I_i[B-2]`. Le faux positif survient exactement lorsque
`I_i[B-2] = 0x02`.

**Comment on le lève.** On **perturbe l'octet voisin** `C'[B-2]` (par exemple en
le XOR-ant avec `0xFF`) et on re-interroge l'oracle :

- si le bourrage réel était `0x01` (longueur 1), il ne concerne **que** le
  dernier octet : modifier `C'[B-2]` ne le casse pas → l'oracle répond encore
  « valide ». La valeur est **confirmée**.
- si c'était un faux positif `0x02 0x02`, modifier `C'[B-2]` casse le deuxième
  octet de bourrage → l'oracle répond « invalide ». On rejette et on continue.

Ce test de confirmation coûte une requête supplémentaire par octet, négligeable
devant les ~128 requêtes de recherche.

### 4.6 Pseudocode

```
fonction RECUPERER_I(oracle, C_cible, B) :
    I     ← tableau de B octets, nuls
    C'    ← tableau de B octets, nuls
    pour k de B-1 descendant à 0 :
        pad ← B - k
        pour j de k+1 à B-1 :         # forcer les octets connus
            C'[j] ← I[j] XOR pad
        trouvé ← FAUX
        pour candidat de 0 à 255 :
            C'[k] ← candidat
            si oracle.valide(C', C_cible) :
                si k == 0 ou CONFIRMER(oracle, C', C_cible, k) :
                    I[k] ← candidat XOR pad
                    trouvé ← VRAI ; sortir de la boucle
        si non trouvé : erreur
    renvoyer I

fonction CONFIRMER(oracle, C', C_cible, k) :     # lève le faux positif
    sauvegarder ← C'[k-1]
    C'[k-1] ← C'[k-1] XOR 0xFF
    ok ← oracle.valide(C', C_cible)
    C'[k-1] ← sauvegarder
    renvoyer ok
```

### 4.7 Complexité

Pour récupérer un octet, l'attaquant essaie au plus 256 valeurs et réussit après
**128 en moyenne**, plus une requête de confirmation. Par bloc de 16 octets :
**≤ 256 × 16 = 4096** requêtes au pire, ~**2048** en moyenne. Pour un message de
`m` octets de clair : coût **linéaire**, de l'ordre de `128 × m` requêtes. Le
coût **ne dépend pas de la clé** ni de sa taille (AES-128/192/256 sont
identiques du point de vue de l'attaque).

---

## 5. Exemple numérique complet

Voici une exécution **réelle et reproductible** de notre implémentation
(valeurs en hexadécimal). Clé, IV et message sont fixés pour la démonstration ;
l'attaque, elle, n'utilise jamais la clé.

**Données de départ**

```
Clé      k   = 00112233445566778899aabbccddeeff
IV           = 0f1e2d3c4b5a69788796a5b4c3d2e1f0
Message      = "ATTACK AT DAWN!!"   (16 octets)
```

Après chiffrement AES-CBC + PKCS#7 (le message fait 16 octets, on ajoute donc un
**bloc entier** de bourrage `10 × 16`), on obtient deux blocs de chiffré :

```
C_1 = 1ab7c9bf86f839d8a4d56544bbfe93f9
C_2 = 16380c99f386450d054cd6bd69e09c11
```

**Cible : le premier bloc.** L'attaquant veut `P_1`. Il travaille sur `C_1`,
avec l'`IV` comme vrai bloc précédent. La vérité terrain (calculée ici avec la
clé, uniquement pour vérifier) est :

```
I_1 = D_k(C_1) = 4e4a797d08114939d3b6e1f5949cc0d1   ← inconnue de l'attaquant
```

**Récupération du dernier octet.** L'attaquant soumet `C' ‖ C_1` avec `C'` nul
sauf son dernier octet, qu'il fait varier de `00` à `FF`. Une **seule** valeur
est acceptée par l'oracle :

```
C'[15] = d0   accepté (padding valide)
⟹  I_1[15] = C'[15] ⊕ 0x01 = d0 ⊕ 01 = d1
```

ce qui correspond exactement à la vérité terrain `I_1[15] = d1`. L'octet de clair
s'en déduit avec le vrai IV : `P_1[15] = I_1[15] ⊕ IV[15] = d1 ⊕ f0 = 21 = '!'`.

**Et ainsi de suite.** En répétant le procédé sur les 16 positions, l'attaquant
reconstitue `I_1` en entier, puis :

```
P_1 = I_1 ⊕ IV = 41 54 54 41 43 4b 20 41 54 20 44 41 57 4e 21 21
                = "ATTACK AT DAWN!!"
```

Le message est retrouvé **sans jamais avoir utilisé la clé**. Le second bloc,
s'il contenait du clair, se traiterait pareillement avec `C_1` comme bloc
précédent ; ici il ne contient que le bourrage `10 × 16`.

---

## 6. Architecture logicielle

### 6.1 Organisation du dépôt

```
src/
├── crypto/
│   ├── padding.py      PKCS#7 : pad / unpad / is_padding_valid (fait main)
│   └── aes_cbc.py      encrypt / decrypt — CBC reconstruit à la main
├── oracle/
│   ├── local_oracle.py PaddingOracle.query(iv, ct) → bool  (en mémoire)
│   └── http_oracle.py  serveur Flask vulnérable + client HttpOracle
└── attack/
    ├── decrypt_block.py recover_intermediate / decrypt_one_block (un bloc)
    └── attack.py        attack(oracle, iv, ciphertext) → clair (multi-blocs)
demo/
├── demo_cli.py         démonstration rich, octet par octet
├── benchmark.py        mesure appels oracle / octet / temps
└── make_slides.py      support de soutenance (PDF)
docs/
├── rapport.md / soutenance.md / export_pdf.py
tests/                  81 tests pytest
```

### 6.2 Principes de conception

**Séparation stricte des responsabilités.** Les primitives (`crypto/`), le
service vulnérable (`oracle/`) et l'attaquant (`attack/`) sont trois mondes
distincts. L'attaque communique avec l'oracle par une **interface unique**,
`query(iv, ciphertext) → bool`, qu'il soit en mémoire ou distant via HTTP. Le
code de l'attaque est donc **indépendant du transport**.

**Invariant de sécurité : l'attaque ignore la clé.** Le module `attack/`
n'importe **jamais** la clé. Il ne reçoit que l'oracle, l'IV et le chiffré. Un
test automatisé (`test_cle_jamais_dans_l_attaque`) inspecte le **code source** du
module et échoue si le mot `key` y apparaît. Cet invariant garantit que la
récupération du clair ne doit rien à la connaissance de `k` — c'est tout l'enjeu
pédagogique.

### 6.3 Choix techniques

| Choix | Justification |
|---|---|
| **Python 3** | Lisibilité pour la soutenance, écosystème mûr. |
| `cryptography` | Primitive AES bas niveau, auditée. |
| **Bourrage fait main** | C'est l'objet d'étude ; le déléguer le masquerait. |
| **CBC fait main** | Le chaînage XOR est précisément ce qui est attaqué. |
| `Flask` | Oracle HTTP réaliste et minimal. |
| `rich` | Démonstration lisible, octet par octet. |
| `pytest` | Validation automatisée, 81 tests. |

### 6.4 Note d'implémentation : AES « un bloc » via ECB

Le mode CBC est reconstruit **à la main**. Pour appliquer `E_k` / `D_k` sur un
**unique** bloc de 16 octets, nous utilisons la primitive AES de la
bibliothèque en mode **ECB**, mais **strictement comme une boîte noire sur un
bloc**. ECB n'est **jamais** employé comme mode de chiffrement d'un message :
le chaînage (XOR avec le bloc précédent) et le bourrage sont écrits
explicitement dans notre code. Ce choix est assumé et documenté ; il serait une
faute dans un code de production, mais il est ici **pédagogiquement nécessaire**
pour exposer le mécanisme attaqué.

---

## 7. Validation et tests

### 7.1 Stratégie

Les tests ont été écrits **en même temps** que le code, sprint par sprint. Ils
couvrent quatre niveaux : les primitives, l'oracle, l'attaque, et les cas
limites / performance. La suite compte **81 tests**, tous verts.

| Fichier de test | Portée | Nb |
|---|---|---|
| `test_padding.py` | pad/unpad, rejets, cas limites, faux positif `01` | 20 |
| `test_aes_cbc.py` | aller-retour 0…100 o, conformité CBC de référence | 14 |
| `test_oracle.py` | local + HTTP (200/403/400), non-fuite du clair | 12 |
| `test_decrypt_block.py` | I exact vs D_k réel, 1er bloc, bloc du milieu | 6 |
| `test_attack.py` | multi-blocs local + HTTP réel, borne d'appels | 10 |
| `test_robustesse.py` | un seul bloc, bourrage plein, faux positif forcé | 14 |
| `test_demo.py` + `test_environment.py` | démo bout-en-bout, environnement | 5 |

### 7.2 Points de validation remarquables

- **Conformité CBC.** Notre chiffrement maison est comparé **octet à octet** au
  CBC de la bibliothèque `cryptography` sur un clair bourré à la main : les
  chiffrés sont identiques. Notre reconstruction est donc correcte.
- **Exactitude de l'attaque.** Le `I` récupéré par l'attaque est comparé à
  `D_k(C)` réel (calculé hors attaque, avec la clé, uniquement pour l'assertion).
- **Faux positif forcé de manière déterministe.** Plutôt que d'espérer qu'un cas
  de faux positif survienne, un test **cherche** un bloc cible dont la valeur
  intermédiaire vérifie `I[14] = 0x02`, ce qui garantit l'ambiguïté `0x02 0x02`
  au dernier octet, puis vérifie que l'attaque retrouve quand même `I` exact.
- **Non-fuite.** L'oracle HTTP est testé pour ne renvoyer **que** le booléen
  `valid` — jamais le clair ni la cause.

### 7.3 Méthodologie du benchmark

Le banc de mesure ([demo/benchmark.py](benchmark.md)) exécute l'attaque complète
sur plusieurs tailles de message, avec **5 répétitions** par taille (clés/IV
aléatoires à chaque fois) pour lisser le hasard du brute-force, et agrège le
nombre d'appels à l'oracle (total et par octet) ainsi que le temps.

---

## 8. Résultats expérimentaux

### 8.1 Démonstration

La commande

```
python demo/demo_cli.py --mode local --message "Message secret EMSI"
```

affiche le clair se reconstruisant octet par octet, puis le bilan :

```
Clair reconstruit (hex) :
4d 65 73 73 61 67 65 20 73 65 63 72 65 74 20 45 4d 53 49 0d 0d 0d 0d 0d 0d …
Clair reconstruit (texte) :
Message secret EMSI·············
---
Clair récupéré : Message secret EMSI
Identique au secret original : OUI
Appels à l'oracle : 4118  (~217 / octet de clair)
Temps total : 0.25 s
```

On reconnaît en fin de clair les octets de bourrage `0d` (= 13), ensuite
retirés. L'attaque fonctionne **à l'identique** via l'oracle HTTP (serveur Flask
réel), ce qui prouve son indépendance au transport.

### 8.2 Complexité mesurée

Oracle local, moyenne sur 5 répétitions par taille :

| Clair (o) | Chiffré (o) | Appels oracle (moy.) | Appels / octet | Temps (ms) |
|---|---|---|---|---|
| 1 | 16 | 2066 | 129.2 | 90 |
| 16 | 32 | 3965 | 123.9 | 174 |
| 32 | 48 | 5747 | 119.7 | 232 |
| 48 | 64 | 7557 | 118.1 | 331 |
| 64 | 80 | 10727 | 134.1 | 467 |
| 100 | 112 | 15482 | 138.2 | 590 |

### 8.3 Analyse

Les mesures (**118 à 138 appels par octet**) encadrent la prédiction théorique
de **128** (espérance du brute-force d'un octet avec arrêt anticipé). Le coût
croît **linéairement** avec la taille du chiffré. Il est **totalement
indépendant de la clé** : AES-128, 192 ou 256 donnent le même coût d'attaque, ce
qui illustre que la faille est **structurelle** (dans le mode et le protocole),
et non dans la primitive AES, qui n'est jamais cassée.

---

## 9. Contre-mesures

L'attaque n'est possible que par la **conjonction** de deux conditions : (i) le
destinataire vérifie le bourrage **avant** (ou indépendamment de) toute
authentification, et (ii) il laisse **fuir** le résultat de cette vérification.
On neutralise la menace à trois niveaux, du plus fondamental au plus défensif.

### 9.1 Authentifier le chiffré — l'ordre MAC / chiffrement

Un **MAC** (*Message Authentication Code*, ex. HMAC) permet de détecter toute
modification. Mais **l'ordre** dans lequel on combine chiffrement et MAC est
décisif :

- **MAC-then-Encrypt** (SSL/TLS historique) : on chiffre `message ‖ MAC`. À la
  réception, il faut **déchiffrer et retirer le bourrage avant** de pouvoir
  vérifier le MAC. La vérification du bourrage précède celle du MAC →
  **vulnérable**. C'est le contexte exact de Vaudenay.
- **Encrypt-then-MAC (EtM)** ✅ : on calcule le MAC **sur le chiffré**
  (`IV ‖ C`). Le destinataire **vérifie d'abord le MAC** ; si un attaquant a
  falsifié `C'`, le MAC échoue et le déchiffrement — donc la vérification du
  bourrage — **n'a jamais lieu**. L'oracle disparaît. C'est la construction
  recommandée (RFC 7366 pour TLS).
- **Encrypt-and-MAC** : MAC calculé sur le clair et transmis à part ; n'empêche
  pas la vérification du bourrage → **insuffisant** ici.

Exemple (schématique) d'une réception correcte en Encrypt-then-MAC :

```
si HMAC(clé_mac, IV ‖ C) ≠ tag_reçu :
    rejeter        # on s'arrête ici : pas de déchiffrement, pas d'oracle
sinon :
    P ← déchiffrer_CBC(C) ; retirer_bourrage(P)
```

### 9.2 Chiffrement authentifié (AEAD)

La solution moderne est d'employer une primitive **AEAD** (*Authenticated
Encryption with Associated Data*) qui lie chiffrement et intégrité **par
construction** : **AES-GCM** ou **ChaCha20-Poly1305**. Avantages décisifs :

- il n'y a **plus de bourrage PKCS#7** (GCM est un mode flot basé sur CTR) :
  donc **plus d'oracle de padding possible** ;
- toute falsification est rejetée par le **tag d'authentification** avant tout
  traitement du contenu ;
- c'est aujourd'hui la recommandation par défaut : **TLS 1.3 n'autorise plus que
  des AEAD** et a supprimé CBC.

### 9.3 Ne pas fuir le bit — défense en profondeur

Si, pour des raisons de compatibilité, on doit conserver CBC + MAC :

- **Messages d'erreur identiques** : renvoyer exactement la même réponse pour
  « bourrage invalide » et « MAC invalide » (ne pas distinguer les deux vers
  l'extérieur).
- **Temps constant** : exécuter la vérification du bourrage **et** du MAC en un
  temps **indépendant** de la cause de l'échec. Sinon on recrée un oracle
  **temporel** : c'est précisément la faille **Lucky Thirteen** (2013), qui a
  contourné des correctifs naïfs en mesurant des écarts de quelques
  microsecondes.
- **Comparaisons à temps constant** pour le MAC (ex. `hmac.compare_digest`),
  jamais un `==` qui s'arrête au premier octet différent.

> Les mesures de 9.3 **colmatent le canal** ; celles de 9.1 et 9.2 **suppriment
> la cause**. En pratique : préférer un AEAD ; à défaut, Encrypt-then-MAC avec
> vérifications à temps constant.

### 9.4 Ce qu'il ne faut pas faire

- Croire que « c'est chiffré, donc c'est sûr » (confidentialité ≠ intégrité).
- Vérifier le bourrage puis renvoyer une erreur spécifique « bad padding ».
- Corriger uniquement le message d'erreur en laissant une différence de **temps**.
- Réinventer un chiffrement authentifié à la main plutôt qu'utiliser un AEAD
  éprouvé.

---

## 10. Portée historique et impact réel

L'attaque de Vaudenay n'est pas une curiosité théorique : elle a fondé toute une
lignée d'attaques réelles contre les protocoles les plus déployés.

- **2002 — Vaudenay** établit le principe contre CBC/PKCS#7 et montre son
  applicabilité à SSL, IPSEC et WTLS.
- **2010 — attaques pratiques** (Rizzo & Duong) contre des frameworks web
  (ex. ASP.NET, CVE-2010-3332), déchiffrant cookies et jetons.
- **2011 — BEAST** exploite la prévisibilité des IV en CBC (TLS 1.0).
- **2013 — Lucky Thirteen** (AlFardan & Paterson) transforme une différence de
  **temps** de traitement du MAC/bourrage en oracle, malgré les contre-mesures
  sur les messages d'erreur.
- **2014 — POODLE** force un repli vers SSL 3.0 pour exploiter un oracle de
  padding sur un bourrage non déterministe.
- **2016 — DROWN** réutilise des serveurs supportant SSLv2 pour attaquer des
  connexions TLS modernes.

**La leçon commune** : chaque fois, le chiffrement (RC4, 3DES, AES) n'était pas
cassé ; c'est la **composition** mode + bourrage + protocole + gestion des
erreurs qui a cédé. La réponse de l'industrie a été radicale : **TLS 1.3**
(2018) supprime CBC, impose l'AEAD, et normalise les comportements d'erreur.

---

## 11. Limites et extensions

**Limites de notre implémentation :**
- Elle est pédagogique : AES-128, messages de test, exécution locale. Les
  performances (Python pur, un appel oracle à la fois) ne visent pas la vitesse.
- L'oracle HTTP est séquentiel ; une attaque réelle paralléliserait les requêtes.

**Extensions possibles :**
- **Parallélisation** : chaque bloc étant indépendant, répartir les blocs sur
  plusieurs connexions diviserait le temps par le nombre de blocs.
- **Oracle temporel** : implémenter une variante où la seule fuite est le
  **temps de réponse**, pour illustrer Lucky Thirteen.
- **Récupération de l'IV** : montrer que, si l'IV est inconnu, seul le premier
  bloc de clair reste masqué, le reste étant intégralement récupéré.
- **Démonstration défensive** : ajouter un second serveur en **Encrypt-then-MAC**
  ou **AES-GCM** et vérifier que l'attaque échoue, pour matérialiser la
  contre-mesure.

---

## 12. Conclusion

Nous avons implémenté de bout en bout l'attaque de Vaudenay et démontré, preuves
à l'appui, qu'un **unique bit** de retour — « le bourrage est-il valide ? » —
suffit à déchiffrer un message AES-CBC complet **sans jamais connaître la clé**,
à un coût **linéaire** (~128 requêtes par octet) et **reproductible**, confirmé
par 81 tests et un banc de mesure.

Ce projet illustre une leçon fondamentale et toujours d'actualité de la
cryptographie appliquée : **la primitive de chiffrement n'est qu'une pièce**. La
sécurité réelle naît de la **composition** correcte — mode d'opération,
authentification, ordre des opérations, gestion des erreurs à temps constant.
Chiffrer n'assure que la confidentialité ; sans intégrité et authenticité, un
attaquant transforme le destinataire lui-même en instrument de déchiffrement.
La bonne réponse, aujourd'hui, tient en un mot : **AEAD**.

---

## 13. Cadre éthique

Ce travail est **strictement académique**. L'intégralité du code s'exécute **en
local**, sur des données **générées par le projet lui-même**. L'oracle HTTP est
un serveur **volontairement vulnérable**, écrit pour la seule démonstration et
lié à l'interface de bouclage `127.0.0.1`. **Aucune cible réelle**, **aucun
service tiers**, **aucune donnée personnelle** ne sont impliqués. La finalité est
**défensive par l'exemple** : comprendre précisément la faille est la condition
pour savoir la prévenir, la détecter et la corriger. La publication de telles
attaques par la communauté académique (Vaudenay, Paterson, et al.) est
précisément ce qui a conduit à l'adoption généralisée des contre-mesures
décrites en section 9.

---

## 14. Glossaire

| Terme | Définition |
|---|---|
| **AES** | Standard de chiffrement par blocs de 128 bits. |
| **CBC** | Mode d'opération enchaînant les blocs par XOR (Cipher Block Chaining). |
| **IV** | Vecteur d'initialisation : bloc public et imprévisible amorçant le chaînage. |
| **PKCS#7** | Schéma de bourrage : `p` octets valant tous `p`. |
| **Oracle de padding** | Système révélant si un déchiffrement produit un bourrage valide. |
| **Valeur intermédiaire** | `I = D_k(C)`, sortie brute du déchiffrement de bloc avant XOR. |
| **Malléabilité** | Propriété permettant de modifier le clair en modifiant le chiffré. |
| **MAC** | Code d'authentification de message (ex. HMAC). |
| **AEAD** | Chiffrement authentifié avec données associées (ex. AES-GCM). |
| **Encrypt-then-MAC** | Authentifier le **chiffré** ; la bonne construction. |

---

## 15. Références

1. S. Vaudenay, *Security Flaws Induced by CBC Padding — Applications to SSL,
   IPSEC, WTLS…*, EUROCRYPT 2002, LNCS 2332, p. 534–545.
2. N. J. AlFardan, K. G. Paterson, *Lucky Thirteen: Breaking the TLS and DTLS
   Record Protocols*, IEEE S&P 2013.
3. B. Möller, T. Duong, K. Kotowicz, *This POODLE Bites: Exploiting the SSL 3.0
   Fallback*, 2014.
4. T. Duong, J. Rizzo, *Here Come The ⊕ Ninjas* (BEAST), 2011.
5. M. Bellare, C. Namprempre, *Authenticated Encryption: Relations among Notions
   and Analysis of the Generic Composition Paradigm*, ASIACRYPT 2000.
6. RFC 5652 — *Cryptographic Message Syntax (CMS)*, §6.3 (bourrage).
7. RFC 7366 — *Encrypt-then-MAC for TLS and DTLS*.
8. RFC 8446 — *The Transport Layer Security (TLS) Protocol Version 1.3*.
