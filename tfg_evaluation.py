"""Kennzahlen und Verdikte aus den vorgerechneten Reihen (data/tables.json). Verdikte sind reine Funktionen: (Art, Text), die App ruft st.<Art>(Text).

Einheit aller Verluste und Ausnutzbarkeiten: Chips je Hand, beide Sitze zusammen."""

from __future__ import annotations

from dataclasses import dataclass

import tfg_constants as C

SAME = 1e-4          # zwei Verluste unterscheiden sich erst ab diesem Abstand


def number(x: float, digits: int = 2) -> str:
    """Dezimalkomma; eine auf Rundung kleine negative Zahl wird als 0 gezeigt."""
    text = f"{x:.{digits}f}".replace(".", ",")
    return text.lstrip("-") if float(f"{x:.{digits}f}") == 0 else text.replace("-", "−")


def signed(x: float, digits: int = 2) -> str:
    text = number(x, digits)
    return text if text.startswith("−") or float(text.replace(",", ".")) == 0 else "+" + text


def loss_text(x: float) -> str:
    """Verlust in Chips je Hand: genau 0 (bis auf Rundung des LP), „unter 0,001“, drei Stellen unter 0,01, sonst zwei."""
    if abs(x) < 1e-6:
        return "0"
    if x < 0.001:
        return "unter 0,001"
    return number(x, 3) if x < 0.01 else number(x, 2)


def exploit_text(x: float) -> str:
    """Ausnutzbarkeit der Ausgangsstrategie (aus CFR⁺ bitgenau reproduzierbar)."""
    if x < 1e-6:
        return "0"
    if x < 0.001:
        return number(x, 4)
    return number(x, 3) if x < 0.1 else number(x, 2)


@dataclass(frozen=True)
class Summary:
    """Die Zahlen einer Ausgangsstrategie (Verluste beider Sitze zusammen)."""

    name: str
    exploit: float
    own: float                 # Verlust der ersten Runde der Ausgangsstrategie selbst
    one: float                 # ein Wert am Blatt, Rumpf per LP
    four: float                # vier Fortsetzungen, Rumpf per LP
    one_cfr: float             # ein Wert, Rumpf per CFR⁺
    four_cfr: float
    factor10: float            # vier Fortsetzungen, Verzerrung mal 10 statt mal 5
    one_low: float             # kleinster und größter Verlust unter den zufällig gezogenen gleich guten Lösungen
    one_high: float
    four_low: float
    four_high: float
    noise_one_low: float       # ein Wert (LP) unter Störung der Auszahlungen um 1e-12, mit dem ungestörten Lauf
    noise_one_high: float


def span_range(tables: dict, name: str, mode: str) -> tuple:
    """(kleinste, größte) Summe: die beiden Rümpfe sind unabhängig, also addieren sich die Minima und die Maxima."""
    s = tables["span"][name][mode]
    return min(s["seat0"]) + min(s["seat1"]), max(s["seat0"]) + max(s["seat1"])


def summary(tables: dict, name: str) -> Summary:
    cells = tables["cells"][name]
    one_low, one_high = span_range(tables, name, "eins")
    four_low, four_high = span_range(tables, name, "vier")
    noisy = [sum(cells["eins"]["lp"]["loss"])] + [run["eins_lp"] for run in tables["noise"][name]]
    return Summary(
        name=name, exploit=tables["blueprints"][name]["exploit"], own=sum(tables["blueprints"][name]["own_round_one_loss"]),
        one=sum(cells["eins"]["lp"]["loss"]), four=sum(cells["vier"]["lp"]["loss"]), one_cfr=sum(cells["eins"]["cfrplus"]["loss"]),
        four_cfr=sum(cells["vier"]["cfrplus"]["loss"]), factor10=sum(tables["factor10"][name]["loss"]),
        one_low=one_low, one_high=one_high, four_low=four_low, four_high=four_high,
        noise_one_low=min(noisy), noise_one_high=max(noisy))


def same_trunk_value(tables: dict, name: str = "exakt", tol: float = 1e-6) -> bool:
    """Hat die LP-Lösung im Ein-Wert-Rumpf denselben Wert wie die erste Runde der Ausgangsstrategie selbst (beide Sitze)?"""
    c = tables["cells"][name]["eins"]["lp"]
    return all(abs(a - b) <= tol for a, b in zip(c["trunk_value"], c["own_value"]))


# --- Verdikte ------------------------------------------------------------------------------------------------------------------------------------------------

