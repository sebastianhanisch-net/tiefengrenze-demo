"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

from fractions import Fraction as Fr

import tfg_constants as C
import tfg_evaluation as V
import tfg_rps as RPS


def test_holen_den_verlust_zurueck():
    kind, text = V.verdict_main(0.47, 0.004, 0.027, 0.5)
    assert kind == "success" and "holen den Verlust zurück" in text
    assert "0,47 Chips je Hand" in text and "0,004" in text and "beide Sitze zusammen" in text
    assert V.verdict_main(0.47, C.RECOVERED_LIMIT, 0.0, 0.5)[0] == "success"        # die Grenze gehört dazu


def test_verringern_ohne_ganz_zurueckzuholen():
    kind, text = V.verdict_main(0.47, C.RECOVERED_LIMIT + 0.001, 0.0, 0.5)
    assert kind == "info" and "nicht ganz" in text


def test_fortsetzungen_holen_nichts_zurueck():
    kind, text = V.verdict_main(0.30, 0.48, 1.22, 0.71)
    assert kind == "warning" and "nichts zurück" in text
    assert "0,30" in text and "0,48" in text and "Ausnutzbarkeit 1,22" in text and "bis 0,71" in text
    assert "noch mehr verlieren" not in V.verdict_main(0.30, 0.48, 1.22, 0.48)[1]


def test_kein_unterschied():
    kind, text = V.verdict_main(0.005, 0.00501, 0.1, 0.1)
    assert kind == "info" and "Kein Unterschied" in text


def test_streuung_der_gleich_guten_loesungen():
    kind, text = V.verdict_span(0.17, 0.54, 0.0, 0.00001, 200)
    assert kind == "success" and "200 zufällig" in text and "von 0,17 bis 0,54" in text and "von 0 bis unter 0,001" in text
    assert V.range_text(0.12, 0.1201) == "durchweg 0,12" and V.range_text(0.1, 0.11) == "von 0,10 bis 0,11"
    assert "keine schlechte Wahl" in text
    kind, text = V.verdict_span(0.3, 0.71, 0.48, 0.48, 200)
    assert kind == "warning" and "jede gezogene Lösung" in text
    kind, text = V.verdict_span(0.3, 0.71, 0.0, 0.48, 200)
    assert kind == "warning" and "bleiben schlechte Wahlen möglich" in text
    assert V.verdict_span(0.0, 0.005, 0.0, 0.001, 200)[0] == "info"


def test_gleicher_rumpfwert_verschiedener_verlust():
    kind, text = V.verdict_tie(0.47, 0.0, True, -0.0856)
    assert kind == "info" and "−0,0856" in text and "0,47" in text and "die andere 0" in text
    assert V.verdict_tie(0.47, 0.0, False, -0.0856)[0] == "warning"
    assert V.verdict_tie(0.00001, 0.0, True, -0.0856)[0] == "warning"
    assert V.verdict_tie(0.47, 0.3, True, -0.0856)[0] == "warning"


def test_teil_a():
    kind, text = V.verdict_rps(RPS.analyse())
    assert kind == "success"
    assert "von 0 bis 2" in text and "0,4 / 0,4 / 0,2" in text and "genau eine" in text and "zwischen 0 und 2" in text


def test_teil_a_warnt_wenn_das_beispiel_nicht_passt():
    cases = RPS.analyse()
    broken = [c if c.key != "drei" else RPS.Case(c.key, c.name, c.leaf_values, c.value, c.vertices + ((Fr(1), Fr(0), Fr(0)),), c.lowest, c.highest) for c in cases]
    assert V.verdict_rps(broken)[0] == "warning"
