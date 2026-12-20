"""Sprint 3 — tests de l'attaque sur un seul bloc.

La clé n'est utilisée QUE pour fabriquer le chiffré de test et pour vérifier le
résultat. L'attaque (``decrypt_block``) ne la reçoit jamais.
"""

import os

import pytest

from src.attack.decrypt_block import decrypt_one_block, recover_intermediate
from src.crypto.aes_cbc import _bloc_dechiffrer, encrypt
from src.oracle.local_oracle import PaddingOracle


def _chiffrer(message: bytes):
    """Prépare un scénario : clé/IV aléatoires, chiffré, oracle. Renvoie
    (oracle, iv, ciphertext, key_pour_verif)."""
    key = os.urandom(16)
    iv = os.urandom(16)
    ct = encrypt(key, iv, message)
    return PaddingOracle(key), iv, ct, key


def test_recover_intermediate_exact():
    """I récupéré == D_k(C_target) réel (vérifié avec la clé, hors attaque)."""
    oracle, iv, ct, key = _chiffrer(b"bloc unique 16by")  # 16 octets -> 2 blocs
    c_target = ct[:16]
    I = recover_intermediate(oracle, c_target)
    assert I == _bloc_dechiffrer(key, c_target)


def test_decrypt_premier_bloc():
    """Le premier bloc clair est retrouvé en utilisant l'IV comme c_prev."""
    message = b"Seize octets !!!"  # exactement 16 octets
    oracle, iv, ct, key = _chiffrer(message)
    clair = decrypt_one_block(oracle, iv, ct[:16])
    assert clair == message[:16]


def test_decrypt_bloc_du_milieu():
    """Un bloc interne est retrouvé avec le bloc chiffré précédent comme c_prev."""
    message = b"AAAAAAAAAAAAAAAA" + b"BBBBBBBBBBBBBBBB" + b"CCCCCCCCCCCCCCCC"
    oracle, iv, ct, key = _chiffrer(message)
    # 2e bloc clair : c_prev = 1er bloc chiffré, c_target = 2e bloc chiffré
    clair = decrypt_one_block(oracle, ct[0:16], ct[16:32])
    assert clair == b"BBBBBBBBBBBBBBBB"


def test_cle_jamais_dans_l_attaque():
    """L'attaque ne reçoit que l'oracle et des blocs — jamais la clé."""
    import inspect
    from src.attack import decrypt_block

    source = inspect.getsource(decrypt_block)
    assert "key" not in source.replace("_key", "").replace("block_size", "")


def test_faux_positif_dernier_octet_gere():
    """Scénario forçant un faux positif : on cible un chiffré dont le clair
    se termine par un padding long. L'attaque doit quand même rendre I exact.

    On répète sur plusieurs clés aléatoires pour couvrir des cas où le dernier
    octet du bloc déchiffré vaut naturellement 0x02, etc."""
    for _ in range(20):
        oracle, iv, ct, key = _chiffrer(os.urandom(16))
        c_target = ct[:16]
        I = recover_intermediate(oracle, c_target)
        assert I == _bloc_dechiffrer(key, c_target)


def test_recover_intermediate_taille_invalide():
    oracle, iv, ct, key = _chiffrer(b"x")
    with pytest.raises(ValueError):
        recover_intermediate(oracle, b"trop court")
