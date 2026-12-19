"""Chiffrement / déchiffrement AES-CBC avec padding PKCS#7 manuel.

Choix d'implémentation (important pour la soutenance)
-----------------------------------------------------
Le mode CBC est reconstruit **à la main** à partir d'AES **un bloc à la fois**.
Pour cela on utilise la primitive AES de la bibliothèque ``cryptography`` en
mode ECB, mais **uniquement comme boîte noire sur un bloc de 16 octets** :
``E_k`` (chiffrer un bloc) et ``D_k`` (déchiffrer un bloc).

⚠️ ECB n'est donc JAMAIS utilisé comme mode de chiffrement du message : il ne
sert qu'à appliquer ``E_k`` / ``D_k`` sur un seul bloc. Le chaînage (XOR avec le
bloc précédent) et le padding sont faits ici, explicitement, car ce sont eux le
sujet d'étude. C'est ce chaînage + padding que l'attaque de Vaudenay exploite.

Rappel (section 2 du sujet) :
    Chiffrement : C_i = E_k(P_i XOR C_{i-1}),   C_0 = IV
    Déchiffrement : P_i = D_k(C_i) XOR C_{i-1}
    Valeur intermédiaire : I_i = D_k(C_i)  →  P_i = I_i XOR C_{i-1}
"""

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .padding import TAILLE_BLOC, pkcs7_pad, pkcs7_unpad


def _xor(a: bytes, b: bytes) -> bytes:
    """XOR octet par octet de deux séquences de même longueur."""
    if len(a) != len(b):
        raise ValueError("XOR : longueurs différentes")
    return bytes(x ^ y for x, y in zip(a, b))


def _bloc_chiffrer(key: bytes, bloc: bytes) -> bytes:
    """E_k : chiffre UN bloc de 16 octets (AES brut, via ECB un-bloc)."""
    chiffreur = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    return chiffreur.update(bloc) + chiffreur.finalize()


def _bloc_dechiffrer(key: bytes, bloc: bytes) -> bytes:
    """D_k : déchiffre UN bloc de 16 octets (AES brut, via ECB un-bloc)."""
    dechiffreur = Cipher(algorithms.AES(key), modes.ECB()).decryptor()
    return dechiffreur.update(bloc) + dechiffreur.finalize()


def _blocs(data: bytes, taille: int = TAILLE_BLOC):
    """Découpe ``data`` (longueur multiple de ``taille``) en blocs."""
    return [data[i : i + taille] for i in range(0, len(data), taille)]


def encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    """Chiffre ``plaintext`` en AES-CBC avec padding PKCS#7.

    Renvoie le chiffré (longueur multiple de 16). L'IV n'est pas préfixé :
    il est géré séparément par l'appelant, comme dans l'attaque.
    """
    if len(key) not in (16, 24, 32):
        raise ValueError("clé AES de 16, 24 ou 32 octets attendue")
    if len(iv) != TAILLE_BLOC:
        raise ValueError("IV de 16 octets attendu")

    plaintext_padded = pkcs7_pad(plaintext, TAILLE_BLOC)

    ciphertext = b""
    precedent = iv  # C_0 = IV
    for bloc_clair in _blocs(plaintext_padded):
        # C_i = E_k(P_i XOR C_{i-1})
        bloc_chiffre = _bloc_chiffrer(key, _xor(bloc_clair, precedent))
        ciphertext += bloc_chiffre
        precedent = bloc_chiffre
    return ciphertext


def decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    """Déchiffre un chiffré AES-CBC et retire le padding PKCS#7.

    Lève ``PaddingError`` si le padding est invalide (comportement que l'oracle
    rendra observable au Sprint 2).
    """
    if len(key) not in (16, 24, 32):
        raise ValueError("clé AES de 16, 24 ou 32 octets attendue")
    if len(iv) != TAILLE_BLOC:
        raise ValueError("IV de 16 octets attendu")
    if len(ciphertext) == 0 or len(ciphertext) % TAILLE_BLOC != 0:
        raise ValueError("chiffré de longueur multiple de 16 attendu")

    plaintext_padded = b""
    precedent = iv
    for bloc_chiffre in _blocs(ciphertext):
        # P_i = D_k(C_i) XOR C_{i-1}
        plaintext_padded += _xor(_bloc_dechiffrer(key, bloc_chiffre), precedent)
        precedent = bloc_chiffre

    return pkcs7_unpad(plaintext_padded, TAILLE_BLOC)
