# Attaque par oracle de padding sur CBC — l'attaque de Vaudenay

**Projet de Cryptanalyse — Sujet 15**
**Réalisé par :** Walid BENHACHIMI & Khalil AARABA
**EMSI — École Marocaine des Sciences de l'Ingénieur · Honoris United Universities**

---

## Résumé

Ce projet implémente et démontre l'**attaque par oracle de padding** publiée
par **Serge Vaudenay** (EUROCRYPT 2002) contre le mode d'opération **CBC**
associé au padding **PKCS#7**. Nous montrons qu'un adversaire **ne connaissant
pas la clé** peut déchiffrer intégralement un message en n'observant qu'**un
seul bit** par requête : *le déchiffrement produit-il un padding valide ?*

L'implémentation (Python, AES-128) comprend : des primitives AES-CBC + PKCS#7
faites main, un oracle de padding en deux variantes (locale et HTTP), l'attaque
complète multi-blocs, une démonstration octet par octet, une suite de 81 tests
et un benchmark. La mesure confirme un coût d'environ **128 requêtes par octet**
de clair, indépendant de la clé.

---

## 1. Introduction

### 1.1 Le mode CBC

Le mode **CBC** (*Cipher Block Chaining*) chiffre un message par blocs de taille
`B` (16 octets pour AES). Chaque bloc clair est combiné par XOR avec le bloc
chiffré précédent avant d'être chiffré :

```
C_0 = IV
C_i = E_k(P_i XOR C_{i-1})           (chiffrement)
P_i = D_k(C_i) XOR C_{i-1}           (déchiffrement)
```

où `E_k` / `D_k` désignent le chiffrement / déchiffrement d'**un bloc** par la
primitive (AES) sous la clé `k`, et `IV` un vecteur d'initialisation.

### 1.2 Le padding PKCS#7

Un message de longueur quelconque doit être complété pour atteindre un multiple
de `B`. **PKCS#7** complète avec `n` octets valant tous `n`, avec `n ∈ [1, B]` :

```
... 41 42 43            ->   ... 41 42 43 0d 0d 0d 0d 0d 0d 0d 0d 0d 0d 0d 0d 0d   (n=13)
... (déjà multiple de B) ->   ... || 10 10 10 10 10 10 10 10 10 10 10 10 10 10 10 10  (n=16)
```

Le padding est **toujours** présent (si le message est déjà aligné, on ajoute un
bloc entier), ce qui rend son retrait non ambigu.

### 1.3 La menace

Au déchiffrement, le destinataire vérifie le padding avant de l'enlever. S'il
réagit **différemment** selon que le padding est valide ou non — message
d'erreur distinct, code HTTP différent, temps de réponse, exception — il devient
un **oracle de padding**. Vaudenay a montré en 2002 que ce seul bit suffit à
déchiffrer **tout** le message. L'attaque a eu un impact réel et répété :
SSL/TLS, IPSEC, et plus tard **POODLE** (2014) et **Lucky Thirteen** (2013) en
sont des descendants directs.

---

## 2. Principe mathématique de l'attaque

### 2.1 Valeur intermédiaire

Posons la **valeur intermédiaire** `I_i = D_k(C_i)` (inconnue, dépend de la
clé). La relation de déchiffrement devient :

```
P_i = I_i XOR C_{i-1}
```

Point clé : `I_i` ne dépend **que** du bloc chiffré `C_i` et de la clé — **pas**
du bloc précédent. L'attaquant peut donc remplacer `C_{i-1}` par un bloc
**falsifié** `C'` de son choix et soumettre à l'oracle le chiffré `C' || C_i`.
L'oracle déchiffre et évalue le padding de :

```
P' = I_i XOR C'
```

### 2.2 Récupérer le dernier octet

L'attaquant fait varier le dernier octet `C'[B-1]` de 0 à 255. Pour une valeur,
l'oracle répond « padding valide ». Le cas le plus courant est alors un padding
de longueur 1, c.-à-d. `P'[B-1] = 0x01` :

