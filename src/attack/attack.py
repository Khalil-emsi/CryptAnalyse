"""Attaque de Vaudenay complète (message multi-blocs).

⚠️ Projet académique. Ce module ne reçoit JAMAIS la clé : il ne connaît que
l'oracle (``query(iv, ciphertext) -> bool``), l'IV et le chiffré.

Principe
--------
Un chiffré CBC est une suite de blocs ``C_1 C_2 ... C_n``. Pour chaque bloc
cible ``C_i`` on applique l'attaque sur un bloc (Sprint 3) en utilisant le bloc
précédent ``C_{i-1}`` comme bloc de chaînage — et l'IV pour le tout premier
bloc. On concatène les clairs obtenus, puis on retire le padding PKCS#7 final.
"""

from typing import Callable, Optional

from src.attack.decrypt_block import decrypt_one_block, recover_intermediate
from src.crypto.padding import TAILLE_BLOC, pkcs7_unpad


def _blocs(data: bytes, taille: int = TAILLE_BLOC):
    return [data[i : i + taille] for i in range(0, len(data), taille)]


def attack(
    oracle,
    iv: bytes,
    ciphertext: bytes,
    block_size: int = TAILLE_BLOC,
    on_block: Optional[Callable[[int, bytes], None]] = None,
    on_byte: Optional[Callable[[int, int], None]] = None,
    on_event: Optional[Callable[[dict], None]] = None,
) -> bytes:
    """Déchiffre entièrement ``ciphertext`` via l'oracle, sans la clé.

    ``iv`` : vecteur d'initialisation (bloc précédent du 1er bloc).
    ``on_block`` : rappel optionnel ``(index, clair_du_bloc)`` pour la démo.
    ``on_byte`` : rappel optionnel ``(position_globale, octet_clair)`` appelé à
    chaque octet reconstruit — pour une démo animée octet par octet.

    Renvoie le clair **dépaddé** (padding PKCS#7 final retiré).
    """
    if len(iv) != block_size:
        raise ValueError("IV de taille block_size attendu")
    if len(ciphertext) == 0 or len(ciphertext) % block_size != 0:
        raise ValueError("chiffré de longueur multiple de block_size attendu")

    blocs = _blocs(ciphertext, block_size)
    clair_padde = b""
    precedent = iv  # C_0 = IV

    for index, bloc in enumerate(blocs):
        # Le bloc précédent sert de bloc de chaînage (IV pour le premier).
        cb = None
        if on_byte is not None:
            # Convertit la position locale au bloc en position globale.
            def cb(k, octet, _offset=index * block_size):
                on_byte(_offset + k, octet)
        ev = None
        if on_event is not None:
            # Ajoute l'index du bloc et la position globale de l'octet.
            def ev(d, _idx=index, _offset=index * block_size):
                on_event({**d, "block": _idx, "gpos": _offset + d["k"]})
        clair_bloc = decrypt_one_block(
            oracle, precedent, bloc, block_size, on_byte=cb, on_event=ev
        )
        clair_padde += clair_bloc
        if on_block is not None:
            on_block(index, clair_bloc)
        precedent = bloc

    # Retrait du padding PKCS#7 final (lève PaddingError si incohérent).
    return pkcs7_unpad(clair_padde, block_size)


def attack_intermediate(
    oracle,
    iv: bytes,
    ciphertext: bytes,
    block_size: int = TAILLE_BLOC,
) -> bytes:
    """Variante renvoyant le clair **avec** son padding (non retiré).

    Utile pour la démo/benchmark : on veut parfois observer les octets de
    padding récupérés, ou déchiffrer un chiffré dont on ne garantit pas le
    padding final.
    """
    if len(iv) != block_size:
        raise ValueError("IV de taille block_size attendu")
    if len(ciphertext) == 0 or len(ciphertext) % block_size != 0:
        raise ValueError("chiffré de longueur multiple de block_size attendu")

    blocs = _blocs(ciphertext, block_size)
    clair_padde = b""
    precedent = iv
    for bloc in blocs:
        I = recover_intermediate(oracle, bloc, block_size)
        clair_padde += bytes(i ^ c for i, c in zip(I, precedent))
        precedent = bloc
    return clair_padde
