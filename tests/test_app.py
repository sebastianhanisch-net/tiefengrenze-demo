"""End-to-end Smoke-Test mit Streamlits AppTest: Standard, jeder Knopf, jede Ausgangsstrategie, jede Lage der Skizze, PDF, Permalink."""

import os

from streamlit.testing.v1 import AppTest

import tfg_constants as C
import tfg_rumpf as R

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for k, v in (query or {}).items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception_and_shows_the_default():
    at = _fresh_app()
    assert at.sidebar.radio(key="bp_select").value == "cfr1000"
    assert not at.error


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert len(labels) == len(C.PRESETS) + 1       # drei Presets und „PDF erstellen“
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_blueprint_renders():
    at = _fresh_app()
    for name in R.BLUEPRINTS:
        at.sidebar.radio(key="bp_select").set_value(name).run(timeout=TIMEOUT)
        assert not at.exception, (name, [str(e) for e in at.exception])
        assert not at.error, name


def test_every_situation_of_the_sketch_renders():
    at = _fresh_app()
    for pair in C.CARD_PAIRS:
        at.selectbox(key="pair_select").set_value(pair).run(timeout=TIMEOUT)
        assert not at.exception, (pair, [str(e) for e in at.exception])
    for history in C.HISTORY_LABELS:
        at.selectbox(key="history_select").set_value(history).run(timeout=TIMEOUT)
        assert not at.exception, (history, [str(e) for e in at.exception])


def test_pdf_is_created_after_a_click():
    at = _fresh_app()
    at.button(key="pdf_make").click().run(timeout=TIMEOUT)
    assert not at.exception
    name, data = at.session_state["pdf_bytes"]
    assert name == "cfr1000" and data.startswith(b"%PDF")


def test_permalink_is_read_and_unknown_values_are_ignored():
    assert _fresh_app({"bp": "exakt"}).sidebar.radio(key="bp_select").value == "exakt"
    assert _fresh_app({"bp": "unsinn"}).sidebar.radio(key="bp_select").value == "cfr1000"


def test_verdict_changes_with_the_blueprint():
    at = _fresh_app({"bp": "cfr10"})
    assert any("nichts zurück" in w.value for w in at.warning)
    at = _fresh_app({"bp": "cfr1000"})
    assert any("holen den Verlust zurück" in w.value for w in at.success)
    at = _fresh_app({"bp": "exakt"})
    assert any("Am Rumpfwert lässt sich die richtige Wahl nicht erkennen" in i.value for i in at.info)
