"""Gemeinsame Fixtures: das Spiel (Baum, Sequenzform, Spielwert), die Ausgangsstrategien und die vorgerechneten Reihen, je einmal pro Testlauf."""

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tfg_rumpf as R  # noqa: E402
import tfg_tables as TB  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return R.Setting()


@pytest.fixture(scope="session")
def blueprints(cfg):
    """Ausgangsstrategien, erst beim ersten Zugriff gerechnet (CFR⁺ mit 1 000 Schritten dauert einige Sekunden)."""

    class Cache(dict):
        def __missing__(self, name):
            self[name] = R.blueprint(cfg, name)
            return self[name]

    return Cache()


@pytest.fixture(scope="session")
def tables():
    t = TB.load_tables()
    assert t is not None, "data/tables.json fehlt oder passt nicht zum Rechencode: python tools/make_grid.py"
    return t
