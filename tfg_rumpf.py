"""Die Tiefengrenze in Leduc: Abbruch nach der ersten Setzrunde, ein Wert oder mehrere Fortsetzungen am Blatt, und der Verlust, der mit Runde 1 feststeht.

Begriffe in diesem Modul:

* **Blatt**: ein Zustand am Ende der ersten Setzrunde, vor der öffentlichen Karte (45 Stück: zwei private Karten und der Verlauf von Runde 1).
* **Ausgangsstrategie**: eine fertig berechnete Strategie für das ganze Spiel. Sie liefert die Werte an den Blättern.
* **Rumpf** von Spieler p: die erste Runde als eigenes Spiel. An jedem Blatt wählt der andere Spieler q, je eigener Karte und Verlauf, eine von mehreren Fortsetzungen
  (Strategien für Runde 2). Bei nur einer Fortsetzung steht am Blatt einfach ein Wert. Die eigene Fortsetzung von p bleibt die Ausgangsstrategie.
* **Verlust, der mit Runde 1 feststeht**: Spielwert von p minus der beste Wert, den p im vollen Spiel noch erreichen kann, wenn die berechnete erste Runde festgehalten
  wird. Er hängt nicht davon ab, wie man die zweite Runde danach rechnet.

Auszahlungen (wie in tfg_games) aus Sicht von Spieler 0; Chips je Hand."""

from __future__ import annotations

from fractions import Fraction as Fr

import numpy as np

import tfg_cfr as CFR
import tfg_games as G
import tfg_seqform as Q
import tfg_strategy as S
from tfg_rng import SplitMix64
from tfg_tree import build

FAKTOR = 5.0                                   # Verzerrung wie bei Pluribus (Beilage S. 25); Brown, Sandholm, Amos nehmen 10
BLUEPRINTS = ("exakt", "cfr1000", "cfr100", "cfr10")
BLUEPRINT_STEPS = {"cfr1000": 1000, "cfr100": 100, "cfr10": 10}
TRUNK_STEPS = 1000                             # CFR⁺-Schritte, wenn der Rumpf mit CFR⁺ statt per LP gelöst wird
CONTINUATION_ACTIONS = ("f", "c", "r")         # zur Ausgangsstrategie kommen Kopien mit mehr Aufgeben, Mitgehen, Erhöhen
OPT_TOL = 1e-7                                 # so weit darf eine „gleich gute“ Lösung des Rumpfs unter dem LP-Wert liegen

LEDUC = G.Leduc()


class Setting:
    """Alles, was je Aufruf gleich bleibt: der Baum von Leduc, seine Sequenzform, der Spielwert und die Blätter."""

    def __init__(self):
        self.T = build(LEDUC)
        self.SF = Q.SeqForm(self.T)
        self.A = self.SF.dense_A()
        self.E = self.SF.E.astype(float)
        self.F = self.SF.F.astype(float)
        v0, x0 = Q.solve_lp(self.SF, 0)
        self.v0 = v0
        self.x0 = x0
        self.leaves = leaf_states()

    def value_of_seat(self, p: int) -> float:
        return self.v0 if p == 0 else -self.v0


# --- Blätter und ihre Werte -----------------------------------------------------------------------------------------------------------------------------

def leaf_states() -> list:
    """Alle Zustände am Ende der ersten Runde (ohne Aufgeben), in Vorordnung."""
    out = []

    def rec(s):
        h = s[3]
        if h.endswith("f"):
            return
        if LEDUC._round_over(h):
            out.append(s)
            return
        for a in LEDUC.actions(s):
            rec(LEDUC.child(s, a))

    for _, _, s0 in LEDUC.chance(LEDUC.root()):
        for _, _, s1 in LEDUC.chance(s0):
            rec(s1)
    return out


def leaf_key(s) -> tuple:
    """(private Ränge beider Spieler, Verlauf der ersten Runde)."""
    return (s[0], s[3])


