"""Die Module aus der Wurzeldemo sind wörtliche Kopien (nur das Modul-Präfix in den Importen geändert)."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT.parent / "verdeckte-information-demo"
MODULES = ("games", "tree", "strategy", "cfr", "seqform", "rng")


@pytest.mark.parametrize("name", MODULES)
def test_kopie_gleich_dem_original(name):
    mine = (ROOT / f"tfg_{name}.py").read_text(encoding="utf-8").splitlines()
    assert mine[0] == f"# Wörtliche Kopie von verdeckte-information-demo/vdi_{name}.py (nur das Modul-Präfix in den Importen geändert)"
    source = ORIGINAL / f"vdi_{name}.py"
    if not source.exists():
        pytest.skip("Original liegt nicht im Portfolio-Ordner (in der CI)")
    assert mine[1:] == source.read_text(encoding="utf-8").replace("vdi_", "tfg_").splitlines(), \
        "die Kopie weicht vom Original ab: Änderungen gehören ins Original, danach neu kopieren"
