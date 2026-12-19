"""Sprint 1 — tests du chiffrement AES-CBC maison."""

import os

import pytest

from src.crypto.aes_cbc import decrypt, encrypt, _xor
from src.crypto.padding import PaddingError

CLE = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
IV = bytes.fromhex("0f0e0d0c0b0a09080706050403020100")


@pytest.mark.parametrize("longueur", [0, 1, 15, 16, 17, 100])
def test_aller_retour(longueur):
    """decrypt(encrypt(m)) == m pour des tailles variées (critère du sprint)."""
    message = os.urandom(longueur)
    assert decrypt(CLE, IV, encrypt(CLE, IV, message)) == message


def test_chiffre_longueur_multiple_de_bloc():
    for longueur in (0, 1, 16, 31):
        ct = encrypt(CLE, IV, os.urandom(longueur))
        assert len(ct) % 16 == 0
        assert len(ct) >= 16


def test_cbc_diffuse_le_premier_bloc_via_iv():
    """Deux IV différents donnent des chiffrés différents (chaînage via IV)."""
    message = b"meme message en clair, deux IV"
    iv2 = bytes(16)
    assert encrypt(CLE, IV, message) != encrypt(CLE, iv2, message)


def test_conformite_cbc_bibliotheque():
    """Notre CBC maison coïncide avec le CBC de la bibliothèque (padding retiré)."""
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    message = b"verification contre la reference"
    notre_ct = encrypt(CLE, IV, message)

    # Référence : CBC de la lib sur le clair deja padde a la main.
    from src.crypto.padding import pkcs7_pad

    ref = Cipher(algorithms.AES(CLE), modes.CBC(IV)).encryptor()
    ref_ct = ref.update(pkcs7_pad(message)) + ref.finalize()
    assert notre_ct == ref_ct


def test_padding_invalide_leve_exception():
    """Un chiffré falsifié conduit (presque toujours) à un padding invalide."""
    ct = bytearray(encrypt(CLE, IV, b"message a falsifier sur 2 blocs !!"))
    # On corrompt le DERNIER octet du chiffré : il garble tout le dernier bloc
    # clair, donc le padding PKCS#7 (quasi certainement invalide ensuite).
    ct[-1] ^= 0xFF
    with pytest.raises(PaddingError):
        decrypt(CLE, IV, bytes(ct))


def test_cles_valides():
    for taille in (16, 24, 32):
        cle = os.urandom(taille)
        assert decrypt(cle, IV, encrypt(cle, IV, b"ok")) == b"ok"


def test_cle_invalide_rejetee():
    with pytest.raises(ValueError):
        encrypt(b"trop courte", IV, b"x")


def test_iv_invalide_rejete():
    with pytest.raises(ValueError):
        encrypt(CLE, b"iv court", b"x")


def test_xor_longueurs_differentes():
    with pytest.raises(ValueError):
        _xor(b"abc", b"ab")