def state_value(T, s, st) -> float:
    """Erwartete Auszahlung an Spieler 0 ab dem Zustand s, wenn beide nach der Strategie st spielen."""
    k = LEDUC.kind(s)
    if k == "t":
        return float(LEDUC.payoff0(s))
    if k == "c":
        return sum(float(pr) * state_value(T, ns, st) for _, pr, ns in LEDUC.chance(s))
    p = LEDUC.player(s)
    row = st[p][T.ikeys[p][LEDUC.infokey(s, p)]]
    return sum(row[a] * state_value(T, LEDUC.child(s, act), st) for a, act in enumerate(LEDUC.actions(s)) if row[a] != 0.0)


def leaf_values(T, leaves, profile) -> dict:
    """Wert jedes Blatts (an Spieler 0), wenn beide in Runde 2 nach `profile` spielen."""
    return {leaf_key(s): state_value(T, s, profile) for s in leaves}


def biased(T, st, q: int, action: str, factor: float = FAKTOR):
    """Fortsetzung von q: in der zweiten Runde die Wahrscheinlichkeit der Aktion `action` mal `factor`, danach neu normieren."""
    out = [[list(r) for r in st[0]], [list(r) for r in st[1]]]
    for i, key in enumerate(T.ilist[q]):
        if key[2] is None or action not in T.iacts[q][i]:
            continue
        row = out[q][i]
        row[T.iacts[q][i].index(action)] *= factor
        tot = sum(row)
        out[q][i] = [v / tot for v in row]
    return out


def continuations(T, bp, q: int, mode: str, factor: float = FAKTOR) -> list:
    """Die Fortsetzungen, unter denen q am Blatt wählt: „eins“ = nur die Ausgangsstrategie, „vier“ = dazu je eine Kopie mit mehr Aufgeben, Mitgehen, Erhöhen."""
    if mode == "eins":
        return [bp]
    if mode == "vier":
        return [bp] + [biased(T, bp, q, a, factor) for a in CONTINUATION_ACTIONS]
    raise ValueError(mode)


# --- Der Rumpf --------------------------------------------------------------------------------------------------------------------------------------------

class Rumpf:
    """Erste Runde von Leduc als eigenes Spiel. An den Blättern wählt q eine von len(values) Fortsetzungen (bei einer ist das Blatt ein Endknoten)."""

    def __init__(self, q: int, values: list):
        self.q, self.values = q, values

    def root(self):
        return ("L", LEDUC.root())

    def _leaf(self, s) -> bool:
        st = s[1]
        return len(st[0]) == 2 and not st[3].endswith("f") and LEDUC._round_over(st[3])

    def kind(self, s) -> str:
        if s[0] == "T":
            return "t"
        st = s[1]
        if len(st[0]) < 2:
            return "c"
        if st[3].endswith("f"):
            return "t"
        if LEDUC._round_over(st[3]):
            return "p" if len(self.values) > 1 else "t"
        return "p"

    def chance(self, s):
        return [(a, pr, ("L", ns)) for a, pr, ns in LEDUC.chance(s[1])]

    def player(self, s) -> int:
        return self.q if self._leaf(s) else LEDUC.player(s[1])

    def actions(self, s):
        return tuple(range(len(self.values))) if self._leaf(s) else LEDUC.actions(s[1])

    def child(self, s, a):
        if self._leaf(s):
            return ("T", s[1], a)
        return ("L", LEDUC.child(s[1], a))

    def infokey(self, s, p):
        if self._leaf(s):
            return (p, "fort", s[1][0][p], s[1][3])          # q kennt am Blatt nur die eigene Karte und den Verlauf
        return LEDUC.infokey(s[1], p)

    def payoff0(self, s):
        if s[0] == "T":
            return Fr(self.values[s[2]][leaf_key(s[1])])
        st = s[1]
        if st[3].endswith("f"):
            return LEDUC.payoff0(st)
        return Fr(self.values[0][leaf_key(st)])


def trunk_game(cfg: Setting, bp, p: int, mode: str, factor: float = FAKTOR, jitter=None):
    """(Baum des Rumpfs von p, Blattwerte je Fortsetzung). `jitter` darf die Blattwerte verändern (Störungsprüfung)."""
    q = 1 - p
    values = [leaf_values(cfg.T, cfg.leaves, c) for c in continuations(cfg.T, bp, q, mode, factor)]
    if jitter:
        values = [jitter(v) for v in values]
    return build(Rumpf(q, values)), values


