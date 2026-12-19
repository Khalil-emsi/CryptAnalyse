"""Sprint 1 — tests du padding PKCS#7 manuel."""

import pytest

from src.crypto.padding import (
    PaddingError,
    is_padding_valid,
    pkcs7_pad,
    pkcs7_unpad,
)


# ---------------------------------------------------------------- pad / unpad

@pytest.mark.parametrize("longueur", [0, 1, 15, 16, 17, 31, 32, 100])
def test_aller_retour(longueur):
    """pad puis unpad redonne le message initial, toutes longueurs."""
    message = bytes(range(256))[:longueur] if longueur <= 256 else b"x" * longueur
    message = b"A" * longueur
    padde = pkcs7_pad(message)
    assert len(padde) % 16 == 0
    assert len(padde) > len(message)  # padding toujours ajouté
    assert pkcs7_unpad(padde) == message


def test_message_multiple_de_bloc_ajoute_bloc_complet():
    """Un message déjà aligné reçoit un bloc entier de padding (n = B)."""
    message = b"B" * 16
    padde = pkcs7_pad(message)
    assert len(padde) == 32
    assert padde[-16:] == bytes([16]) * 16
    assert pkcs7_unpad(padde) == message


def test_message_vide():
    """Un message vide devient un bloc complet de 0x10."""
    padde = pkcs7_pad(b"")
    assert padde == bytes([16]) * 16
    assert pkcs7_unpad(padde) == b""


def test_valeur_padding_un_seul_octet():
    message = b"C" * 15
    padde = pkcs7_pad(message)
    assert padde[-1] == 1
    assert padde == message + b"\x01"


# ------------------------------------------------------- rejets (padding KO)

def test_dernier_octet_zero_rejete():
    with pytest.raises(PaddingError):
        pkcs7_unpad(b"D" * 15 + b"\x00")


def test_dernier_octet_trop_grand_rejete():
    # 0x11 = 17 > taille de bloc 16
    with pytest.raises(PaddingError):
        pkcs7_unpad(b"E" * 15 + b"\x11")


def test_octets_padding_incoherents_rejetes():
    # annonce 0x03 mais les trois derniers octets ne valent pas tous 3
    donnee = b"F" * 13 + bytes([1, 3, 3])
    with pytest.raises(PaddingError):
        pkcs7_unpad(donnee)


def test_longueur_non_multiple_rejetee():
    with pytest.raises(PaddingError):
        pkcs7_unpad(b"trop court")


def test_donnee_vide_rejetee():
    with pytest.raises(PaddingError):
        pkcs7_unpad(b"")


# ------------------------------------------------------------ is_padding_valid

def test_is_padding_valid_vrai():
    assert is_padding_valid(pkcs7_pad(b"salut"))


def test_is_padding_valid_faux():
    assert not is_padding_valid(b"G" * 15 + b"\x00")
    assert not is_padding_valid(b"pas aligne")


def test_padding_complet_16_valide():
    """Cas limite : un bloc entier de 0x10 est un padding valide."""
    assert is_padding_valid(bytes([16]) * 16)


def test_faux_positif_classique_0x01():
    """Un bloc se terminant par 0x01 est un padding valide (pad = 1),
    même si l'octet précédent vaut autre chose — base du faux positif
    que l'attaque devra lever."""
    assert is_padding_valid(b"H" * 15 + b"\x01")