```
P'[B-1] = I_i[B-1] XOR C'[B-1] = 0x01
=>  I_i[B-1] = C'[B-1] XOR 0x01
```

L'octet de la valeur intermédiaire est trouvé **sans la clé**.

### 2.3 Octet par octet, de droite à gauche

Connaissant `I_i[B-1]`, on vise ensuite un padding `0x02 0x02`. On force
l'octet déjà connu à la bonne valeur :

```
C'[B-1] = I_i[B-1] XOR 0x02      (pour que P'[B-1] = 0x02)
```

puis on brute-force `C'[B-2]` jusqu'à validité → `I_i[B-2] = C'[B-2] XOR 0x02`.
En généralisant, pour viser un padding de longueur `pad` à la position `k`
(`pad = B - k`) :

```
pour j > k :  C'[j] = I_i[j] XOR pad      (octets déjà connus, forcés à `pad`)
brute-force C'[k] jusqu'à padding valide
=>  I_i[k] = C'[k] XOR pad
```

On remonte ainsi jusqu'à `k = 0` et l'on obtient **tout** `I_i`.

### 2.4 Du I au vrai clair

Une fois `I_i` connu, le clair réel s'obtient avec le **vrai** bloc précédent :

```
P_i = I_i XOR C_{i-1}^{original}        (IV pour le premier bloc)
```

### 2.5 Schéma XOR (dernier octet)

```
   bloc falsifié C'          bloc cible C_i
   ┌───────────────┐         ┌───────────────┐
   │ .. .. .. C'[15]│        │      C_i       │
   └───────┬───────┘         └───────┬───────┘
           │                         │ D_k
           │                         ▼
           │                      I_i = D_k(C_i)
           └──────────► XOR ◄────────┘
                         │
                         ▼
                   P' = I_i XOR C'
                         │
                  padding valide ?  ──►  oracle (1 bit)
   quand valide : P'[15] = 0x01  =>  I_i[15] = C'[15] XOR 0x01
```

### 2.6 Le piège du faux positif

En visant `pad = 0x01`, l'oracle peut répondre « valide » non pas parce que
`P'[B-1] = 0x01`, mais parce que le déchiffrement produit **accidentellement**
un padding plus long, par exemple `P'[B-2..B-1] = 0x02 0x02`. Cela arrive quand
l'octet intermédiaire voisin vaut `I_i[B-2] = 0x02` (puisque `C'[B-2] = 0`
pendant cette phase, `P'[B-2] = I_i[B-2]`).

**Levée du faux positif.** On **perturbe l'octet voisin** `C'[B-2]` et on
re-interroge. Un padding authentique de longueur 1 ne concerne que le dernier
octet : il reste valide. Un faux positif « `02 02` » devient invalide. On
distingue ainsi le vrai cas. (Implémenté dans
[`decrypt_block._chercher_octet`](../src/attack/decrypt_block.py).)

---

## 3. Architecture logicielle

```
src/
├── crypto/
│   ├── padding.py      PKCS#7 pad / unpad / is_padding_valid (fait main)
│   └── aes_cbc.py      encrypt / decrypt — CBC reconstruit à la main
├── oracle/
│   ├── local_oracle.py PaddingOracle.query(iv, ct) -> bool  (en mémoire)
│   └── http_oracle.py  serveur Flask vulnérable + client HttpOracle
└── attack/
    ├── decrypt_block.py recover_intermediate / decrypt_one_block (un bloc)
    └── attack.py        attack(oracle, iv, ciphertext) -> clair (multi-blocs)
