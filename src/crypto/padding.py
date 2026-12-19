"""Padding PKCS#7, implémenté à la main.

Règle (RFC 5652, §6.3) : on complète le message avec ``n`` octets valant
tous ``n``, avec ``n`` dans [1, B]. Si le message a déjà une longueur multiple
de ``B``, on ajoute un bloc complet de padding (``n = B``). Le padding est
donc toujours présent, ce qui rend le retrait non ambigu.

Ce module est le cœur pédagogique du projet : c'est précisément la
vérification faite par ``pkcs7_unpad`` / ``is_padding_valid`` que l'oracle
laisse fuir, et que l'attaque de Vaudenay exploite.
"""

TAILLE_BLOC = 16  # AES : blocs de 128 bits


class PaddingError(ValueError):
    """Le padding PKCS#7 est invalide."""


def _verifier_taille_bloc(block_size: int) -> None:
    # Un octet de padding doit pouvoir coder la longueur du padding : B ≤ 255.
    if not 1 <= block_size <= 255:
        raise ValueError(f"taille de bloc invalide : {block_size} (attendu 1..255)")


def pkcs7_pad(data: bytes, block_size: int = TAILLE_BLOC) -> bytes:
    """Ajoute le padding PKCS#7 à ``data``.

    Le résultat a toujours une longueur multiple de ``block_size`` et est
    strictement plus long que ``data`` (entre 1 et ``block_size`` octets ajoutés).
    """
    _verifier_taille_bloc(block_size)
    pad = block_size - (len(data) % block_size)  # pad ∈ [1, B]
    return bytes(data) + bytes([pad]) * pad


def pkcs7_unpad(data: bytes, block_size: int = TAILLE_BLOC) -> bytes:
    """Retire le padding PKCS#7 de ``data``.

    Lève ``PaddingError`` si :
      - ``data`` est vide ou de longueur non multiple de ``block_size`` ;
      - le dernier octet vaut 0 ou est supérieur à ``block_size`` ;
      - les ``pad`` derniers octets ne valent pas tous ``pad``.
    """
    _verifier_taille_bloc(block_size)
    if len(data) == 0 or len(data) % block_size != 0:
        raise PaddingError("longueur incompatible avec la taille de bloc")

    pad = data[-1]
    if pad == 0 or pad > block_size:
        raise PaddingError("valeur du dernier octet de padding hors de [1, B]")

    # Tous les octets de padding doivent valoir `pad`.
    if data[-pad:] != bytes([pad]) * pad:
        raise PaddingError("octets de padding incohérents")

    return bytes(data[:-pad])


def is_padding_valid(data: bytes, block_size: int = TAILLE_BLOC) -> bool:
    """Renvoie ``True`` si ``data`` se termine par un padding PKCS#7 valide.

    C'est exactement le bit d'information que révèle un oracle de padding.
    """
    try:
        pkcs7_unpad(data, block_size)
    except PaddingError:
        return False
    return True
