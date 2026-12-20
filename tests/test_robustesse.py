"""Sprint 6 — cas limites et robustesse de l'attaque.

On couvre explicitement :
  - message tenant sur un seul bloc ;
  - message dont le padding occupe un bloc entier (16 octets de 0x10) ;
  - faux positif du dernier octet **forcé de façon déterministe** (on cherche
    un bloc cible dont la valeur intermédiaire a I[14] == 0x02, ce qui crée
    un padding « 0x02 0x02 » accidentellement valide pendant la phase pad=1).
"""

import os

import pytest

from src.attack.attack import attack
from src.attack.decrypt_block import recover_intermediate
from src.crypto.aes_cbc import _bloc_dechiffrer, encrypt
from src.crypto.padding import pkcs7_pad
from src.oracle.local_oracle import PaddingOracle


def test_message_un_seul_bloc():
    """Message < 16 octets : un bloc de clair + padding, un seul bloc chiffré."""
    key, iv = os.urandom(16), os.urandom(16)
    message = b"court"  # 5 octets
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    assert len(ct) == 16
    assert attack(oracle, iv, ct) == message


def test_padding_plein_bloc_entier():
    """Message multiple de 16 : un bloc ENTIER de padding (0x10) est ajouté."""
    key, iv = os.urandom(16), os.urandom(16)
    message = b"pile seize !!!xx"  # exactement 16 octets
    assert len(message) == 16
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    # 16 octets de clair -> 32 octets chiffrés (bloc de padding plein).
    assert len(ct) == 32
    assert pkcs7_pad(message)[-16:] == bytes([16]) * 16
    assert attack(oracle, iv, ct) == message


def _trouver_bloc_avec_I14(key, valeur, essais=20000):
    """Cherche un bloc chiffré C tel que D_k(C)[14] == valeur."""
    for _ in range(essais):
        c = os.urandom(16)
        if _bloc_dechiffrer(key, c)[14] == valeur:
            return c
    return None


def test_faux_positif_02_force_deterministe():
    """Faux positif du dernier octet forcé : I[14] == 0x02.

    Pendant la recherche de l'octet de poids faible (pad=1, c'[14]=0),
    P'[14] = I[14] = 0x02. Il existe donc un c'[15] donnant P'[15]=0x02, soit
    un padding « 02 02 » valide — un FAUX positif. Le gestionnaire doit le
    rejeter (en perturbant c'[14]) et retrouver le vrai octet (P'[15]=0x01).
    """
    key = os.urandom(16)
    c_target = _trouver_bloc_avec_I14(key, 0x02)
    assert c_target is not None, "bloc I[14]==0x02 introuvable (improbable)"

    I_attendu = _bloc_dechiffrer(key, c_target)
    assert I_attendu[14] == 0x02

    oracle = PaddingOracle(key)
    I_recupere = recover_intermediate(oracle, c_target)
    # Le faux positif doit avoir été levé : I exact malgré l'ambiguïté.
    assert I_recupere == I_attendu


def test_stress_nombreuses_cles():
    """Fiabilité : l'attaque sur un bloc réussit sur 50 clés aléatoires."""
    for _ in range(50):
        key, iv = os.urandom(16), os.urandom(16)
        oracle = PaddingOracle(key)
        ct = encrypt(key, iv, os.urandom(16))
        I = recover_intermediate(oracle, ct[:16])
        assert I == _bloc_dechiffrer(key, ct[:16])


@pytest.mark.parametrize("longueur", [1, 5, 15, 16, 17, 31, 32, 33, 48, 63])
def test_longueurs_variees_bout_en_bout(longueur):
    key, iv = os.urandom(16), os.urandom(16)
    message = os.urandom(longueur)
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    assert attack(oracle, iv, ct) == message
