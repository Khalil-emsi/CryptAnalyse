# Soutenance — Attaque par oracle de padding (Vaudenay)

**Sujet 15 — Réalisé par Walid BENHACHIMI & Khalil AARABA**
**EMSI · Honoris United Universities**
Durée visée : **10–15 min** + questions. Démo live incluse.

---

> Support projetable : **docs/presentation.pdf** (10 slides 16:9, généré par
> `python docs/make_slides.py`). Deck resserré pour une soutenance à deux :
> ~5 slides par intervenant. Le plan ci-dessous suit ce support.

## Plan d'exposé (≈ 12 min)

| Slide | Section | Qui | Durée | Message à faire passer |
|---|---|---|---|---|
| 1 | Titre | — | 0.5 min | Cadrer le sujet. |
| 2 | Le problème | A | 1.5 min | Chiffrer ≠ sécuriser : un bit de fuite casse tout. |
| 3 | Rappels CBC, PKCS#7, malléabilité | A | 2 min | Déchiffrement, padding, le levier. |
| 4 | Modèle de menace & oracle | A | 1.5 min | Ce que sait l'attaquant ; ce qu'est un oracle. |
| 5 | Principe de l'attaque | A | 2 min | I = D_k(C), forcer un padding valide. |
| 6 | **Exemple numérique réel** | B | 1.5 min | Un octet retrouvé, vrais hex. |
| 7 | **Démo live** | B | 2 min | Voir le clair se reconstruire sans la clé. |
| 8 | Résultats & complexité | B | 1 min | ~128 appels/octet, indépendant de la clé. |
| 9 | Contre-mesures & impact réel | B | 1.5 min | EtM, AEAD, temps constant ; BEAST/Lucky13/POODLE. |
| 10 | Conclusion & questions | B | 0.5 min | Authentifier, dans le bon ordre. |

> Répartition suggérée : **A** (intervenant 1) pose le problème et la théorie
> (slides 2–5), **B** (intervenant 2) démontre et conclut (slides 6–10).

---

## 1. Accroche

> « Et si, sans jamais connaître la clé, on pouvait lire un message chiffré —
> juste en demandant *oui/non* : “ce padding est-il correct ?” »

C'est exactement ce que Vaudenay a démontré en 2002. Descendants : POODLE,
Lucky Thirteen.

## 2. Rappels (slide avec le schéma)

- CBC : `P_i = D_k(C_i) XOR C_{i-1}`.
- PKCS#7 : `n` octets valant `n`. Montrer un exemple concret (`... 0d 0d 0d`).
- Insister : le destinataire **vérifie le padding au déchiffrement**.

## 3. L'oracle

- Définition : un service qui réagit différemment selon la validité du padding
  (erreur, code HTTP, **temps**…).
- Notre oracle : `POST /oracle → 200 / 403`. Un seul bit. Jamais le clair.

## 4. Principe (cœur de l'exposé)

- Valeur intermédiaire `I = D_k(C)` : **ne dépend que de C**, pas du bloc
  précédent → on peut falsifier `C'`.
- `P' = I XOR C'`. On cherche `C'[15]` qui donne padding valide → `P'[15]=0x01`
  → `I[15] = C'[15] XOR 0x01`.
- Octet par octet, de droite à gauche, en forçant `0x02 0x02`, `0x03 0x03 0x03`…
- Puis `P = I XOR C_{i-1}^{original}`.
- **Mentionner le faux positif** et comment on le lève (perturber l'octet
  voisin). Montre la rigueur de l'implémentation.

> Tableau noir / slide : refaire le XOR du dernier octet à la main.

## 5. Démo live (le moment fort)

**Commande :**
```bash
python demo/demo_cli.py --mode local --message "Message secret EMSI"
```

À commenter pendant que ça tourne :
- clé/IV **aléatoires**, générés à l'instant ;
- l'attaque ne reçoit **que** l'oracle, l'IV et le chiffré ;
- le clair se **remplit octet par octet** sous nos yeux ;
- en bas : compteur d'appels + temps.

**Plan B (si réseau/temps) :** mode `local` (0,25 s). Si on veut montrer le
réalisme HTTP : `--mode http` (prévoir ~30 s, lancer en avance).

**Phrase de clôture de démo :** « Clair récupéré, identique à l'original, et la
clé n'a jamais quitté la victime. »

## 6. Résultats

- ~128 appels/octet (mesuré 118–138), linéaire, **indépendant de la clé**.
- Montrer le tableau [benchmark.md](benchmark.md).
- 81 tests verts (primitives, oracle, attaque, cas limites, faux positif forcé).

## 7. Contre-mesures (ce que le jury attend)

1. **Encrypt-then-MAC** : vérifier le MAC **avant** le padding → plus d'oracle.
2. **AEAD (AES-GCM / ChaCha20-Poly1305)** : intégrité par construction, plus de
   padding PKCS#7. Recommandation moderne (TLS 1.3 = AEAD uniquement).
3. **Défense en profondeur** : erreurs indistinctes + **temps constant**
   (sinon → oracle temporel, cf. Lucky Thirteen).

## 8. Conclusion

- Chiffrer ne suffit pas : **authentifier**, et **dans le bon ordre**.
- Cadre **éthique** : tout en local, données de test, aucune cible réelle.

---

## Questions probables du jury (préparées)

- **« Pourquoi I ne dépend-il pas du bloc précédent ? »**
  Parce que `I = D_k(C)` : le déchiffrement de bloc est appliqué à `C` seul ; le
  XOR avec `C_{i-1}` vient *après* et c'est nous qui le contrôlons.

- **« Combien de requêtes au pire ? »**
  256 par octet au pire, ~128 en moyenne ; borné par 256·B par bloc. Linéaire en
  la taille du message.

- **« Et si l'oracle ne renvoie pas d'erreur mais répond plus lentement ? »**
  C'est un **oracle temporel** : même attaque. D'où l'exigence de temps
  constant (Lucky Thirteen).

- **« Pourquoi avoir réécrit CBC et le padding à la main ? »**
  Ce sont précisément les objets attaqués ; les déléguer masquerait le
  mécanisme. AES n'est utilisé que comme primitive un-bloc.

- **« AES-GCM a-t-il un padding ? »**
  Non : GCM est un mode basé sur CTR (chiffrement en flot) + tag Poly1305/GHASH.
  Pas de padding → pas d'oracle de padding.

- **« L'attaque marche-t-elle sur le premier bloc ? »**
  Oui, en utilisant l'**IV** comme bloc précédent. Si l'IV est inconnu, on
  récupère quand même `I` ; seul le tout premier bloc de clair reste masqué par
  l'IV.

---

## Check-list matérielle avant la soutenance

- [ ] `.venv` activé, `pip install -r requirements.txt` fait.
- [ ] `python -m pytest` lancé une fois (vert) la veille.
- [ ] Terminal en UTF-8 (sinon emojis cassés) — ou prévoir une capture.
- [ ] Démo `--mode local` répétée au moins une fois.
- [ ] Slides : schéma CBC, schéma XOR dernier octet, tableau benchmark.
