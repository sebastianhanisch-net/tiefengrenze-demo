"""Orakel: Teil A durch Rasteraufzählung in Brüchen, Blattwerte mit eigener Leduc-Runde-2-Rechnung, der Verlust mit festgehaltener Runde 1 durch Einschließen mit CFR⁺
im eingeschränkten Spiel, der Rumpfwert durch die beste Antwort im Rumpfbaum. Kein Weg benutzt dieselbe Routine wie die Rechnung der Demo."""

from fractions import Fraction as Fr

import pytest

import tfg_cfr as CFR
import tfg_rps as RPS
import tfg_rumpf as R
import tfg_strategy as S
from tfg_rng import SplitMix64
from tfg_tree import build

# --- Teil A: Rasteraufzählung ----------------------------------------------------------------------------------------------------------------------------

STEP = 30
RASTER = [(Fr(a, STEP), Fr(b, STEP), Fr(STEP - a - b, STEP)) for a in range(STEP + 1) for b in range(STEP + 1 - a)]
# Stein-Schere-Papier mit doppelter Schere, eigene Auszahlungstabelle (Stein 0, Papier 1, Schere 2): gewinnt oder verliert die Schere, zählt es 2
BEATS = {(0, 2): 2, (1, 0): 1, (2, 1): 2}


def payoff(i, j):
    if i == j:
        return 0
    return BEATS[(i, j)] if (i, j) in BEATS else -BEATS[(j, i)]


def test_auszahlungstabelle_wie_im_modul():
    assert [[payoff(i, j) for j in range(3)] for i in range(3)] == [list(row) for row in RPS.MATRIX]


@pytest.mark.parametrize("key", RPS.CASES)
def test_teil_a_gegen_raster(key):
    conts = {"eins": [(Fr(2, 5), Fr(2, 5), Fr(1, 5))], "drei": [(1, 0, 0), (0, 1, 0), (0, 0, 1)], "zwei": [(Fr(2, 5), Fr(2, 5), Fr(1, 5)), (1, 0, 0)]}[key]

    def guaranteed(x):
        return min(sum(x[i] * payoff(i, j) * c[j] for i in range(3) for j in range(3)) for c in conts)

    def full_loss(x):
        return -min(sum(x[i] * payoff(i, j) for i in range(3)) for j in range(3))

    best = max(guaranteed(x) for x in RASTER)
    optimal = [x for x in RASTER if guaranteed(x) == best]
    case = RPS.analyse_case(key)
    assert case.value == best
    losses = [full_loss(x) for x in optimal]
    assert (min(losses), max(losses)) == (case.lowest, case.highest)     # das Raster mit Schrittweite 1/30 trifft die Ecken 2/5, 1/5 und 2/3, 1/3
    assert (len(optimal) == 1) == case.unique
    for v in case.vertices:
        assert tuple(v) in optimal


def test_gleichgewicht_von_teil_a_hat_keinen_verlust():
    assert RPS.loss(RPS.EQUILIBRIUM) == 0
    assert all(sum(RPS.EQUILIBRIUM[i] * payoff(i, j) for i in range(3)) == 0 for j in range(3))


# --- Blattwerte mit eigener Rechnung der zweiten Runde ----------------------------------------------------------------------------------------------------------

def own_stakes(h1):
    """Einsätze beider nach Runde 1 (Anfang je 1, Einsatzgröße 2), eigene Zählung."""
    stakes = [1, 1]
    for k, a in enumerate(h1):
        p = k % 2
        if a == "c":
            stakes[p] = stakes[1 - p] if k and h1[k - 1] == "r" else stakes[p]
        elif a == "r":
            stakes[p] = stakes[1 - p] + 2
    return stakes


def own_showdown(c0, c1, pub):
    r0 = (c0 == pub, c0)
    r1 = (c1 == pub, c1)
    return 0 if r0 == r1 else (1 if r0 > r1 else -1)