demo/
├── demo_cli.py         démonstration rich octet par octet
└── benchmark.py        mesure des appels oracle / octet / temps
tests/                  81 tests pytest
```

### 3.1 Choix techniques

| Choix | Justification |
|---|---|
| **Python 3** | Lisible pour la soutenance, écosystème crypto mûr. |
| `cryptography` | AES bas niveau, fiable et audité. |
| **Padding fait main** | C'est l'objet d'étude : il ne faut pas le déléguer. |
| **CBC fait main** | Le chaînage XOR est précisément ce que l'attaque exploite. |
| **Interface `query(iv, ct) -> bool`** | L'attaque ignore le transport (local vs HTTP). |

### 3.2 Point d'implémentation : AES « un bloc » via ECB

Le mode CBC est reconstruit **à la main**. Pour appliquer `E_k` / `D_k` sur un
seul bloc, nous utilisons la primitive AES de la bibliothèque en mode **ECB**,
**uniquement comme boîte noire sur 16 octets**. ECB n'est **jamais** employé
comme mode de chiffrement d'un message : le chaînage et le padding sont écrits
explicitement dans [`aes_cbc.py`](../src/crypto/aes_cbc.py). C'est un choix
pédagogique assumé et documenté dans le code.

### 3.3 Invariant de sécurité du projet

Le module `attack/` **n'importe jamais la clé**. Il ne reçoit que l'oracle,
l'IV et le chiffré. Un test (`test_cle_jamais_dans_l_attaque`) inspecte le code
source pour garantir cet invariant : la récupération du clair ne doit rien
devoir à la connaissance de `k`.

---

## 4. L'oracle vulnérable

L'oracle détient la clé et n'expose qu'un bit. En HTTP :

```
POST /oracle   {"iv": "<hex>", "ciphertext": "<hex>"}
  -> 200 {"valid": true}    padding valide
  -> 403 {"valid": false}   padding invalide
```

Point crucial (encadré du sujet) : l'oracle **ne distingue pas** « padding
invalide » de « déchiffrement incohérent » autrement que par ce bit. La réponse
ne contient jamais le clair ni la cause de l'échec. C'est exactement la fuite
minimale que l'attaque suffit à exploiter.

---

## 5. Résultats

### 5.1 Démonstration

La commande

```bash
python demo/demo_cli.py --mode local --message "Message secret EMSI"
```

affiche le clair se remplissant octet par octet, puis :

```
Clair reconstruit (hex) :
4d 65 73 73 61 67 65 20 73 65 63 72 65 74 20 45 4d 53 49 0d 0d 0d 0d 0d 0d ...
Clair reconstruit (texte) :
Message secret EMSI·············
---
Clair récupéré : Message secret EMSI
Identique au secret original : OUI ✅
Appels à l'oracle : 4118  (~217 / octet de clair)
Temps total : 0.25 s
```

On reconnaît en fin de clair les octets de padding `0d` (= 13), ensuite retirés.
L'attaque fonctionne de façon identique via l'oracle **HTTP** (serveur Flask
réel), preuve de l'indépendance au transport.

### 5.2 Complexité mesurée (benchmark)

Oracle local, moyenne sur 5 répétitions par taille
(voir [docs/benchmark.md](benchmark.md)) :

| Clair (o) | Chiffré (o) | Appels oracle (moy) | Appels / octet | Temps (ms) |
|---|---|---|---|---|
| 1 | 16 | 2066 | 129.2 | 90 |
| 16 | 32 | 3965 | 123.9 | 174 |
| 32 | 48 | 5747 | 119.7 | 232 |
| 48 | 64 | 7557 | 118.1 | 331 |
| 64 | 80 | 10727 | 134.1 | 467 |
| 100 | 112 | 15482 | 138.2 | 590 |

**Analyse.** Pour chaque octet, le brute-force essaie au plus 256 valeurs et
réussit après ~128 en moyenne, plus ~1 requête de confirmation (faux positif).
On attend donc **~128 appels/octet**, borné par **256·B par bloc**. Les mesures
(~118–138) collent à la théorie. Le coût est **linéaire** en la taille du
chiffré et **totalement indépendant de la clé**.

---

## 6. Contre-mesures

L'attaque n'est possible que parce que le destinataire (i) vérifie le padding
**avant** d'authentifier, et (ii) laisse fuir le résultat de cette
vérification. On neutralise la menace à trois niveaux.

### 6.1 Authentifier le chiffré — ordre MAC/chiffrement

- **MAC-then-Encrypt** (SSL/TLS historique) : on chiffre `message || MAC`. Le
  déchiffrement doit **d'abord** retirer le padding → la vérification du padding
  a lieu avant celle du MAC : **vulnérable** (c'est le contexte de Vaudenay).
- **Encrypt-then-MAC (EtM)** ✅ : on calcule le MAC **sur le chiffré**
  (`IV || C`). Le destinataire **vérifie le MAC d'abord** ; si un attaquant
  falsifie `C'`, le MAC échoue et le padding n'est **jamais** examiné. L'oracle
  disparaît. C'est la construction recommandée (RFC 7366 pour TLS).
