"""Rechnet die Messreihen von Teil B neu und schreibt data/tables.json samt Erzeuger-Hash.

Aufruf (im Demo-Ordner, mit dem Test-venv):  python tools/make_grid.py
Ein Rechenprozess, etwa zehn Minuten. Ändert sich eine Quelldatei aus tfg_tables.TABLE_SOURCES, stimmt der Hash nicht mehr; danach diesen Aufruf wiederholen.
Die Zufallsströme (SplitMix64) hängen nur am Zufalls-Seed je Auftrag."""

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tfg_tables as TB  # noqa: E402


def main():
    start = time.time()
    payload = TB.compute(progress=lambda text: print(f"fertig: {text}  ({time.time() - start:.0f} s)", flush=True))
    TB.write_json(TB.TABLES_FILE, payload)
    print(f"geschrieben: {TB.TABLES_FILE}  ({time.time() - start:.0f} s, Hash {payload['generator_hash']})")


if __name__ == "__main__":
    main()