def own_round2(cfg, profile, c0, c1, pub, h1, stakes, h=""):
    p = len(h) % 2
    if h.endswith("f"):
        folder = (len(h) - 1) % 2
        return -stakes[0] if folder == 0 else stakes[1]
    if h.endswith("cc") or (len(h) >= 2 and h.endswith("c") and h[-2] == "r"):
        s = own_showdown(c0, c1, pub)
        return s * (stakes[1] if s > 0 else stakes[0])
    facing = h.endswith("r")
    actions = (["f", "c"] if h.count("r") >= 2 else ["f", "c", "r"]) if facing else ["c", "r"]
    row = profile[p][cfg.T.ikeys[p][(p, (c0, c1)[p], pub, h1, h)]]
    total = 0.0
    for prob, a in zip(row, actions):
        new = list(stakes)
        if a == "c" and facing:
            new[p] = stakes[1 - p]
        elif a == "r":
            new[p] = stakes[1 - p] + 4
        total += prob * own_round2(cfg, profile, c0, c1, pub, h1, new, h + a)
    return total


def own_leaf_value(cfg, profile, c0, c1, h1):
    left = [2, 2, 2]
    left[c0] -= 1
    left[c1] -= 1
    stakes = own_stakes(h1)
    return sum(left[pub] / sum(left) * own_round2(cfg, profile, c0, c1, pub, h1, stakes) for pub in range(3) if left[pub])


@pytest.mark.parametrize("name", ["exakt", "cfr1000", "cfr100", "cfr10"])
def test_blattwerte_gegen_eigene_runde_2(cfg, blueprints, name):
    bp = blueprints[name]
    for profile in [bp, R.biased(cfg.T, bp, 1, "r"), R.biased(cfg.T, bp, 0, "f")]:
        values = R.leaf_values(cfg.T, cfg.leaves, profile)
        assert len(values) == 45
        for ((c0, c1), h1), v in values.items():
            assert v == pytest.approx(own_leaf_value(cfg, profile, c0, c1, h1), abs=1e-9), (c0, c1, h1)


def test_trunk_mit_einem_wert_ist_der_wert_des_vollen_profils(cfg, blueprints):
    """Trunk mit der ersten Runde der Ausgangsstrategie auf beiden Seiten und einem Wert je Blatt = Wert des ganzen Profils."""
    bp = blueprints["cfr100"]
    game, _ = R.trunk_game(cfg, bp, 0, "eins")
    profile = S.uniform_strategy(game, exact=False)
    for p in (0, 1):
        mine = R.round_one_of(cfg.T, bp, p)
        for i, key in enumerate(game.ilist[p]):
            profile[p][i] = mine[key]
    assert S.profile_value(game, profile) == pytest.approx(S.profile_value(cfg.T, bp), abs=1e-9)


# --- Rumpfwert gegen die beste Antwort im Rumpfbaum ------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["eins", "vier"])
def test_lp_wert_ist_beste_antwort_und_schlaegt_zufaellige_erste_runden(cfg, blueprints, mode):
    bp = blueprints["cfr100"]
    for p in (0, 1):
        game, _ = R.trunk_game(cfg, bp, p, mode)
        trunk, value = R.solve_trunk(game, p, "lp")

        def guaranteed(mine):
            profile = S.uniform_strategy(game, exact=False)
            for i, key in enumerate(game.ilist[p]):
                if key in mine:
                    profile[p][i] = mine[key]
            br, _ = S.best_response(game, profile, 1 - p)
            return -br

        assert guaranteed(trunk) == pytest.approx(value, abs=1e-7)
        rng = SplitMix64(7 + p)
        for _ in range(15):
            noisy = {}
            for key, row in trunk.items():
                raw = [rng.uniform() for _ in row]
                noisy[key] = [x / sum(raw) for x in raw]
            assert guaranteed(noisy) <= value + 1e-7