- **Encrypt-and-MAC** : MAC sur le clair, transmis à part — n'empêche pas la
  vérification du padding, donc **insuffisant** ici.

### 6.2 Chiffrement authentifié (AEAD)

La vraie solution moderne : utiliser une primitive **AEAD** qui lie chiffrement
et intégrité par construction, comme **AES-GCM** ou **ChaCha20-Poly1305**. Il
n'y a plus de padding PKCS#7 (GCM est un mode flot via CTR) et toute
falsification est rejetée par le tag d'authentification avant tout traitement.
C'est la recommandation par défaut aujourd'hui (TLS 1.3 n'autorise plus que des
AEAD).

### 6.3 Ne pas fuir le bit (défense en profondeur)

Si l'on doit garder CBC + MAC :

- **Messages d'erreur identiques** : même réponse pour « padding invalide » et
  « MAC invalide » (ne pas distinguer les deux cas vers l'extérieur).
- **Temps constant** : vérifier padding **et** MAC en temps indépendant de la
  cause de l'échec, sinon on recrée un oracle *temporel* (c'est la faille
  **Lucky Thirteen**, 2013, qui a contourné des correctifs naïfs par le timing).
- **Comparaisons à temps constant** pour le MAC (`hmac.compare_digest`).

> Ces mesures (6.3) colmatent le canal ; **6.1/6.2 suppriment la cause**. En
> pratique : préférer un AEAD, ou à défaut Encrypt-then-MAC.

---

## 7. Conclusion

Nous avons implémenté de bout en bout l'attaque de Vaudenay et démontré qu'un
unique bit de retour — « padding valide ? » — suffit à déchiffrer un message
AES-CBC complet **sans la clé**, à un coût linéaire (~128 requêtes/octet) et
reproductible. Le projet illustre une leçon centrale de la cryptographie
appliquée : **chiffrer ne suffit pas, il faut authentifier** — et le faire dans
le bon ordre, en temps constant, idéalement via une primitive AEAD.

### Cadre éthique

Ce travail est **strictement académique**. Tout s'exécute en local, sur des
données générées par le projet. L'oracle HTTP est un serveur volontairement
vulnérable, écrit pour la démonstration et lié à `127.0.0.1`. Aucune cible
réelle ni aucun service tiers n'est impliqué. La finalité est pédagogique :
comprendre la faille pour savoir la prévenir.

---

## Références

1. S. Vaudenay, *Security Flaws Induced by CBC Padding — Applications to SSL,
   IPSEC, WTLS...*, EUROCRYPT 2002, LNCS 2332, p. 534–545.
2. N. AlFardan, K. Paterson, *Lucky Thirteen: Breaking the TLS and DTLS Record
   Protocols*, IEEE S&P 2013.
3. B. Möller, T. Duong, K. Kotowicz, *This POODLE Bites: Exploiting the SSL 3.0
   Fallback*, 2014.
4. RFC 5652 (CMS, §6.3 — padding), RFC 7366 (Encrypt-then-MAC pour TLS).
