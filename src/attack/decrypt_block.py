"""Attaque de Vaudenay sur UN bloc.

⚠️ Projet académique. Ce module n'a JAMAIS accès à la clé : il ne connaît que
l'oracle (``query(iv, ciphertext) -> bool``), l'IV/bloc précédent et le bloc
cible. C'est la contrainte centrale du sujet (section 5, point 4).

Rappel (section 2 du sujet)
---------------------------
Pour un bloc cible ``C_i`` et un bloc précédent ``C_{i-1}`` :

    P_i = D_k(C_i) XOR C_{i-1}

On note ``I = D_k(C_i)`` la **valeur intermédiaire** (inconnue, dépend de la
clé). L'attaquant fabrique un bloc précédent falsifié ``C'`` et soumet à
l'oracle le chiffré ``C' || C_i``. L'oracle déchiffre :

    P' = I XOR C'

et répond « padding valide ? ». En forçant un padding de longueur ``pad``
(``0x01``, puis ``0x02 0x02``, …) l'attaquant déduit ``I`` octet par octet,
de droite à gauche :

    pour l'octet k :  P'[k] = pad  =>  I[k] = C'[k] XOR pad

Une fois ``I`` connu, le vrai clair s'obtient avec le vrai bloc précédent :

    P_i = I XOR C_{i-1}^{original}
"""

from src.crypto.padding import TAILLE_BLOC


def recover_intermediate(oracle, c_target: bytes, block_size: int = TAILLE_BLOC,
                         on_byte=None, on_event=None) -> bytes:
    """Récupère la valeur intermédiaire ``I = D_k(C_target)`` via l'oracle.

    ``oracle`` : objet avec ``query(iv, ciphertext) -> bool``.
    ``c_target`` : bloc chiffré cible (``block_size`` octets).

    Ne dépend ni de la clé ni du vrai bloc précédent : ``I`` est intrinsèque au
    bloc cible. On utilise un bloc falsifié ``c_prime`` comme « IV » soumis à
    l'oracle avec ``c_target`` comme unique bloc de chiffré.
    """
    if len(c_target) != block_size:
        raise ValueError("bloc cible de taille block_size attendu")

    I = bytearray(block_size)          # valeur intermédiaire reconstruite
    c_prime = bytearray(block_size)    # bloc précédent falsifié

    # On traite les positions de droite à gauche : k = B-1, B-2, ..., 0.
    for k in range(block_size - 1, -1, -1):
        pad = block_size - k           # padding visé : 1, 2, 3, ...

        # Pré-remplir les octets déjà connus (à droite de k) pour qu'ils
        # produisent la valeur de padding `pad` : C'[j] = I[j] XOR pad.
        for j in range(k + 1, block_size):
            c_prime[j] = I[j] ^ pad

        trouve = _chercher_octet(oracle, c_prime, c_target, k, pad, block_size)
        if trouve is None:
            raise RuntimeError(
                f"aucun octet valide trouvé en position {k} (padding {pad})"
            )

        c_prime[k] = trouve
        # P'[k] = pad = I[k] XOR C'[k]  =>  I[k] = C'[k] XOR pad
        I[k] = trouve ^ pad
        if on_event is not None:
            # Rappel optionnel (démo) : détail complet de la déduction de
            # l'octet k — position, padding visé, octet falsifié accepté,
            # octet de valeur intermédiaire. N'altère jamais l'attaque.
            on_event({"k": k, "pad": pad, "cprime": trouve, "I": I[k]})
        if on_byte is not None:
            # Rappel optionnel (démo) : octet k de la valeur intermédiaire
            # tout juste reconstruit. N'altère pas l'attaque.
            on_byte(k, I[k])

    return bytes(I)


def _chercher_octet(oracle, c_prime, c_target, k, pad, block_size):
    """Brute-force l'octet ``C'[k]`` (0..255) rendant le padding valide.

    Gère le **faux positif** du dernier octet (``pad == 1``) : un padding
    ``0x01`` peut être accidentellement valide si le déchiffrement produit en
    réalité ``...0x02 0x02`` ou tout autre padding plus long. Pour lever
    l'ambiguïté, on perturbe l'octet voisin ``C'[k-1]`` : si le padding reste
    valide, le ``0x01`` était bien réel.
    """
    for candidat in range(256):
        c_prime[k] = candidat
        if not oracle.query(bytes(c_prime), bytes(c_target)):
            continue

        # Padding annoncé valide. Vérifier qu'il s'agit bien de `pad` et non
        # d'un faux positif (surtout pour pad == 1).
        if k == 0:
            # Dernière position : plus de voisin à gauche, pas d'ambiguïté
            # possible (tous les autres octets sont déjà forcés).
            return candidat

        # Perturber l'octet de gauche et re-tester : un vrai padding de
        # longueur `pad` ne touche pas l'octet k-1, donc reste valide.
        original = c_prime[k - 1]
        c_prime[k - 1] = original ^ 0xFF
        confirme = oracle.query(bytes(c_prime), bytes(c_target))
        c_prime[k - 1] = original  # restaurer

        if confirme:
            return candidat
        # Sinon : faux positif, on continue la recherche.

    return None


def decrypt_one_block(
    oracle, c_prev: bytes, c_target: bytes, block_size: int = TAILLE_BLOC,
    on_byte=None, on_event=None,
) -> bytes:
    """Déchiffre un bloc : ``P = I XOR c_prev`` où ``I = D_k(c_target)``.

    ``c_prev`` est le **vrai** bloc précédent (ou l'IV pour le premier bloc).
    La clé n'intervient jamais.

    ``on_byte`` : rappel optionnel ``(position_dans_le_bloc, octet_clair)``
    appelé à chaque octet reconstruit (pour une démo animée).
    """
    if len(c_prev) != block_size:
        raise ValueError("bloc précédent de taille block_size attendu")

    cb = None
    if on_byte is not None:
        # recover_intermediate fournit I[k] ; on en déduit le clair P[k].
        def cb(k, i_byte):
            on_byte(k, i_byte ^ c_prev[k])

    ev = None
    if on_event is not None:
        # Enrichit chaque événement de déduction avec le clair P[k] et l'octet
        # du vrai bloc précédent (connu ici seulement) : P[k] = I[k] XOR c_prev[k].
        def ev(d):
            on_event({**d, "P": d["I"] ^ c_prev[d["k"]], "cprev": c_prev[d["k"]]})

    I = recover_intermediate(oracle, c_target, block_size, on_byte=cb, on_event=ev)
    return bytes(i ^ c for i, c in zip(I, c_prev))