def round_one(R, beh, p: int) -> dict:
    """{Informationsschlüssel: Zeile} für die erste Runde von p aus einer Strategie auf dem Rumpfbaum (ohne die Fortsetzungswahl)."""
    return {key: beh[i] for i, key in enumerate(R.ilist[p]) if key[1] != "fort"}


def solve_trunk(R, p: int, how: str = "lp", steps: int = TRUNK_STEPS):
    """Erste Runde von p: (Zeilen je Informationsschlüssel, Wert des Rumpfs für p). Beim CFR⁺ ist der Wert der, den p mit der Durchschnittsstrategie sicher hat."""
    if how == "lp":
        SF = Q.SeqForm(R)
        value, x = Q.solve_lp(SF, p)
        return round_one(R, Q.realization_to_behavior(SF, x, p), p), value
    solver = CFR.CFRSolver(R, how)
    for _ in range(steps):
        solver.step()
    profile = solver.average()
    br, _ = S.best_response(R, profile, 1 - p)
    return round_one(R, profile[p], p), -br


def paste(T, bp, p: int, trunk: dict):
    """Volles Profil: die Ausgangsstrategie, für p die erste Runde durch `trunk` ersetzt."""
    out = [[list(r) for r in bp[0]], [list(r) for r in bp[1]]]
    for key, row in trunk.items():
        out[p][T.ikeys[p][key]] = list(row)
    return out


def round_one_of(T, st, p: int) -> dict:
    """Die erste Runde von p aus einer Strategie auf dem vollen Baum, als {Informationsschlüssel: Zeile} (Umkehrung von `paste` für die erste Runde)."""
    return {key: list(st[p][i]) for i, key in enumerate(T.ilist[p]) if key[2] is None}


# --- Der Verlust, der mit Runde 1 feststeht --------------------------------------------------------------------------------------------------------------------------------------------

