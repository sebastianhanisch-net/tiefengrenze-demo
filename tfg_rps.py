"""Teil A: Stein-Schere-Papier mit doppelter Schere (Brown, Sandholm, Amos 2018, S. 2), in Brüchen.

Gewinnt oder verliert die Schere, zählt es 2 statt 1. Spieler 1 wählt zuerst, verdeckt; Spieler 2 wählt, ohne die Wahl zu sehen. Bricht man nach dem Zug von Spieler 1 ab, braucht jeder
Zug von Spieler 1 am Blatt einen Wert. „Fortsetzungen“ sind die Strategien, unter denen Spieler 2 am Blatt wählen darf (er sieht den Zug von Spieler 1 nicht, also wählt er für alle
drei Blätter dieselbe). Die Rechnung von Spieler 1: die Strategie mit dem größten garantierten Wert. Alles exakt mit `fractions`."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as Fr
from itertools import combinations

ACTIONS = ("Stein", "Papier", "Schere")
MATRIX = ((0, -1, 2),        # Auszahlung an Spieler 1: Zeile = Zug von Spieler 1, Spalte = Zug von Spieler 2
          (1, 0, -2),
          (-2, 2, 0))
EQUILIBRIUM = (Fr(2, 5), Fr(2, 5), Fr(1, 5))

CASES = ("eins", "drei", "zwei")
CASE_NAMES = {"eins": "Ein Wert (Gleichgewicht)", "drei": "Drei Fortsetzungen (Stein, Papier, Schere)", "zwei": "Zwei Fortsetzungen (Gleichgewicht, immer Stein)"}


def pure(i: int) -> tuple:
    return tuple(Fr(int(j == i)) for j in range(3))


CONTINUATIONS = {"eins": (EQUILIBRIUM,), "drei": (pure(0), pure(1), pure(2)), "zwei": (EQUILIBRIUM, pure(0))}


def leaf_value(move: int, continuation) -> Fr:
    """Wert des Blatts „Spieler 1 hat `move` gezogen“, wenn Spieler 2 danach nach `continuation` spielt."""
    return sum(Fr(MATRIX[move][j]) * continuation[j] for j in range(3))


def value_against(x, continuation) -> Fr:
    """Erwartete Auszahlung von Spieler 1 mit der Strategie x, wenn am Blatt die Fortsetzung `continuation` gewählt wird."""
    return sum(x[i] * leaf_value(i, continuation) for i in range(3))


def loss(x) -> Fr:
    """Verlust im vollen Spiel: Spielwert 0 minus das, was x gegen die beste Antwort von Spieler 2 sicher hat."""
    return -min(sum(x[i] * MATRIX[i][j] for i in range(3)) for j in range(3))


# --- Eckenaufzählung in Brüchen -----------------------------------------------------------------------------------------------------------------------------

def _solve(rows, rhs):
    """Lineares Gleichungssystem in Brüchen (quadratisch); None, wenn es nicht eindeutig lösbar ist."""
    n = len(rows)
    M = [list(r) + [b] for r, b in zip(rows, rhs)]
    for col in range(n):
        pivot = next((r for r in range(col, n) if M[r][col] != 0), None)
        if pivot is None:
            return None
        M[col], M[pivot] = M[pivot], M[col]
        M[col] = [v / M[col][col] for v in M[col]]
        for r in range(n):
            if r != col and M[r][col] != 0:
                M[r] = [a - M[r][col] * b for a, b in zip(M[r], M[col])]
    return [M[r][n] for r in range(n)]


def vertices(equalities, inequalities, n: int) -> list:
    """Alle Ecken von {z ∈ Q^n : a·z = b für (a, b) in equalities, a·z ≤ b für (a, b) in inequalities}."""
    found = []
    for active in combinations(inequalities, n - len(equalities)):
        rows = [a for a, _ in equalities] + [a for a, _ in active]
        rhs = [b for _, b in equalities] + [b for _, b in active]
        z = _solve([[Fr(v) for v in r] for r in rows], [Fr(v) for v in rhs])
        if z is None:
            continue
        if all(sum(Fr(a[k]) * z[k] for k in range(n)) <= b for a, b in inequalities) and z not in found:
            found.append(z)
    return found


def _simplex_rows(extra: int = 0):
    """x ≥ 0 und Summe 1; `extra` weitere Variablen hängen hinten an."""
    pad = [0] * extra
    eq = [([1, 1, 1] + pad, Fr(1))]
    ineq = [([-int(i == k) for k in range(3)] + pad, Fr(0)) for i in range(3)]
    return eq, ineq


def guaranteed_value(continuations) -> Fr:
    """max über x von min über die Fortsetzungen (LP über Ecken in Brüchen)."""
    eq, ineq = _simplex_rows(1)
    for c in continuations:
        ineq.append(([-leaf_value(i, c) for i in range(3)] + [1], Fr(0)))          # t ≤ x·v_c
    return max(z[3] for z in vertices(eq, ineq, 4))


def solution_vertices(continuations) -> list:
    """Ecken der Menge aller optimalen Strategien von Spieler 1 im abgebrochenen Spiel."""
    best = guaranteed_value(continuations)
    eq, ineq = _simplex_rows()
    for c in continuations:
        ineq.append(([-leaf_value(i, c) for i in range(3)], -best))
    return [tuple(z) for z in vertices(eq, ineq, 3)]


def loss_range(continuations) -> tuple:
    """(kleinster, größter) Verlust im vollen Spiel über alle optimalen Strategien. Der größte liegt in einer Ecke (der Verlust ist konvex); den kleinsten
    liefert eine zweite Eckenaufzählung mit einer Hilfsvariable für den Verlust."""
    best = guaranteed_value(continuations)
    highest = max(loss(x) for x in solution_vertices(continuations))
    eq, ineq = _simplex_rows(1)
    for c in continuations:
        ineq.append(([-leaf_value(i, c) for i in range(3)] + [0], -best))
    for j in range(3):
        ineq.append(([-Fr(MATRIX[i][j]) for i in range(3)] + [-1], Fr(0)))           # loss_j(x) ≤ s
    ineq.append(([0, 0, 0, -1], Fr(0)))
    lowest = min(z[3] for z in vertices(eq, ineq, 4))
    return lowest, highest


@dataclass(frozen=True)
class Case:
    key: str
    name: str
    leaf_values: tuple          # je Fortsetzung die Werte der drei Blätter
    value: Fr                   # garantierter Wert im abgebrochenen Spiel
    vertices: tuple
    lowest: Fr
    highest: Fr

    @property
    def unique(self) -> bool:
        return len(self.vertices) == 1


def analyse_case(key: str) -> Case:
    conts = CONTINUATIONS[key]
    low, high = loss_range(conts)
    return Case(key, CASE_NAMES[key], tuple(tuple(leaf_value(i, c) for i in range(3)) for c in conts), guaranteed_value(conts),
                tuple(sorted(solution_vertices(conts))), low, high)


def analyse() -> list:
    return [analyse_case(k) for k in CASES]
