"""Oracle de padding exposé en HTTP (serveur Flask volontairement vulnérable).

⚠️ Code de démonstration académique. À lancer uniquement en local (127.0.0.1).

Protocole
---------
``POST /oracle``  avec un corps JSON ``{"iv": "<hex>", "ciphertext": "<hex>"}``
  → **200** ``{"valid": true}``   si le padding est valide
  → **403** ``{"valid": false}``  si le padding est invalide

Le serveur ne renvoie JAMAIS le clair, ni la raison de l'invalidité : seul le
code de statut (et un booléen) distingue les deux cas. C'est tout l'intérêt de
l'oracle : une seule et même réponse pour « padding invalide » et
« déchiffrement incohérent ».

La partie cliente ``HttpOracle`` expose la même interface
``query(iv, ciphertext) -> bool`` que l'oracle local, pour que l'attaque
ignore le transport.
"""

from flask import Flask, jsonify, request

from src.oracle.local_oracle import PaddingOracle


def create_app(key: bytes) -> Flask:
    """Construit l'application Flask autour d'un oracle détenant ``key``."""
    app = Flask(__name__)
    oracle = PaddingOracle(key)
    app.config["ORACLE"] = oracle  # exposé pour les tests / le comptage

    @app.post("/oracle")
    def oracle_endpoint():
        donnees = request.get_json(silent=True) or {}
        try:
            iv = bytes.fromhex(donnees["iv"])
            ciphertext = bytes.fromhex(donnees["ciphertext"])
        except (KeyError, ValueError, TypeError):
            # Requête mal formée : on reste avare en information.
            return jsonify({"valid": False}), 400

        valide = oracle.query(iv, ciphertext)
        # 200 si padding valide, 403 sinon — un seul bit utile.
        return jsonify({"valid": valide}), (200 if valide else 403)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


class HttpOracle:
    """Client de l'oracle HTTP : même interface que ``PaddingOracle.query``.

    Le compteur ``calls`` est tenu côté client (nombre de requêtes émises).
    """

    def __init__(self, base_url: str = "http://127.0.0.1:5000"):
        import requests  # import local : dépendance uniquement pour ce mode

        self.base_url = base_url.rstrip("/")
        self.calls = 0
        # Session HTTP persistante : réutilise la connexion TCP (keep-alive)
        # au lieu d'ouvrir un socket par requête. L'attaque émet des milliers
        # d'appels ; sans réutilisation, Windows épuise ses ports éphémères
        # (TIME_WAIT). Bonus : l'attaque est aussi plus rapide.
        self._session = requests.Session()

    def query(self, iv: bytes, ciphertext: bytes) -> bool:
        self.calls += 1
        reponse = self._session.post(
            f"{self.base_url}/oracle",
            json={"iv": iv.hex(), "ciphertext": ciphertext.hex()},
            timeout=10,
        )
        # On se fie au code de statut : 200 = padding valide, sinon invalide.
        return reponse.status_code == 200

    def close(self) -> None:
        self._session.close()

    def reset_calls(self) -> None:
        self.calls = 0


if __name__ == "__main__":
    import os

    # Clé aléatoire : l'opérateur du serveur la connaît, pas l'attaquant.
    cle = os.urandom(16)
    print("Oracle HTTP vulnérable — démarrage sur http://127.0.0.1:5000")
    print("(clé générée aléatoirement, non divulguée à l'attaque)")
    create_app(cle).run(host="127.0.0.1", port=5000)
