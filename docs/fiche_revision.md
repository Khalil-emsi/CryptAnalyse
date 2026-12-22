# Fiche de révision — Oracle de padding (Vaudenay)

**Projet de Cryptanalyse — Sujet 15** · Walid BENHACHIMI & Khalil AARABA
EMSI — Honoris United Universities

> Fiche de synthèse pour comprendre et réviser **tout** le projet : ce qu'il
> fait, comment il marche, et quoi répondre au jury. À lire avant la soutenance.

---

## 1. Le projet en une phrase

On **implémente et on démontre** l'attaque de **Serge Vaudenay** (EUROCRYPT
2002) : un attaquant qui **ne connaît pas la clé** peut **déchiffrer tout un
message AES-CBC**, uniquement en demandant de façon répétée à un serveur
« ce déchiffré a-t-il un **bourrage valide** ? » (réponse = **1 bit** : oui/non).

**La leçon :** chiffrer ≠ protéger. Sans intégrité/authentification, le
destinataire devient lui-même un outil de déchiffrement. La bonne réponse
aujourd'hui tient en un mot : **AEAD**.

---

## 2. Le vocabulaire indispensable

| Terme | À retenir |
|---|---|
| **AES** | Chiffrement par blocs de **16 octets** (128 bits). Jamais cassé ici. |
| **Bloc** | AES ne chiffre qu'**un** bloc de 16 octets à la fois. |
| **Mode CBC** | Enchaîne les blocs par XOR pour traiter un message long. |
| **IV** | Bloc public et imprévisible qui amorce le chaînage (« bloc n°0 »). |
| **PKCS#7** | Bourrage : s'il manque `p` octets, on ajoute `p` octets valant tous `p`. |
| **Oracle de padding** | Système qui **laisse fuir** si le bourrage est valide ou non. |
| **Valeur intermédiaire `I`** | `I = D_k(C)` : la sortie brute du déchiffrement d'un bloc, **avant** le XOR. **C'est la cible de l'attaque.** |
| **Malléabilité** | Modifier un octet du chiffré modifie de façon **prévisible** le clair. |
| **MAC / AEAD** | Mécanismes d'intégrité ; AEAD (AES-GCM) = la contre-mesure moderne. |

---

## 3. Comment ça marche (le cœur à maîtriser)

### CBC — chiffrement et déchiffrement
- Chiffrer : `C_i = E_k(P_i ⊕ C_{i-1})`  (avec `C_0 = IV`)
- Déchiffrer : `P_i = D_k(C_i) ⊕ C_{i-1}`

### La valeur intermédiaire — l'idée clé
On pose `I_i = D_k(C_i)`. Alors : **`P_i = I_i ⊕ C_{i-1}`**.

> **Point crucial :** `I_i` ne dépend QUE de `C_i` et de la clé. Elle **ne dépend
> pas** du bloc précédent `C_{i-1}`. Donc si l'attaquant **remplace** `C_{i-1}`
> par un bloc `C'` de son choix, `I_i` ne bouge pas — seul le XOR final change.
> C'est ce levier qui rend l'attaque possible.

### PKCS#7 — pourquoi ça fuit
À la réception, le serveur retire le bourrage et **vérifie** qu'il est correct
(dernier octet `p` ∈ [1,16], et les `p` derniers octets valent tous `p`). S'il
réagit différemment selon que le bourrage est bon ou mauvais (code HTTP, erreur,
**temps de réponse**…), il devient un **oracle**.

---

## 4. L'attaque, en 4 temps

**Objectif : trouver `I_i` octet par octet, de droite à gauche. Sans la clé.**

