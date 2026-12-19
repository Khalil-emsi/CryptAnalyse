"""Sprint 0 — vérification de l'environnement et de la structure du dépôt."""

from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def test_dependances_importables():
    """Les primitives crypto et les outils de démo sont disponibles."""
    import cryptography  # noqa: F401
    import flask  # noqa: F401
    import rich  # noqa: F401


def test_aes_disponible():
    """AES est utilisable bloc par bloc via la bibliothèque `cryptography`."""
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    chiffreur = Cipher(algorithms.AES(b"\x00" * 16), modes.ECB()).encryptor()
    bloc = chiffreur.update(b"\x00" * 16) + chiffreur.finalize()
    assert len(bloc) == 16


def test_arborescence_conforme():
    """La structure décrite dans le document de sprints est en place."""
    attendus = [
        "src/crypto",
        "src/oracle",
        "src/attack",
        "demo",
        "tests",
        "docs",
    ]
    for chemin in attendus:
        assert (RACINE / chemin).is_dir(), f"dossier manquant : {chemin}"

    for fichier in ["README.md", "requirements.txt", "pyproject.toml"]:
        assert (RACINE / fichier).is_file(), f"fichier manquant : {fichier}"
