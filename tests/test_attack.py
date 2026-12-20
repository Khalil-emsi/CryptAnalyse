"""Sprint 4 — tests de l'attaque complète multi-blocs (local et HTTP).

La clé ne sert qu'à produire le chiffré de test ; l'attaque ne la reçoit jamais.
"""

import os
import threading
import time

import pytest

from src.attack.attack import attack
from src.crypto.aes_cbc import encrypt
from src.oracle.http_oracle import HttpOracle, create_app
from src.oracle.local_oracle import PaddingOracle


# ------------------------------------------------------------- oracle local

@pytest.mark.parametrize(
    "message",
    [
        b"a",                                    # 1 octet -> 1 bloc
        b"Seize octets !!!",                     # 16 octets -> 2 blocs (padding plein)
        b"un message de longueur moyenne, 3 blocs au total ok!",
        b"A" * 100,                              # plusieurs blocs
        os.urandom(64),                          # binaire quelconque
        b"",                                     # message vide
    ],
)
def test_attaque_locale_recupere_le_clair(message):
    key, iv = os.urandom(16), os.urandom(16)
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    assert attack(oracle, iv, ct) == message


def test_attaque_locale_trois_blocs_min():
    """Critère du sprint : message >= 3 blocs entierement recupere."""
    key, iv = os.urandom(16), os.urandom(16)
    message = b"Ce message occupe strictement plus de trois blocs AES complets."
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    assert len(ct) >= 3 * 16
    assert attack(oracle, iv, ct) == message


def test_compteur_appels_raisonnable():
    """Nombre d'appels borne par 256 * B par bloc (~<= 256 * len(ct))."""
    key, iv = os.urandom(16), os.urandom(16)
    message = b"mesure du cout en appels oracle"
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    oracle.reset_calls()
    attack(oracle, iv, ct)
    assert oracle.calls <= 256 * len(ct)
    assert oracle.calls > 0


def test_rappel_on_block_appele_par_bloc():
    key, iv = os.urandom(16), os.urandom(16)
    message = b"A" * 48  # 3 blocs de clair + 1 bloc de padding = 4 blocs
    oracle = PaddingOracle(key)
    ct = encrypt(key, iv, message)
    vus = []
    attack(oracle, iv, ct, on_block=lambda i, c: vus.append(i))
    assert vus == list(range(len(ct) // 16))


# -------------------------------------------------------------- oracle HTTP

@pytest.fixture(scope="module")
def serveur_http():
    """Démarre un vrai serveur Flask sur un port local pour toute la classe."""
    from werkzeug.serving import make_server

    key = os.urandom(16)
    app = create_app(key)
    # threaded=True : le serveur de dev gère le keep-alive et plusieurs
    # connexions, indispensable pour les milliers d'appels de l'attaque.
    srv = make_server("127.0.0.1", 5111, app, threaded=True)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    time.sleep(0.4)
    yield "http://127.0.0.1:5111", key
    srv.shutdown()
    th.join()


def test_attaque_via_http(serveur_http):
    """L'attaque fonctionne a l'identique a travers le reseau (HTTP)."""
    base_url, key = serveur_http
    iv = os.urandom(16)
    message = b"Attaque de Vaudenay a travers un oracle HTTP reel."
    ct = encrypt(key, iv, message)
    oracle = HttpOracle(base_url)
    assert attack(oracle, iv, ct) == message