def fixed_value(cfg: Setting, p: int, st) -> float:
    """LP-Wert von p im vollen Spiel, wenn die Entscheidungen der ersten Runde von p auf denen von `st` festgehalten sind (die zweite Runde ist frei)."""
    from scipy import optimize

    A, E, F = cfg.A, cfg.E, cfg.F
    if p == 1:
        A, E, F = -A.T, F, E
    n, m = A.shape
    rq = F.shape[0]
    x_fix = Q.behavior_to_realization(cfg.SF, st[p], p)
    bounds = [(0, None)] * n + [(None, None)] * rq
    bounds[0] = (1.0, 1.0)
    for s in range(1, n):
        i, _ = cfg.SF.seq[p][s]
        if cfg.T.ilist[p][i][2] is None:                                  # öffentliche Karte noch nicht da: erste Runde
            bounds[s] = (float(x_fix[s]), float(x_fix[s]))
    c = np.concatenate([np.zeros(n), -np.eye(rq)[0]])
    A_ub = np.hstack([-A.T, F.T])
    A_eq = np.hstack([E, np.zeros((E.shape[0], rq))])
    b_eq = np.zeros(E.shape[0])
    b_eq[0] = 1.0
    res = optimize.linprog(c, A_ub=A_ub, b_ub=np.zeros(m), A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP mit festgehaltener erster Runde nicht gelöst: {res.message}")
    return float(-res.fun)


def round_one_loss(cfg: Setting, bp, p: int, trunk: dict) -> float:
    """Verlust, der mit Runde 1 feststeht: Spielwert von p minus bester erreichbarer Wert bei festgehaltener erster Runde."""
    return cfg.value_of_seat(p) - fixed_value(cfg, p, paste(cfg.T, bp, p, trunk))


# --- Ausgangsstrategien --------------------------------------------------------------------------------------------------------------------------------------------

def blueprint(cfg: Setting, name: str, payoff_noise=None):
    """Die Ausgangsstrategie `name`: „exakt“ = das Gleichgewicht, das HiGHS im Sequenzform-LP findet; sonst CFR⁺ mit so vielen Schritten.

    `payoff_noise` (nur für die Störungsprüfung): Funktion, die die Gleitkomma-Auszahlungen des Baums verändert."""
    if name == "exakt":
        _, x1 = Q.solve_lp(cfg.SF, 1)
        return [Q.realization_to_behavior(cfg.SF, cfg.x0, 0), Q.realization_to_behavior(cfg.SF, x1, 1)]
    saved = cfg.T.payf
    if payoff_noise:
        cfg.T.payf = payoff_noise(saved)
    try:
        solver = CFR.CFRSolver(cfg.T, "cfrplus")
        for _ in range(BLUEPRINT_STEPS[name]):
            solver.step()
        return solver.average()
    finally:
        cfg.T.payf = saved


def exploitability_sum(cfg: Setting, st) -> float:
    """Ausnutzbarkeit, beide Sitze zusammen: was die besten Antworten über den Spielwert hinaus gewinnen (Chips je Hand)."""
    g0, g1, _ = S.exploitability(cfg.T, st, cfg.v0)
    return g0 + g1


# --- Eine Zelle: Ausgangsstrategie und Blattmodell ---------------------------------------------------------------------------------------------------------------------

def cell(cfg: Setting, bp, mode: str, how: str = "lp", factor: float = FAKTOR, jitter=None) -> dict:
    """Erste Runde beider Sitze (je ein Rumpf) und ihr Verlust. Rückgabe: loss [Sitz 0, Sitz 1], trunk_value [Sitz 0, Sitz 1]."""
    loss, value = [], []
    for p in (0, 1):
        R, _ = trunk_game(cfg, bp, p, mode, factor, jitter)
        trunk, v = solve_trunk(R, p, how)
        loss.append(round_one_loss(cfg, bp, p, trunk))
        value.append(v)
    return {"loss": loss, "trunk_value": value}


def equilibrium_trunk_value(cfg: Setting, bp, p: int, mode: str) -> float:
    """Wert des Rumpfs für p, wenn p die erste Runde der Ausgangsstrategie `bp` spielt und q im Rumpf bestmöglich antwortet (ohne LP, nur Baumdurchlauf)."""
    R, _ = trunk_game(cfg, bp, p, mode)
    profile = S.uniform_strategy(R, exact=False)
    mine = round_one_of(cfg.T, bp, p)
    for i, key in enumerate(R.ilist[p]):
        if key in mine:
            profile[p][i] = mine[key]
    br, _ = S.best_response(R, profile, 1 - p)
    return -br


# --- Gleich gute Lösungen: wie weit kann der Verlust streuen? -----------------------------------------------------------------------------------------------

class _OptimalFace:
    """Alle Lösungen des Rumpf-LP von p, deren Wert höchstens OPT_TOL unter dem Optimum liegt; `vertex(c)` liefert die Ecke, die c·x maximiert."""

    def __init__(self, R, p: int):
        SF = Q.SeqForm(R)
        A, E, F = SF.dense_A(), SF.E.astype(float), SF.F.astype(float)
        if p == 1:
            A, E, F = -A.T, F, E
        n, m = A.shape
        rq = F.shape[0]
        self.R, self.SF, self.p, self.n, self.rq = R, SF, p, n, rq
        self.best, _ = Q.solve_lp(SF, p)
        cut = np.zeros(n + rq)
        cut[n] = -1.0                                                      # −q₀ ≤ −(Optimum − Toleranz)
        self.A_ub = np.vstack([np.hstack([-A.T, F.T]), cut])
        self.b_ub = np.concatenate([np.zeros(m), [-(self.best - OPT_TOL)]])
        self.A_eq = np.hstack([E, np.zeros((E.shape[0], rq))])
        self.b_eq = np.zeros(E.shape[0])
        self.b_eq[0] = 1.0
        self.bounds = [(0, None)] * n + [(None, None)] * rq

    def vertex(self, objective) -> dict:
        from scipy import optimize

        c = np.concatenate([-objective, np.zeros(self.rq)])
        res = optimize.linprog(c, A_ub=self.A_ub, b_ub=self.b_ub, A_eq=self.A_eq, b_eq=self.b_eq, bounds=self.bounds, method="highs")
        if res.status != 0:
            raise RuntimeError(f"LP auf der optimalen Seite nicht gelöst: {res.message}")
        return round_one(self.R, Q.realization_to_behavior(self.SF, res.x[:self.n], self.p), self.p)


def span(cfg: Setting, bp, mode: str, samples: int = 200, seed: int = 1) -> dict:
    """Verlust unter zufällig gewählten gleich guten Lösungen des Rumpfs (je Sitz `samples` Ecken mit zufälliger Zielfunktion, SplitMix64).

    Rückgabe je Sitz die Liste der Verluste: min/max der Summe entsteht aus den Minima bzw. Maxima der beiden Sitze (die Rümpfe sind unabhängig)."""
    out = []
    for p in (0, 1):
        R, _ = trunk_game(cfg, bp, p, mode)
        face = _OptimalFace(R, p)
        rng = SplitMix64(seed * 1000 + p)
        losses = []
        for _ in range(samples):
            objective = np.array([rng.uniform() - 0.5 for _ in range(face.n)])
            losses.append(round_one_loss(cfg, bp, p, face.vertex(objective)))
        out.append(losses)
    return {"seat0": out[0], "seat1": out[1]}


# --- Selbst erzeugte Fortsetzungen (nur für den Absatz in README und App) -----------------------------------------------------------------------------------------------

def best_response_continuation(cfg: Setting, bp, p: int, trunk: dict, keep_unreached: bool):
    """Die beste Antwort von q auf (berechnete erste Runde von p, Ausgangsstrategie in Runde 2) als neue Fortsetzung.

    In Lagen, die q nie erreichen kann (alle Aktionen gleich viel wert), wählt `best_response` die erste Aktion. `keep_unreached` behält dort die Ausgangsstrategie."""
    q = 1 - p
    full = paste(cfg.T, bp, p, trunk)
    _, choice = S.best_response(cfg.T, full, q)
    reach = S.reach_of_others(cfg.T, full, q)
    out = [[list(r) for r in bp[0]], [list(r) for r in bp[1]]]
    rows = []
    for i, c in enumerate(choice):
        unreached = sum(reach[h] for h in cfg.T.inodes[q][i]) <= 1e-12
        rows.append(list(bp[q][i]) if keep_unreached and unreached else [1.0 if a == c else 0.0 for a in range(cfg.T.nact[q][i])])
    out[q] = rows
    return out


def generated(cfg: Setting, bp, rounds: int = 3, keep_unreached: bool = False) -> list:
    """Verlust (beide Sitze) mit der Ausgangsstrategie und k−1 erzeugten Fortsetzungen, k = 1 .. rounds (das LP löst den Rumpf)."""
    sets = [[leaf_values(cfg.T, cfg.leaves, bp)], [leaf_values(cfg.T, cfg.leaves, bp)]]     # je Sitz p: Blattwerte der Fortsetzungen von q
    out = []
    for _ in range(rounds):
        losses, trunks = [], []
        for p in (0, 1):
            R = build(Rumpf(1 - p, sets[p]))
            trunk, _ = solve_trunk(R, p, "lp")
            trunks.append(trunk)
            losses.append(round_one_loss(cfg, bp, p, trunk))
        out.append(losses[0] + losses[1])
        for p in (0, 1):
            br = best_response_continuation(cfg, bp, p, trunks[p], keep_unreached)
            sets[p] = sets[p] + [leaf_values(cfg.T, cfg.leaves, br)]
    return out


# --- Störungsprüfung -----------------------------------------------------------------------------------------------------------------------------------------------

def jitter_list(seed: int, size: float = 1e-12):
    """Funktion, die eine Liste von Zahlen um einen relativen Faktor bis ±size/2 stört (SplitMix64); None (Knoten ohne Auszahlung) bleibt None."""
    rng = SplitMix64(seed)

    def apply(values):
        return [None if v is None else v * (1.0 + size * (rng.uniform() - 0.5)) for v in values]

    return apply


def jitter_dict(seed: int, size: float = 1e-12):
    apply = jitter_list(seed, size)

    def inner(values: dict) -> dict:
        keys = sorted(values)
        return dict(zip(keys, apply([values[k] for k in keys])))

    return inner
