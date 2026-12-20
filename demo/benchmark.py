"""Benchmark de l'attaque de Vaudenay (oracle local).

Mesure, pour plusieurs tailles de message, le nombre d'appels à l'oracle
(total et moyenne par octet de chiffré) et le temps d'exécution. Chaque taille
est moyennée sur plusieurs répétitions (clés/IV aléatoires) pour lisser le
hasard du brute-force.

Produit un tableau Markdown, affiché et écrit dans ``docs/benchmark.md`` pour
le rapport.

Rappel théorique
----------------
Pour récupérer un octet, l'attaquant essaie au plus 256 valeurs de ``C'[k]``,
et trouve la bonne après ~128 essais en moyenne. Chaque octet trouvé coûte en
plus ~1 requête de confirmation (levée du faux positif). On attend donc de
l'ordre de **~128 appels/octet** en moyenne, borné par **256·B par bloc**.

Usage : python demo/benchmark.py
"""

import os
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

from src.attack.attack import attack
from src.crypto.aes_cbc import encrypt
from src.oracle.local_oracle import PaddingOracle

TAILLES = [1, 16, 32, 48, 64, 100]
REPETITIONS = 5


def _mesure_une(longueur: int):
    """Une attaque : renvoie (appels_oracle, octets_chiffre, duree_s)."""
    key, iv = os.urandom(16), os.urandom(16)
    message = os.urandom(longueur)
    ct = encrypt(key, iv, message)
    oracle = PaddingOracle(key)

    debut = time.monotonic()
    clair = attack(oracle, iv, ct)
    duree = time.monotonic() - debut

    assert clair == message, "l'attaque doit récupérer le clair exact"
    return oracle.calls, len(ct), duree


def main():
    lignes = []
    print("Benchmark de l'attaque (oracle local) — "
          f"{REPETITIONS} répétitions par taille\n")

    entete = (
        "| Clair (o) | Chiffré (o) | Appels oracle (moy) | Appels / octet chiffré | Temps (ms) |"
    )
    sep = "|---|---|---|---|---|"
    print(entete)
    print(sep)
    lignes += [entete, sep]

    for longueur in TAILLES:
        appels, octets_ct, durees = [], None, []
        for _ in range(REPETITIONS):
            a, oct_ct, d = _mesure_une(longueur)
            appels.append(a)
            octets_ct = oct_ct
            durees.append(d)
        moy_appels = statistics.mean(appels)
        par_octet = moy_appels / octets_ct
        moy_ms = statistics.mean(durees) * 1000
        ligne = (
            f"| {longueur} | {octets_ct} | {moy_appels:.0f} "
            f"| {par_octet:.1f} | {moy_ms:.1f} |"
        )
        print(ligne)
        lignes.append(ligne)

    # Écriture du rapport.
    sortie = Path(__file__).resolve().parent.parent / "docs" / "benchmark.md"
    contenu = (
        "# Benchmark — attaque par oracle de padding (Vaudenay)\n\n"
        f"Oracle **local** (en mémoire), moyenne sur **{REPETITIONS} répétitions** "
        "par taille (clés/IV aléatoires).\n\n"
        + "\n".join(lignes)
        + "\n\n**Lecture.** Le coût est proportionnel à la taille du chiffré, "
        "autour de ~128 appels par octet (brute-force d'un octet : ~128 essais "
        "moyens, borné par 256), plus une requête de confirmation par octet pour "
        "lever les faux positifs. Le coût ne dépend jamais de la clé.\n"
    )
    sortie.write_text(contenu, encoding="utf-8")
    print(f"\nTableau écrit dans {sortie}")


if __name__ == "__main__":
    main()