def test_rumpf_mit_einem_wert_ist_fuer_beide_sitze_dasselbe_spiel(cfg, blueprints):
    bp = blueprints["cfr100"]
    values = []
    for p in (0, 1):
        game, _ = R.trunk_game(cfg, bp, p, "eins")
        values.append(R.solve_trunk(game, p, "lp")[1])
    assert values[0] + values[1] == pytest.approx(0.0, abs=1e-7)


# --- Verlust mit festgehaltener erster Runde: Einschließen durch CFR⁺ ----------------------------------------------------------------------------------------------------

class Restricted:
    """Leduc, in dem die erste Runde von p als Zufall mit festen Wahrscheinlichkeiten gespielt wird; alles andere bleibt."""

    def __init__(self, cfg, p, trunk):
        self.cfg, self.p, self.trunk = cfg, p, trunk
        self.base = R.LEDUC

    def root(self):
        return self.base.root()

    def _fixed(self, s):
        return self.base.kind(s) == "p" and s[2] == 1 and self.base.player(s) == self.p

    def kind(self, s):
        return "c" if self._fixed(s) else self.base.kind(s)

    def chance(self, s):
        if not self._fixed(s):
            return self.base.chance(s)
        row = self.trunk[self.base.infokey(s, self.p)]
        probs = [Fr(max(x, 0.0)).limit_denominator(10 ** 9) for x in row]
        big = max(range(len(probs)), key=lambda a: probs[a])
        probs[big] = 1 - sum(v for a, v in enumerate(probs) if a != big)
        return [(a, pr, self.base.child(s, a)) for a, pr in zip(self.base.actions(s), probs)]

    def player(self, s):
        return self.base.player(s)

    def actions(self, s):
        return self.base.actions(s)

    def child(self, s, a):
        return self.base.child(s, a)

    def infokey(self, s, p):
        return self.base.infokey(s, p)

    def payoff0(self, s):
        return self.base.payoff0(s)


@pytest.mark.parametrize("p", [0, 1])
def test_fixed_value_liegt_zwischen_den_cfr_schranken(cfg, blueprints, p):
    bp = blueprints["cfr100"]
    game, _ = R.trunk_game(cfg, bp, p, "eins")
    trunk, _ = R.solve_trunk(game, p, "lp")
    lp = R.fixed_value(cfg, p, R.paste(cfg.T, bp, p, trunk))
    tree = build(Restricted(cfg, p, trunk))
    solver = CFR.CFRSolver(tree, "cfrplus")
    for _ in range(300):
        solver.step()
    avg = solver.average()
    lower = -S.best_response(tree, avg, 1 - p)[0]        # was p mit seiner Durchschnittsstrategie sicher hat
    upper = S.best_response(tree, avg, p)[0]             # was p gegen die Durchschnittsstrategie von q holt
    assert lower - 1e-6 <= lp <= upper + 1e-6
    assert upper - lower < 0.05                          # die Schranken sind eng genug, um etwas zu sagen


def test_eigene_erste_runde_des_gleichgewichts_hat_keinen_verlust(cfg, blueprints):
    bp = blueprints["exakt"]
    assert R.exploitability_sum(cfg, bp) == pytest.approx(0.0, abs=1e-8)
    for p in (0, 1):
        assert R.round_one_loss(cfg, bp, p, R.round_one_of(cfg.T, bp, p)) == pytest.approx(0.0, abs=1e-7)


def test_verlust_ist_nie_negativ(tables):
    for name, cells in tables["cells"].items():
        for mode in ("eins", "vier"):
            for how in ("lp", "cfrplus"):
                assert min(cells[mode][how]["loss"]) >= -1e-6, (name, mode, how)
        for mode in ("eins", "vier"):
            for seat in ("seat0", "seat1"):
                assert min(tables["span"][name][mode][seat]) >= -1e-6, (name, mode, seat)
