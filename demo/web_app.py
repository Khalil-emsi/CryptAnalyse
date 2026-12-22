"""Interface web de la démo — l'attaque de Vaudenay dans le navigateur.

Projet académique, 100 % local. Lance un petit serveur Flask qui :
  1. chiffre un message (clé/IV aléatoires, AES-CBC + PKCS#7) ;
  2. lance l'attaque **sans jamais lui passer la clé** ;
  3. **diffuse en direct** (Server-Sent Events) chaque octet reconstruit,
     que la page affiche dans une grille animée — octet par octet, de droite
     à gauche, exactement comme la version terminal, mais visuelle.

Usage :
    python demo/web_app.py            # ouvre http://127.0.0.1:5001
    python demo/web_app.py --port 8000 --no-open

Rien ne sort de la machine : le serveur écoute sur 127.0.0.1 (bouclage).
"""

import argparse
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

# Exécution directe : rendre le paquet src importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, Response, request, send_from_directory

from src.attack.attack import attack
from src.crypto.aes_cbc import encrypt
from src.oracle.local_oracle import PaddingOracle

WEB = Path(__file__).resolve().parent / "web"
app = Flask(__name__, static_folder=None)


def _sse(obj) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def _flux_attaque(message: str, speed_ms: int, steps: bool):
    """Générateur SSE : met en scène le chiffrement puis diffuse l'attaque.

    ``steps`` : en mode « pas à pas », le serveur ne tempo­rise pas (il diffuse
    au plus vite) et c'est le client qui rythme l'animation du ralenti. Sinon,
    le serveur attend ``speed_ms`` entre chaque octet.
    """
    q: "queue.Queue" = queue.Queue()

    def worker():
        try:
            key = os.urandom(16)        # secret : jamais transmis à l'attaque
            iv = os.urandom(16)
            clair = message.encode("utf-8")
            ciphertext = encrypt(key, iv, clair)
            oracle = PaddingOracle(key)

            q.put({
                "type": "setup",
                "message": message,
                "clair_len": len(clair),
                "iv": iv.hex(),
                "ciphertext": ciphertext.hex(),
                "nbytes": len(ciphertext),
                "nblocks": len(ciphertext) // 16,
            })

            t0 = time.monotonic()

            def on_event(d: dict):
                # d = {k, pad, cprime, I, P, cprev, block, gpos}
                octet = d["P"]
                ch = chr(octet) if 32 <= octet < 127 else "·"
                q.put({
                    "type": "byte",
                    "pos": d["gpos"],
                    "k": d["k"],
                    "block": d["block"],
                    "pad": d["pad"],
                    "cprime": d["cprime"],      # octet falsifié C'[k] accepté
                    "inter": d["I"],            # valeur intermédiaire I[k]
                    "cprev": d["cprev"],        # octet du vrai bloc précédent
                    "plain": octet,             # octet de clair P[k]
                    "char": ch,
                    "hex": f"{octet:02x}",
                    "calls": oracle.calls,
                    "elapsed": round(time.monotonic() - t0, 2),
                })
                if speed_ms and not steps:
                    time.sleep(speed_ms / 1000.0)

            retrouve = attack(oracle, iv, ciphertext, on_event=on_event)
            q.put({
                "type": "done",
                "plaintext": retrouve.decode("utf-8", "replace"),
                "ok": retrouve == clair,
                "calls": oracle.calls,
                "elapsed": round(time.monotonic() - t0, 2),
                "per_byte": round(oracle.calls / max(1, len(clair)), 1),
            })
        except Exception as exc:  # pragma: no cover - robustesse démo
            q.put({"type": "error", "msg": str(exc)})
        finally:
            q.put(None)

    threading.Thread(target=worker, daemon=True).start()

    while True:
        item = q.get()
        if item is None:
            break
        yield _sse(item)


@app.route("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.route("/run")
def run():
    message = (request.args.get("message") or "Message secret EMSI")[:200]
    try:
        speed = int(request.args.get("speed", "55"))
    except ValueError:
        speed = 55
    speed = max(0, min(400, speed))
    steps = request.args.get("steps") in ("1", "true", "on", "yes")
    return Response(_flux_attaque(message, speed, steps),
                    mimetype="text/event-stream")


def main():
    parser = argparse.ArgumentParser(description="Interface web de la démo Vaudenay.")
    parser.add_argument("--port", type=int, default=5001)
    parser.add_argument("--no-open", action="store_true",
                        help="ne pas ouvrir le navigateur automatiquement")
    args = parser.parse_args()

    url = f"http://127.0.0.1:{args.port}"
    print(f"\n  Interface web de l'attaque de Vaudenay")
    print(f"  Ouvre ton navigateur sur : {url}")
    print(f"  (Ctrl+C pour arrêter)\n")
    if not args.no_open:
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass
    app.run(host="127.0.0.1", port=args.port, threaded=True)


if __name__ == "__main__":
    main()
