"""Die vorgerechneten Reihen gehören zum Rechencode und lassen sich nachrechnen.

CFR⁺ rechnet in reinem Python (nur Grundrechenarten): solche Zahlen werden fast genau verglichen. Was vom linearen Programm (HiGHS) abhängt, kann auf einer anderen Plattform eine andere
der gleich guten Lösungen wählen: dort gelten Richtungen und Bänder."""

import pytest

import tfg_evaluation as V
import tfg_rumpf as R
import tfg_tables as TB

TOL = 1e-6


def test_hash_passt_zum_rechencode(tables):
    assert tables["generator_hash"] == TB.tables_hash()


def test_alle_zellen_sind_da(tables):
    assert set(tables["blueprints"]) == set(tables["cells"]) == set(tables["span"]) == set(tables["noise"]) == set(tables["leaf_values"]) == set(R.BLUEPRINTS)
    for name in R.BLUEPRINTS:
        assert len(tables["span"][name]["eins"]["seat0"]) == len(tables["span"][name]["vier"]["seat1"]) == tables["span_samples"] == TB.SPAN_SAMPLES
        assert len(tables["noise"][name]) == tables["noise_runs"] == len(TB.NOISE_SEEDS)
    assert set(tables["generated"]) == set(TB.GENERATED_BLUEPRINTS)


def test_ausnutzbarkeit_und_eigene_erste_runde_neu_gerechnet(cfg, blueprints, tables):
    for name in ("cfr1000", "cfr100", "cfr10"):
        bp = blueprints[name]
        assert R.exploitability_sum(cfg, bp) == pytest.approx(tables["blueprints"][name]["exploit"], abs=TOL), name
        for p in (0, 1):
            assert R.round_one_loss(cfg, bp, p, R.round_one_of(cfg.T, bp, p)) == pytest.approx(tables["blueprints"][name]["own_round_one_loss"][p], abs=1e-6), (name, p)
    assert R.exploitability_sum(cfg, blueprints["exakt"]) == pytest.approx(tables["blueprints"]["exakt"]["exploit"], abs=1e-6)


@pytest.mark.parametrize("mode", ["eins", "vier"])
def test_zellen_mit_cfr_als_loeser_neu_gerechnet(cfg, blueprints, tables, mode):
    cell = R.cell(cfg, blueprints["cfr100"], mode, "cfrplus")
    stored = tables["cells"]["cfr100"][mode]["cfrplus"]
    assert cell["loss"] == pytest.approx(stored["loss"], abs=TOL)
    assert cell["trunk_value"] == pytest.approx(stored["trunk_value"], abs=TOL)


@pytest.mark.parametrize("name", ["cfr1000", "cfr100"])
def test_zellen_mit_lp_richtung_neu_gerechnet(cfg, blueprints, tables, name):
    """Gute Näherung: ein Wert verliert deutlich, vier Fortsetzungen fast nichts (LP-Lösung plattformabhängig, deshalb nur Richtung und grobe Größe)."""
    one = sum(R.cell(cfg, blueprints[name], "eins", "lp")["loss"])
    four = sum(R.cell(cfg, blueprints[name], "vier", "lp")["loss"])
    assert one > 0.05 and four < 0.01 and four < one
    assert sum(tables["cells"][name]["eins"]["lp"]["loss"]) > 0.05


def test_exaktes_gleichgewicht_vier_fortsetzungen_neu_gerechnet(cfg, blueprints):
    """Mit einem Wert darf hier jede Plattform eine andere der gleich guten Lösungen wählen (auch die ohne Verlust): geprüft wird nur, dass vier Fortsetzungen nichts verlieren."""
    assert sum(R.cell(cfg, blueprints["exakt"], "vier", "lp")["loss"]) < 0.01


def test_schlechte_ausgangsstrategie_neu_gerechnet(cfg, blueprints):
    """Vier Fortsetzungen verlieren viel; welche Lösung mit einem Wert das LP wählt, hängt an der Plattform (die gezogenen reichen von 0,30 bis 0,71), deshalb kein Vergleich beider."""
    one = sum(R.cell(cfg, blueprints["cfr10"], "eins", "lp")["loss"])
    four = sum(R.cell(cfg, blueprints["cfr10"], "vier", "lp")["loss"])
    assert one > 0.2 and four > 0.4


def test_faktor_10_neu_gerechnet_cfr100(cfg, blueprints, tables):
    four = sum(R.cell(cfg, blueprints["cfr100"], "vier", "lp", factor=10.0)["loss"])
    assert four == pytest.approx(sum(tables["factor10"]["cfr100"]["loss"]), abs=0.002)


@pytest.mark.parametrize("mode", ["eins", "vier"])
def test_stichprobe_der_gleich_guten_loesungen(cfg, blueprints, tables, mode):
    """Die ersten 5 Ziehungen desselben Zufallsstroms; auf derselben Plattform dieselben Ecken, sonst innerhalb der gespeicherten Spanne."""
    drawn = R.span(cfg, blueprints["cfr100"], mode, samples=5, seed=TB.SPAN_SEED)
    for seat in ("seat0", "seat1"):
        stored = tables["span"]["cfr100"][mode][seat]
        assert all(min(stored) - 0.01 <= x <= max(stored) + 0.01 for x in drawn[seat]), (seat, drawn[seat])


def test_blattwerte_neu_gerechnet(cfg, blueprints, tables):
    bp = blueprints["cfr100"]
    values = [R.leaf_values(cfg.T, cfg.leaves, c) for c in R.continuations(cfg.T, bp, 1, "vier")]
    for (cards, history) in values[0]:
        stored = tables["leaf_values"]["cfr100"][f"{cards[0]}{cards[1]}:{history}"]
        assert [v[(cards, history)] for v in values] == pytest.approx(stored, abs=TOL)


def test_erzeugte_fortsetzungen_neu_gerechnet(cfg, blueprints, tables):
    again = R.generated(cfg, blueprints["cfr100"], TB.GENERATED_ROUNDS, False)
    assert again[0] > 0.05 and again[-1] < 0.02 and again[-1] < again[0]
    assert tables["generated"]["cfr100"]["first"][-1] < 0.02


def test_richtungen_halten_unter_stoerung_der_auszahlungen(tables):
    """Regel für Leduc (Werte reagieren auf Rundung): ein Urteil gilt nur, wenn die Richtung unter Störungen um 1e-12 hält."""
    for name in R.BLUEPRINTS:
        base = V.summary(tables, name)
        for run in tables["noise"][name]:
            for how, one, four in (("lp", base.one, base.four), ("cfrplus", base.one_cfr, base.four_cfr)):
                run_one, run_four = run[f"eins_{how}"], run[f"vier_{how}"]
                assert (run_four > run_one) == (four > one), (name, how, run_one, run_four)
                assert (run_four <= 0.01) == (four <= 0.01), (name, how, run_one, run_four)


def test_erzeugte_fortsetzungen_haengen_bei_10_schritten_an_der_regel(cfg, blueprints):
    """„Bei schlechter Ausgangsstrategie hängen die Zahlen daran, wie man nie erreichte Lagen behandelt“: beide Regeln geben bei CFR⁺ mit 10 Schritten verschiedene Reihen."""
    first = R.generated(cfg, blueprints["cfr10"], rounds=3, keep_unreached=False)
    keep = R.generated(cfg, blueprints["cfr10"], rounds=3, keep_unreached=True)
    assert max(abs(a - b) for a, b in zip(first, keep)) > 0.05
