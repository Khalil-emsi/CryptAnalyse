"""Sprint 5 — test de fumée de la démo CLI (mode local).

On exécute ``main()`` avec un message court en mode local et on vérifie le
code de retour 0 (clair récupéré == secret). Le rendu rich s'écrit sans tty :
il se dégrade proprement en mode texte.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import demo.demo_cli as demo_cli


def test_octet_affichable():
    assert demo_cli._octet_affichable(65) == "A"
    assert demo_cli._octet_affichable(10) == "·"   # non imprimable
    assert demo_cli._octet_affichable(31) == "·"
    assert demo_cli._octet_affichable(126) == "~"


def test_demo_local_bout_en_bout(monkeypatch):
    """La démo en mode local retrouve le message et renvoie 0."""
    monkeypatch.setattr(
        sys, "argv",
        ["demo_cli.py", "--mode", "local", "--message", "demo EMSI"],
    )
    assert demo_cli.main() == 0
