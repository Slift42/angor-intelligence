"""Construit d'un coup config/foresight/chains/monde/climat_monde.json : climat local des points de veille mondiaux (v0.34).

Facultatif : le robot de collecte construit ce climat de lui-même, quelques mailles par passage (data/chains_climat.json),
en deux à trois jours. Cet outil, lancé une fois sur un PC (environ 40 minutes, une requête par maille de 0,5°), rend
les seuils relatifs disponibles partout tout de suite ; le fichier produit est versionné.

Source : NASA POWER (NASA Langley Research Center, https://power.larc.nasa.gov), données journalières 2014-2023,
libres de droits (attribution). Pour chaque maille : P95 des maximales, P5 des minimales, P98 du vent maximal
journalier (km/h), P99 de la pluie journalière (mm). L'outil reprend là où il s'est arrêté si on le relance.

Usage : python tools/build_climat_monde.py [--pause 1.0]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from veille import chains_monde  # noqa: E402

OUT = chains_monde.DIR / "climat_monde.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pause", type=float, default=1.0)
    args = ap.parse_args()
    _, points = chains_monde.load()
    try:
        cells = json.loads(OUT.read_text(encoding="utf-8")).get("cells", {})
    except (OSError, ValueError):
        cells = {}
    todo = {}
    for p in points:
        todo.setdefault(chains_monde.cell(p["lat"], p["lon"]), p)
    todo = {c: p for c, p in todo.items() if c not in cells}
    print(f"{len(cells)} mailles déjà connues, {len(todo)} à lire")
    for i, (c, p) in enumerate(todo.items(), 1):
        try:
            v = chains_monde.fetch_climate(float(p["lat"]), float(p["lon"]), timeout=90)
        except Exception as exc:
            print(f"  {c} ({p['nom']}) : échec {type(exc).__name__}, on continue")
            time.sleep(5)
            continue
        if v:
            cells[c] = v
        if i % 20 == 0 or i == len(todo):
            OUT.write_text(json.dumps({"_comment": "Climat local des points de veille mondiaux (tools/build_climat_monde.py).",
                                       "source": "NASA POWER, données journalières 2014-2023", "cells": cells},
                                      ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"  {i}/{len(todo)} ({p['nom']})")
        time.sleep(args.pause)
    print(f"Terminé : {len(cells)} mailles dans {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
