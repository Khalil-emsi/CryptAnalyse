"""Démonstration de l'attaque de Vaudenay, octet par octet (CLI `rich`).

⚠️ Projet académique. Scénario clé-en-main, 100 % local :
  1. génère une clé AES et un IV aléatoires ;
  2. chiffre un message secret en AES-CBC + PKCS#7 ;
  3. lance l'attaque **sans jamais lui passer la clé**, en interrogeant un
     oracle qui ne révèle qu'un bit (padding valide ?) ;
  4. affiche en temps réel la progression (clair partiel qui se remplit),
     le nombre d'appels à l'oracle et le temps écoulé.

Usage :
    python demo/demo_cli.py --mode local --message "Message secret EMSI"
    python demo/demo_cli.py --mode http  --message "Message secret EMSI"

En mode http, un serveur Flask vulnérable est démarré automatiquement en
arrière-plan sur 127.0.0.1 (port configurable par --port).
"""

import argparse
import os
import sys
import threading
import time
from pathlib import Path

# Permet d'exécuter le script directement (python demo/demo_cli.py).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Forcer une sortie UTF-8 : certains terminaux Windows sont en cp1252 et ne
# savent pas encoder les emojis/accents de l'affichage rich.
for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.attack.attack import attack
from src.crypto.aes_cbc import encrypt
from src.oracle.local_oracle import PaddingOracle

console = Console()

TAILLE_BLOC = 16


def _octet_affichable(valeur: int) -> str:
    """Représentation lisible d'un octet (caractère imprimable ou point)."""
    return chr(valeur) if 32 <= valeur < 127 else "·"


def _rendu(message_len, blocs_clairs, oracle, debut, mode, termine=False):
    """Construit l'affichage courant : clair partiel + statistiques."""
    # Clair reconstruit jusqu'ici (concaténation des blocs déjà trouvés).
    clair = b"".join(blocs_clairs)

    ligne_hex = Text()
    ligne_txt = Text()
    for i in range(message_len + TAILLE_BLOC):  # inclut le bloc de padding
        if i < len(clair):
            o = clair[i]
            ligne_hex.append(f"{o:02x} ", style="bold green")
            ligne_txt.append(_octet_affichable(o), style="bold green")
        else:
            ligne_hex.append("·· ", style="dim")
            ligne_txt.append("?", style="dim")

    table = Table.grid(padding=(0, 1))
    table.add_column(justify="right", style="cyan")
    table.add_column()
    table.add_row("Mode", mode)
    table.add_row("Octets récupérés", f"{len(clair)}")
    table.add_row("Appels oracle", f"{oracle.calls}")
    table.add_row("Temps écoulé", f"{time.monotonic() - debut:.2f} s")

    corps = Text()
    corps.append("Clair reconstruit (hex) :\n", style="bold")
    corps.append(ligne_hex)
    corps.append("\n\nClair reconstruit (texte) :\n", style="bold")
    corps.append(ligne_txt)
    corps.append("\n\n")

    from rich.console import Group

    titre = "✅ Attaque terminée" if termine else "🔓 Attaque en cours…"
    return Panel.fit(
        Group(corps, table),
        title=titre,
        border_style="green" if termine else "yellow",
    )


def _lancer_serveur_http(key: bytes, port: int):
    """Démarre un serveur Flask vulnérable en arrière-plan ; renvoie (srv, url)."""
    from werkzeug.serving import make_server

    from src.oracle.http_oracle import create_app

    app = create_app(key)
    srv = make_server("127.0.0.1", port, app, threaded=True)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    time.sleep(0.4)
    return srv, f"http://127.0.0.1:{port}"


def main():
    parser = argparse.ArgumentParser(
        description="Démo de l'attaque par oracle de padding (Vaudenay)."
    )
    parser.add_argument("--message", default="Message secret EMSI",
                        help="message clair à chiffrer puis à casser")
    parser.add_argument("--mode", choices=["local", "http"], default="local",
                        help="oracle en mémoire (local) ou serveur HTTP")
    parser.add_argument("--port", type=int, default=5000,
                        help="port du serveur HTTP (mode http)")
    args = parser.parse_args()

    message = args.message.encode("utf-8")

    # --- 1. Mise en scène : clé/IV secrets, chiffrement -----------------
    key = os.urandom(16)
    iv = os.urandom(16)
    ciphertext = encrypt(key, iv, message)

    console.rule("[bold]Attaque de Vaudenay — oracle de padding CBC")
    console.print(
        Panel.fit(
            Text.assemble(
                ("Message secret (connu de personne côté attaque) : ", "bold"),
                (args.message, "italic yellow"),
                ("\nLongueur du clair : ", "bold"), (f"{len(message)} octets", ""),
                ("\nChiffré : ", "bold"),
                (f"{len(ciphertext)} octets ({len(ciphertext)//16} blocs)", ""),
                ("\nIV : ", "bold"), (iv.hex(), "dim"),
                ("\nClé AES : ", "bold"),
                ("secrète — jamais transmise à l'attaque", "red"),
            ),
            title="🔐 Préparation (côté victime)",
            border_style="blue",
        )
    )

    # --- 2. Oracle (local ou HTTP) --------------------------------------
    srv = None
    if args.mode == "local":
        oracle = PaddingOracle(key)
    else:
        from src.oracle.http_oracle import HttpOracle

        srv, url = _lancer_serveur_http(key, args.port)
        oracle = HttpOracle(url)
        console.print(f"[dim]Serveur oracle HTTP démarré sur {url}[/dim]")

    # --- 3. Attaque avec affichage en direct ----------------------------
    blocs_clairs: list[bytes] = []
    debut = time.monotonic()

    try:
        with Live(
            _rendu(len(message), blocs_clairs, oracle, debut, args.mode),
            console=console, refresh_per_second=12,
        ) as live:
            def on_block(index: int, clair_bloc: bytes):
                # Insère le bloc à sa position (les blocs arrivent dans l'ordre).
                if index < len(blocs_clairs):
                    blocs_clairs[index] = clair_bloc
                else:
                    blocs_clairs.append(clair_bloc)
                live.update(_rendu(len(message), blocs_clairs, oracle, debut, args.mode))

            clair = attack(oracle, iv, ciphertext, on_block=on_block)
            live.update(
                _rendu(len(message), blocs_clairs, oracle, debut, args.mode, termine=True)
            )
    finally:
        if srv is not None:
            srv.shutdown()

    # --- 4. Résultat & vérification -------------------------------------
    ok = clair == message
    duree = time.monotonic() - debut
    console.print(
        Panel.fit(
            Text.assemble(
                ("Clair récupéré : ", "bold"),
                (clair.decode("utf-8", errors="replace"), "bold green"),
                ("\n\nIdentique au secret original : ", "bold"),
                ("OUI ✅" if ok else "NON ❌", "bold green" if ok else "bold red"),
                ("\nAppels à l'oracle : ", "bold"), (f"{oracle.calls}", ""),
                ("  (~", "dim"),
                (f"{oracle.calls / max(len(message),1):.0f} / octet de clair", "dim"),
                (")", "dim"),
                ("\nTemps total : ", "bold"), (f"{duree:.2f} s", ""),
            ),
            title="🏁 Résultat",
            border_style="green" if ok else "red",
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
