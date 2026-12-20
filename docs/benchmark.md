# Benchmark — attaque par oracle de padding (Vaudenay)

Oracle **local** (en mémoire), moyenne sur **5 répétitions** par taille (clés/IV aléatoires).

| Clair (o) | Chiffré (o) | Appels oracle (moy) | Appels / octet chiffré | Temps (ms) |
|---|---|---|---|---|
| 1 | 16 | 2066 | 129.2 | 89.9 |
| 16 | 32 | 3965 | 123.9 | 174.0 |
| 32 | 48 | 5747 | 119.7 | 231.7 |
| 48 | 64 | 7557 | 118.1 | 331.0 |
| 64 | 80 | 10727 | 134.1 | 466.6 |
| 100 | 112 | 15482 | 138.2 | 590.0 |

**Lecture.** Le coût est proportionnel à la taille du chiffré, autour de ~128 appels par octet (brute-force d'un octet : ~128 essais moyens, borné par 256), plus une requête de confirmation par octet pour lever les faux positifs. Le coût ne dépend jamais de la clé.
