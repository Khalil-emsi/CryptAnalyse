"""Oracle de padding local (en mémoire).

L'oracle détient la clé secrète. Il expose **un seul bit** d'information :
« le chiffré soumis se déchiffre-t-il sur un padding PKCS#7 valide ? ».
Il ne renvoie jamais le clair, ni la nature de l'erreur.

C'est le service que l'attaque interroge. L'attaque ne connaît QUE la méthode
``query(iv, ciphertext) -> bool`` ; elle n'a jamais accès à ``self.key``.
"""

from src.crypto.aes_cbc import _bloc_dechiffrer, _blocs, _xor
from src.crypto.padding import TAILLE_BLOC, is_padding_valid


class PaddingOracle:
    """Oracle de padding en mémoire, avec compteur d'appels."""

    def __init__(self, key: bytes):
        if len(key) not in (16, 24, 32):
            raise ValueError("clé AES de 16, 24 ou 32 octets attendue")
        self._key = key          # secret : jamais lu par l'attaque
        self.calls = 0           # nombre d'interrogations (statistique rapport)

    def query(self, iv: bytes, ciphertext: bytes) -> bool:
        """Renvoie ``True`` ssi le déchiffrement CBC de ``ciphertext`` (avec
        ``iv``) se termine par un padding PKCS#7 valide.

        N'effectue **que** la vérification du padding : aucune autre information
        (clair, position de l'erreur, longueur) ne doit filtrer.
        """
        self.calls += 1

        if len(iv) != TAILLE_BLOC:
            return False
        if len(ciphertext) == 0 or len(ciphertext) % TAILLE_BLOC != 0:
            return False

        # Déchiffrement CBC brut, SANS retrait de padding (on ne juge que la
        # validité du padding, on ne lève pas d'exception vers l'extérieur).
        clair_padde = b""
        precedent = iv
        for bloc in _blocs(ciphertext):
            clair_padde += _xor(_bloc_dechiffrer(self._key, bloc), precedent)
            precedent = bloc

        return is_padding_valid(clair_padde, TAILLE_BLOC)

    def reset_calls(self) -> None:
        """Remet le compteur d'appels à zéro (utile pour le benchmark)."""
        self.calls = 0
