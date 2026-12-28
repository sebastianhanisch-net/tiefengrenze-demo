"""Jede Zahl der README (und die festen Zahlen der App) wird hier aus data/tables.json bzw. dem Code nachgerechnet.

Die Zahlen aus dem linearen Programm gelten für die gespeicherten Reihen; das Nachrechnen selbst steht in tests/test_measurements.py."""

import re
import subprocess
import sys
from fractions import Fraction as Fr
from pathlib import Path

import pytest

import tfg_constants as C
import tfg_evaluation as V
import tfg_games as G
import tfg_rps as RPS
import tfg_rumpf as R
import tfg_tables as TB

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
LABELS = {"exakt": "exaktes Gleichgewicht", "cfr1000": "CFR⁺, 1 000 Schritte", "cfr100": "CFR⁺, 100 Schritte", "cfr10": "CFR⁺, 10 Schritte"}


@pytest.fixture(scope="module")
def summaries(tables):
    return {name: V.summary(tables, name) for name in R.BLUEPRINTS}


@pytest.mark.parametrize("name", R.BLUEPRINTS)
def test_haupttabelle(summaries, name):
    s = summaries[name]
    row = (f"| {LABELS[name]} ({V.exploit_text(s.exploit)}) | {V.loss_text(s.own)} | {V.loss_text(s.one)} | {V.loss_text(s.one_cfr)} | "
           f"{V.loss_text(s.four)} | {V.loss_text(s.four_cfr)} |")
    assert row in README, row


@pytest.mark.parametrize("name", R.BLUEPRINTS)
def test_tabelle_der_gleich_guten_loesungen(summaries, name):
    s = summaries[name]

    def span(a, b):
        return V.loss_text(a) if V.loss_text(a) == V.loss_text(b) else f"{V.loss_text(a)} bis {V.loss_text(b)}"

    row = f"| {LABELS[name]} | {span(s.one_low, s.one_high)} | {span(s.noise_one_low, s.noise_one_high)} | {span(s.four_low, s.four_high)} |"
    assert row in README, row


def test_aussagen_ueber_die_ausnutzbarkeit_und_ebene(summaries, tables):
    e, t, h, z = (summaries[n] for n in R.BLUEPRINTS)
    assert [V.exploit_text(x.exploit) for x in (e, t, h, z)] == ["0", "0,0005", "0,027", "1,22"]
    # exakt: gleicher Rumpfwert, verschiedener Verlust
    assert V.same_trunk_value(tables)
    assert V.number(tables["cells"]["exakt"]["eins"]["lp"]["trunk_value"][0], 4) == "−0,0856" and "(−0,0856 Chips" in README
    assert e.own < 1e-6 and V.loss_text(e.one) == "0,47" and "die LP-Lösung verliert 0,47" in README
    # bei 1 000 und 100 Schritten: die gezogenen Lösungen sind fast gleich und verlieren 0,10 bis 0,12
    assert V.loss_text(min(t.one_low, h.one_low)) == "0,10" and V.loss_text(max(t.one_high, h.one_high)) == "0,12" and "0,10 bis 0,12" in README
    assert t.one_high - t.one_low < 0.02 and h.one_high - h.one_low < 0.001


def test_vier_fortsetzungen_holen_den_verlust_zurueck(summaries):
    good = [summaries[n] for n in ("exakt", "cfr1000", "cfr100")]
    worst = max(max(s.four_high, s.four, s.four_cfr) for s in good)
    assert V.loss_text(worst) == "0,004" and "höchstens 0,004 (exakt, 1 000 und 100 Schritte" in README
    assert all(s.four_high < s.one_low for s in good)          # jede gezogene Lösung mit vier liegt unter jeder mit einem Wert


def test_schlechte_ausgangsstrategie(summaries):
    z = summaries["cfr10"]
    assert V.loss_text(z.four_low) == V.loss_text(z.four_high) == "0,48"
    assert (V.loss_text(z.one), V.loss_text(z.one_cfr), V.loss_text(z.four_cfr)) == ("0,30", "0,44", "0,47")
    assert V.loss_text(z.one_high) == "0,71" and z.one_high > z.four_high and "welche bis 0,71" in README
    assert z.four > z.one and z.four_cfr > z.one_cfr


