# Benchmark — attaque par oracle de padding (Vaudenay)

Oracle **local** (en mémoire), moyenne sur **5 répétitions** par taille (clés/IV aléatoires).

| Clair (o) | Chiffré (o) | Appels oracle (moy) | Appels / octet chiffré | Temps (ms) |
|---|---|---|---|---|
| 1 | 16 | 2099 | 131.2 | 51.2 |
| 16 | 32 | 4265 | 133.3 | 86.9 |
| 32 | 48 | 6434 | 134.0 | 140.9 |
| 48 | 64 | 8226 | 128.5 | 157.1 |
| 64 | 80 | 9996 | 125.0 | 190.1 |
| 100 | 112 | 15139 | 135.2 | 298.9 |

**Lecture.** Le coût est proportionnel à la taille du chiffré, autour de ~128 appels par octet (brute-force d'un octet : ~128 essais moyens, borné par 256), plus une requête de confirmation par octet pour lever les faux positifs. Le coût ne dépend jamais de la clé.
