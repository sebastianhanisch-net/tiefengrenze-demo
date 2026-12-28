"""Die vorgerechneten Messreihen von Teil B (data/tables.json): Aufbau, Erzeuger-Hash, Laden.

Geschrieben werden sie mit `python tools/make_grid.py`. Der Hash umfasst alle Dateien, die in die Rechnung eingehen: ändert sich eine davon, passt die Datei nicht mehr und die App zeigt
sie nicht (tests/test_measurements.py schlägt an)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import tfg_rumpf as R

ROOT = Path(__file__).resolve().parent
TABLES_FILE = ROOT / "data" / "tables.json"
TABLE_SOURCES = ("tfg_games.py", "tfg_tree.py", "tfg_strategy.py", "tfg_cfr.py", "tfg_seqform.py", "tfg_rng.py", "tfg_rumpf.py", "tfg_tables.py")

SPAN_SAMPLES = 200
SPAN_SEED = 1
NOISE_SEEDS = (11, 12, 13, 14, 15)
NOISE_SIZE = 1e-12
GENERATED_ROUNDS = 3
GENERATED_BLUEPRINTS = ("exakt", "cfr1000", "cfr100")     # bei schlechter Ausgangsstrategie hängen die Zahlen an der Regel für nie erreichte Lagen
MODES = ("eins", "vier")
SOLVERS = ("lp", "cfrplus")


def tables_hash() -> str:
    h = hashlib.sha256()
    for name in TABLE_SOURCES:
        h.update((ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8"))
    return h.hexdigest()[:16]


def compute(progress=lambda text: None) -> dict:
    """Alle Reihen. Ein Rechenprozess, etwa zehn Minuten."""
    cfg = R.Setting()
    out = {"generator_hash": tables_hash(), "v0": cfg.v0, "leaves": len(cfg.leaves), "span_samples": SPAN_SAMPLES, "noise_runs": len(NOISE_SEEDS),
           "blueprints": {}, "cells": {}, "factor10": {}, "span": {}, "generated": {}, "noise": {}, "leaf_values": {}}
    blueprints = {name: R.blueprint(cfg, name) for name in R.BLUEPRINTS}
    for name, bp in blueprints.items():
        own = [R.round_one_loss(cfg, bp, p, R.round_one_of(cfg.T, bp, p)) for p in (0, 1)]
        out["blueprints"][name] = {"exploit": R.exploitability_sum(cfg, bp), "own_round_one_loss": own}
        progress(f"Ausgangsstrategie {name}")
    for name, bp in blueprints.items():
        out["cells"][name] = {}
        for mode in MODES:
            out["cells"][name][mode] = {}
            for how in SOLVERS:
                c = R.cell(cfg, bp, mode, how)
                c["own_value"] = [float(R.equilibrium_trunk_value(cfg, bp, p, mode)) for p in (0, 1)]
                out["cells"][name][mode][how] = c
                progress(f"Zelle {name} {mode} {how}")
        out["factor10"][name] = R.cell(cfg, bp, "vier", "lp", factor=10.0)
        out["leaf_values"][name] = {}
        conts = R.continuations(cfg.T, bp, 1, "vier")        # wählt der zweite Spieler; so wird die erste Runde des ersten gerechnet
        values = [R.leaf_values(cfg.T, cfg.leaves, c) for c in conts]
        for (cards, history) in values[0]:
            out["leaf_values"][name][f"{cards[0]}{cards[1]}:{history}"] = [v[(cards, history)] for v in values]
        progress(f"Faktor 10 und Blattwerte {name}")
    for name, bp in blueprints.items():
        out["span"][name] = {mode: R.span(cfg, bp, mode, samples=SPAN_SAMPLES, seed=SPAN_SEED) for mode in MODES}
        progress(f"gleich gute Lösungen {name}")
    for name in GENERATED_BLUEPRINTS:
        out["generated"][name] = {"first": R.generated(cfg, blueprints[name], GENERATED_ROUNDS, False),
                                  "keep": R.generated(cfg, blueprints[name], GENERATED_ROUNDS, True)}
        progress(f"erzeugte Fortsetzungen {name}")
    for name in R.BLUEPRINTS:
        runs = []
        for seed in NOISE_SEEDS:
            noisy = R.blueprint(cfg, name, R.jitter_list(seed, NOISE_SIZE)) if name != "exakt" else blueprints[name]
            runs.append({f"{mode}_{how}": sum(R.cell(cfg, noisy, mode, how, jitter=R.jitter_dict(seed + 100, NOISE_SIZE))["loss"]) for mode in MODES for how in SOLVERS})
            progress(f"Störung {name} Zufalls-Seed {seed}")
        out["noise"][name] = runs
    return out


def write_json(path: Path, payload: dict):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def load_tables():
    """Die vorgerechneten Reihen, oder None, wenn die Datei fehlt oder zu einem anderen Rechencode gehört."""
    if not TABLES_FILE.exists():
        return None
    try:
        payload = json.loads(TABLES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if payload.get("generator_hash") == tables_hash() else None