1. **Dernier octet.** On envoie `C' ‖ C_i` (C' nul). On fait varier `C'[15]` de
   `00` à `FF`. Pour une valeur, l'oracle dit « valide » → c'est (presque
   toujours) que `P'[15] = 0x01`. Donc **`I_i[15] = C'[15] ⊕ 0x01`**.

2. **On remonte.** Pour viser un bourrage `02 02`, on **force** l'octet déjà
   connu (`C'[15] = I_i[15] ⊕ 0x02`) puis on brute-force `C'[14]`. Pour la
   position `k`, bourrage visé `pad = 16 − k` :
   - forcer les octets connus : `C'[j] = I_i[j] ⊕ pad`
   - brute-forcer `C'[k]` jusqu'à « valide » → `I_i[k] = C'[k] ⊕ pad`

3. **Du `I` au vrai clair.** Une fois `I_i` connue, on XOR avec le **vrai** bloc
   précédent : **`P_i = I_i ⊕ C_{i-1}`** (ou l'IV pour le 1er bloc).

4. **Tout le message.** On répète sur chaque bloc (indépendants → parallélisable),
   puis on retire le bourrage PKCS#7 final.

---

## 5. Le piège du faux positif (question classique du jury)

Au tout dernier octet (`pad = 1`), l'oracle peut accepter non pas à cause de
`0x01`, mais d'un bourrage **accidentel** `02 02` (si l'octet voisin déchiffré
vaut déjà `0x02`).

**Solution : on perturbe l'octet voisin** `C'[14]` (XOR `0xFF`) et on re-demande.
- Bourrage réel `01` → l'octet voisin n'est pas concerné → **reste valide** → confirmé.
- Faux positif `02 02` → on casse le 2e octet → **devient invalide** → on rejette.

Coût : 1 requête de plus par octet, négligeable.

---

## 6. Les chiffres clés à citer

| Donnée | Valeur |
|---|---|
| Coût théorique | **~128 appels oracle / octet** de clair (128 = moyenne d'un brute-force 0–255) |
| Coût mesuré | **118 à 138** appels / octet (encadre bien les 128) |
| Par bloc (16 o) | ≤ 4096 au pire, ~2048 en moyenne |
| Complexité | **Linéaire** en la taille du message |
| Dépendance à la clé | **Aucune** — AES-128/192/256 : même coût |
| Tests | **81 tests pytest**, tous verts |

**Pourquoi c'est important :** la faille est **structurelle** (mode + protocole),
pas dans AES. La primitive n'est jamais cassée.

---

## 7. Ce que fait le projet (architecture)

| Module | Rôle |
|---|---|
| `src/crypto/padding.py` | PKCS#7 fait main : `pad` / `unpad` / `is_padding_valid`. |
| `src/crypto/aes_cbc.py` | CBC **reconstruit à la main** (AES-ECB utilisé en boîte noire **1 bloc**). |
| `src/oracle/local_oracle.py` | L'oracle en mémoire : `query(iv, ct) → bool`. |
| `src/oracle/http_oracle.py` | Même oracle exposé en **HTTP** (Flask) + client. |
| `src/attack/decrypt_block.py` | Récupère `I` d'**un** bloc (le cœur de l'attaque). |
| `src/attack/attack.py` | Attaque **multi-blocs** complète. |
| `demo/demo_cli.py` | Démo visuelle, octet par octet (`rich`). |
| `demo/benchmark.py` | Mesure appels / octet / temps. |

**Invariant à mettre en avant :** le module `attack/` **n'importe jamais la clé**.
Un test (`test_cle_jamais_dans_l_attaque`) lit le code source et échoue si le mot
`key` y apparaît. → Preuve que le clair est retrouvé **sans** la clé.

> **Pourquoi ECB dans le code ?** Pour appliquer `E_k`/`D_k` sur **un seul bloc**.
> ECB n'est **jamais** le mode de chiffrement du message : le chaînage et le
> bourrage sont écrits à la main. C'est **volontaire et pédagogique** (ce serait
> une faute en production). ⚠️ L'avertissement de sécurité sur ECB est **attendu**.

---

## 8. Comment lancer (démo)

```
# Interface web animee (la plus parlante pour le jury) -> http://127.0.0.1:5001
python demo/web_app.py

# Démo locale (attaque octet par octet, affichage rich)
python demo/demo_cli.py --mode local --message "Message secret EMSI"

# Via l'oracle HTTP réel (prouve l'indépendance au transport)
python demo/demo_cli.py --mode http --message "Message secret EMSI"

# Les 81 tests
pytest -q

# Le banc de mesure
python demo/benchmark.py
```

Sortie attendue : le clair se reconstruit octet par octet, puis « Identique au
secret original : OUI » et le nombre d'appels à l'oracle.

---

## 9. Contre-mesures (du plus fort au plus défensif)

| Niveau | Mesure | Effet |
|---|---|---|
| **1. Supprime la cause** | **Encrypt-then-MAC** | Vérifier le MAC **avant** le padding : chiffré falsifié rejeté → **pas de déchiffrement, pas d'oracle**. |
| **1. Supprime la cause** | **AEAD (AES-GCM)** | Intégrité par construction, **plus de bourrage** → oracle impossible. **TLS 1.3**. |
| **2. Colmate le canal** | Erreurs identiques + **temps constant** | Ne plus distinguer « bad padding » de « bad MAC », même en **temps** (sinon → Lucky Thirteen). |

**À ne pas faire :** croire que « c'est chiffré donc sûr » ; renvoyer une erreur
« bad padding » explicite ; ne corriger que le message en laissant fuir le
**temps** ; réinventer un chiffrement authentifié à la main.

**Histoire (à citer) :** 2002 Vaudenay → 2010 attaques web (ASP.NET) → 2011
BEAST → 2013 **Lucky Thirteen** (oracle **temporel**) → 2014 POODLE → 2018
**TLS 1.3 supprime CBC** et impose l'AEAD.

---

## 10. Questions probables du jury (+ réponses courtes)

- **« L'attaque casse-t-elle AES ? »** → Non. AES n'est jamais attaqué. La faille
  est dans la **composition** mode CBC + PKCS#7 + protocole qui fuit.
- **« Combien d'infos par requête ? »** → **1 bit** (valide / invalide).
- **« Pourquoi 128 par octet ? »** → Moyenne d'un brute-force uniforme sur 0–255.
- **« Et si on ne connaît pas l'IV ? »** → On récupère tout **sauf le 1er bloc**.
- **« Pourquoi commencer par le dernier octet ? »** → Parce que PKCS#7 se vérifie
  par la **fin** ; un bourrage de longueur 1 (`01`) est le cas le plus simple.
- **« La meilleure défense ? »** → **AEAD** (AES-GCM) ; à défaut Encrypt-then-MAC
  à temps constant.
- **« C'est éthique ? »** → Oui : 100 % **local**, données générées par le projet,
  oracle sur `127.0.0.1`, aucune cible réelle. **Défensif par l'exemple.**

---

## 11. Répartition en soutenance (indicatif)

| Présentateur | Slides | Thèmes |
|---|---|---|
| **A (Walid)** | 1–5 | Contexte, CBC/PKCS#7, oracle, principe, exemple pas à pas |
| **B (Khalil)** | 6–9 | Démo, résultats mesurés, contre-mesures, conclusion |

**Phrase de clôture à retenir :** *« Un seul bit de fuite déchiffre tout, sans la
clé. La faille est structurelle — la réponse tient en un mot : AEAD. »*