def verdict_main(one: float, four: float, exploit: float, one_high: float) -> tuple[str, str]:
    """Kernfrage: ein Wert gegen vier Fortsetzungen, in beiden Richtungen. `one_high` ist der größte Verlust unter den gezogenen gleich guten Lösungen mit einem Wert."""
    both = (f"Mit **einem Wert** am Blatt verliert die Lösung des linearen Programms {loss_text(one)} Chips je Hand, mit **vier Fortsetzungen** {loss_text(four)} "
            "(beide Sitze zusammen).")
    if four > one + SAME:
        text = (f"**Hier holen die Fortsetzungen nichts zurück.** {both} Die Ausgangsstrategie ist weit vom Gleichgewicht entfernt (Ausnutzbarkeit {exploit_text(exploit)}), "
                "und die Werte aller vier Fortsetzungen stammen aus ihr.")
        if one_high > four + SAME:
            text += f" Mit einem Wert gibt es aber auch gleich gute Lösungen, die noch mehr verlieren (bis {loss_text(one_high)})."
        return "warning", text
    if four >= one - SAME:
        return "info", f"**Kein Unterschied zwischen beiden Blattmodellen.** {both}"
    if four <= C.RECOVERED_LIMIT:
        return "success", f"**Die Fortsetzungen holen den Verlust zurück.** {both}"
    return "info", f"**Die Fortsetzungen verringern den Verlust, holen ihn aber nicht ganz zurück.** {both}"


def range_text(low: float, high: float) -> str:
    """„von x bis y“, oder „durchweg x“, wenn beide Enden gleich angezeigt werden."""
    a, b = loss_text(low), loss_text(high)
    return f"durchweg {a}" if a == b else f"von {a} bis {b}"


def verdict_span(one_low: float, one_high: float, four_low: float, four_high: float, samples: int) -> tuple[str, str]:
    """Wie weit streut der Verlust unter gleich guten Lösungen des abgebrochenen Spiels?"""
    text = (f"Unter {samples} zufällig gezogenen gleich guten Lösungen je Sitz liegt der Verlust **mit einem Wert** {range_text(one_low, one_high)}, "
            f"**mit vier Fortsetzungen** {range_text(four_low, four_high)} (Chips je Hand, beide Sitze zusammen).")
    if four_high <= C.RECOVERED_LIMIT < one_high:
        return "success", text + " Unter den gezogenen Lösungen lässt das Spiel mit vier Fortsetzungen dem Löser keine schlechte Wahl."
    if four_low > C.RECOVERED_LIMIT:
        return "warning", text + " Mit vier Fortsetzungen verliert hier jede gezogene Lösung, egal welche der Löser nimmt."
    if four_high > C.RECOVERED_LIMIT:
        return "warning", text + " Auch mit vier Fortsetzungen bleiben schlechte Wahlen möglich."
    return "info", text


def verdict_tie(one_loss: float, own_loss: float, equal_value: bool, value0: float) -> tuple[str, str]:
    """Nur für das exakte Gleichgewicht: gleicher Rumpfwert, verschiedener Verlust."""
    if equal_value and own_loss < SAME < one_loss:
        return "info", (f"Im abgebrochenen Spiel hat die LP-Lösung denselben Wert wie die erste Runde des Gleichgewichts selbst (für den ersten Spieler {number(value0, 4)} Chips). "
                        f"Trotzdem verliert die eine {loss_text(one_loss)} und die andere {loss_text(own_loss)}: **Am Rumpfwert lässt sich die richtige Wahl nicht erkennen.**")
    return "warning", "Die beiden ersten Runden haben hier nicht denselben Rumpfwert oder denselben Verlust; der Vergleich oben gilt für diese Zelle nicht."


def verdict_rps(cases: list) -> tuple[str, str]:
    """Teil A: ein Wert gegen drei Fortsetzungen gegen zwei (tfg_rps.Case-Objekte)."""
    by = {c.key: c for c in cases}
    one, three, two = by["eins"], by["drei"], by["zwei"]
    ok = one.highest > 0 and three.unique and three.highest == 0 and two.highest > 0
    if not ok:
        return "warning", "Das Rechenbeispiel liefert nicht die erwarteten drei Fälle."
    x = three.vertices[0]
    return "success", (f"Mit einem Wert sieht jede Strategie gleich gut aus, der Verlust im vollen Spiel reicht von {number(float(one.lowest), 0)} bis {number(float(one.highest), 0)}. "
                       f"Mit den drei reinen Fortsetzungen bleibt **genau eine** Strategie übrig: {' / '.join(number(float(v), 1) for v in x)}. "
                       f"Zwei Fortsetzungen reichen hier nicht: Der Verlust bleibt zwischen {number(float(two.lowest), 0)} und {number(float(two.highest), 0)}.")
