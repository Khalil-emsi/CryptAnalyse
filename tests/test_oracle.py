"""Sprint 2 — tests de l'oracle de padding (local et HTTP)."""

import os

import pytest

from src.crypto.aes_cbc import encrypt
from src.oracle.http_oracle import create_app
from src.oracle.local_oracle import PaddingOracle

CLE = os.urandom(16)
IV = os.urandom(16)


# --------------------------------------------------------------- oracle local

def test_local_chiffre_legitime_valide():
    oracle = PaddingOracle(CLE)
    ct = encrypt(CLE, IV, b"un message parfaitement legitime")
    assert oracle.query(IV, ct) is True


def test_local_falsification_invalide_en_general():
    """Falsifier le dernier octet du chiffré invalide le padding (quasi sûr)."""
    oracle = PaddingOracle(CLE)
    ct = bytearray(encrypt(CLE, IV, b"message a corrompre pour le test"))
    ct[-1] ^= 0xFF
    assert oracle.query(IV, bytes(ct)) is False


def test_local_compteur_appels():
    oracle = PaddingOracle(CLE)
    ct = encrypt(CLE, IV, b"x")
    assert oracle.calls == 0
    oracle.query(IV, ct)
    oracle.query(IV, ct)
    assert oracle.calls == 2
    oracle.reset_calls()
    assert oracle.calls == 0


def test_local_entrees_malformees_renvoient_false():
    oracle = PaddingOracle(CLE)
    assert oracle.query(b"iv court", encrypt(CLE, IV, b"x")) is False
    assert oracle.query(IV, b"") is False
    assert oracle.query(IV, b"pas multiple de 16") is False


def test_local_ne_fuit_que_le_bit():
    """L'oracle renvoie strictement un booléen (pas de clair, pas de détail)."""
    oracle = PaddingOracle(CLE)
    resultat = oracle.query(IV, encrypt(CLE, IV, b"secret"))
    assert isinstance(resultat, bool)


def test_local_cle_invalide():
    with pytest.raises(ValueError):
        PaddingOracle(b"trop courte")


# ---------------------------------------------------------------- oracle HTTP

@pytest.fixture
def client():
    """Client de test Flask (pas de vrai réseau)."""
    app = create_app(CLE)
    app.config["TESTING"] = True
    return app.test_client()


def test_http_padding_valide_renvoie_200(client):
    ct = encrypt(CLE, IV, b"message legitime via HTTP")
    r = client.post("/oracle", json={"iv": IV.hex(), "ciphertext": ct.hex()})
    assert r.status_code == 200
    assert r.get_json()["valid"] is True


def test_http_padding_invalide_renvoie_403(client):
    ct = bytearray(encrypt(CLE, IV, b"message a corrompre via HTTP ok!"))
    ct[-1] ^= 0xFF
    r = client.post("/oracle", json={"iv": IV.hex(), "ciphertext": bytes(ct).hex()})
    assert r.status_code == 403
    assert r.get_json()["valid"] is False


def test_http_requete_malformee_renvoie_400(client):
    r = client.post("/oracle", json={"iv": "zz", "ciphertext": "zz"})
    assert r.status_code == 400
    assert r.get_json()["valid"] is False


def test_http_ne_fuit_pas_le_clair(client):
    """La réponse ne contient que le booléen `valid`, jamais le clair."""
    ct = encrypt(CLE, IV, b"donnee confidentielle")
    r = client.post("/oracle", json={"iv": IV.hex(), "ciphertext": ct.hex()})
    corps = r.get_json()
    assert set(corps.keys()) == {"valid"}


def test_http_health(client):
    assert client.get("/health").status_code == 200


# ----------------------------- interface commune (local et HTTP identiques) --

def test_interface_commune_query():
    """local et HTTP exposent la même signature query(iv, ct) -> bool."""
    local = PaddingOracle(CLE)
    http_client_app = create_app(CLE)
    http_oracle = http_client_app.config["ORACLE"]

    ct = encrypt(CLE, IV, b"coherence local vs http")
    assert local.query(IV, ct) == http_oracle.query(IV, ct) is True