def test_stoerung_und_richtungen(summaries, tables):
    t = summaries["cfr1000"]
    assert (V.loss_text(t.noise_one_low), V.loss_text(t.noise_one_high)) == ("0,11", "0,18") and "zwischen 0,11 und 0,18" in README
    assert tables["noise_runs"] == len(TB.NOISE_SEEDS) == 5 and "(5 Läufe," in README and "in allen 5 Läufen" in README
    for name, s in summaries.items():
        for run in tables["noise"][name]:
            assert (run["vier_lp"] > run["eins_lp"]) == (s.four > s.one), name
            assert (run["vier_cfrplus"] > run["eins_cfrplus"]) == (s.four_cfr > s.one_cfr), name
            # auch das Urteil der Kernfrage bleibt dasselbe
            assert V.verdict_main(run["eins_lp"], run["vier_lp"], s.exploit, s.one_high)[0] == V.verdict_main(s.one, s.four, s.exploit, s.one_high)[0], name


def test_faktor_10(summaries):
    good = max(summaries[n].factor10 for n in ("exakt", "cfr1000", "cfr100"))
    assert V.loss_text(good) == "0,006" and V.loss_text(summaries["cfr10"].factor10) == "0,44"
    assert "höchstens 0,006 bei den drei guten Ausgangsstrategien, 0,44 bei 10 Schritten" in README


def test_erzeugte_fortsetzungen(tables):
    worst = max(run[-1] for name in TB.GENERATED_BLUEPRINTS for run in tables["generated"][name].values())
    assert V.loss_text(worst) == "0,007" and "höchstens 0,007" in README
    assert TB.GENERATED_ROUNDS == 3 and set(TB.GENERATED_BLUEPRINTS) == {"exakt", "cfr1000", "cfr100"}


def test_zahlen_der_ziehung(tables):
    assert tables["span_samples"] == 200 and "200 Ecken" in README and "200 zufällige Ecken je Sitz" in README
    assert tables["leaves"] == 45 and "45 Stück" in README and "Am Blatt (45 Stück)" in README


def test_teil_a_tabelle():
    cases = {c.key: c for c in RPS.analyse()}
    assert (cases["eins"].lowest, cases["eins"].highest) == (0, 2)
    assert cases["drei"].unique and cases["drei"].vertices[0] == (Fr(2, 5), Fr(2, 5), Fr(1, 5)) and cases["drei"].highest == 0
    assert (cases["zwei"].lowest, cases["zwei"].highest) == (0, 2)
    for x in cases["zwei"].vertices:                      # „Papier mindestens doppelt so oft wie Schere“
        assert x[1] >= 2 * x[2]
    assert "| alle | 0 bis 2 |" in README and "| genau eine: 0,4 / 0,4 / 0,2 | 0 |" in README
    assert "| Papier mindestens doppelt so oft wie Schere | 0 bis 2 |" in README
    assert RPS.MATRIX[0][2] == 2 and RPS.MATRIX[2][1] == 2 and RPS.MATRIX[1][0] == 1


def test_regeln_und_konstanten():
    assert G.Leduc.SIZE == {1: 2, 2: 4} and "Setzrunde 1 (Einsatz 2)" in README and "Setzrunde 2 (Einsatz 4)" in README
    assert R.FAKTOR == 5.0 and "mit 5 multipliziert" in README and "mal 5" in APP
    assert R.BLUEPRINT_STEPS == {"cfr1000": 1000, "cfr100": 100, "cfr10": 10} and R.TRUNK_STEPS == 1000
    assert set(C.BLUEPRINT_LABELS) == set(R.BLUEPRINTS)


def test_testzahl_in_der_readme():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    count = int(re.search(r"(\d+) tests? collected", out.stdout).group(1))
    assert f"{count} Tests" in README, count
