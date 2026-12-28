"""Nicht bis zum Ende rechnen: die Tiefengrenze - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück 3 der Linie „Spiele mit verdeckter Information“. Man bricht die Rechnung nach der ersten Setzrunde von Leduc-Poker ab: Am Blatt steht entweder ein Wert, oder der Gegner wählt unter
vier Fortsetzungen (nach Brown, Sandholm, Amos 2018). Gemessen wird, was die so berechnete erste Runde auch dann noch verliert, wenn die zweite danach bestmöglich gespielt wird.
Teil A rechnet ein Beispiel von Hand (live), Teil B liest vorgerechnete Reihen (data/tables.json, tools/make_grid.py).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas  # noqa: F401  (vor Plotly laden: beim Kaltstart sah Plotly sonst ein halb geladenes pandas)
import streamlit as st

import tfg_constants as C
import tfg_evaluation as V
import tfg_rps as RPS
import tfg_rumpf as R
import tfg_tables as TB
from tfg_layout import dunkles_design, kopf_css
from tfg_pdf_export import build_pdf
from tfg_presets import init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from tfg_visualization import build_bars, tree_dot

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

TITEL = "Nicht bis zum Ende rechnen: die Tiefengrenze"
BASE = "https://sebastianhanisch-{}-demo.streamlit.app/"

st.set_page_config(page_title=f"{TITEL} – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tables():
    return TB.load_tables()


@st.cache_data(show_spinner=False)
def _rps():
    return RPS.analyse()


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def table(rows):
    st.dataframe(rows, hide_index=True, width="stretch")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in tfg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(f"🧩 {TITEL}")
st.markdown(
    """
Ein großes Spiel rechnet man oft nicht bis zum Ende: Man **bricht nach einigen Zügen ab** und setzt an die **Blätter** des abgeschnittenen Baums Werte ein. Bei verdeckten Karten hat eine Stellung aber
keinen Wert für sich: Er hängt davon ab, wie beide weiterspielen. Diese Demo zeigt an **Leduc**, einem kleinen Poker, was ein einziger Wert am Blatt kostet und was sich ändert, wenn der Gegner
dort unter **vier Fortsetzungen** wählen darf. Weiter unten: **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander(f"So funktioniert {TITEL}", expanded=True):
    st.markdown(
        """
1. **Leduc-Poker:** zwei Spieler, je ein Einsatz von 1 Chip, sechs Karten (Bube, Dame, König je zweimal). Jeder bekommt eine verdeckte Karte, dann folgt Setzrunde 1 (Einsatz 2), eine
   öffentliche Karte und Setzrunde 2 (Einsatz 4), je Runde höchstens zwei Erhöhungen. Ein Paar mit der öffentlichen Karte gewinnt, sonst die höhere Karte.
2. **Ausgangsstrategie:** eine vorher berechnete Strategie für das ganze Spiel. Wie gut sie ist, misst die **Ausnutzbarkeit**: was die beste Antwort über den Spielwert hinaus gewinnt, in Chips
   je Hand, beide Sitze zusammen (0 heißt Gleichgewicht).
3. **Abbruch nach Runde 1.** Entweder steht am Blatt **ein Wert** (der Erwartungswert, wenn beide in Runde 2 nach der Ausgangsstrategie spielen), oder der Gegner wählt dort, je eigener Karte und
   Verlauf, eine von **vier Fortsetzungen**: die Ausgangsstrategie oder eine Kopie, die öfter aufgibt, mitgeht oder erhöht (Wahrscheinlichkeit mal 5, neu normiert).
4. **Runde 1 lösen:** als lineares Programm, für jeden Sitz getrennt.
5. **Messen:** Der **Verlust, der mit Runde 1 feststeht**, ist das, was die berechnete erste Runde im vollen Spiel auch dann noch verliert, wenn die zweite Runde danach bestmöglich gespielt wird.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.radio("Ausgangsstrategie", list(R.BLUEPRINTS), key="bp_select", format_func=C.BLUEPRINT_LABELS.get,
             help="Aus ihr stammen die Werte an den Blättern. CFR⁺ ist ein Lernverfahren; mehr Schritte heißt näher am Gleichgewicht.")

bp = st.session_state["bp_select"]
sync_query_params({"bp_select": bp})

tables = _tables()
if tables is None:
    st.error("Die vorgerechneten Reihen (data/tables.json) fehlen oder gehören zu einem anderen Rechencode: `python tools/make_grid.py` ausführen.")
    st.stop()
s = V.summary(tables, bp)

# --- Skizze ------------------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ✂️ Wo die Rechnung abbricht")
st.caption("Ein Blatt des abgeschnittenen Spiels: links ein Wert, rechts vier. Die Werte sind die erwartete Auszahlung an den ersten Spieler, wenn beide Karten und der Verlauf bekannt sind; "
           "der Spieler selbst kennt nur seine eigene Karte.")
c1, c2 = st.columns(2)
pair = c1.selectbox("Karten (erster / zweiter Spieler)", C.CARD_PAIRS, index=C.CARD_PAIRS.index(C.DEFAULT_PAIR), key="pair_select",
                    format_func=lambda p: f"{C.CARD_NAMES[p[0]]} / {C.CARD_NAMES[p[1]]}")
history = c2.selectbox("Verlauf in Runde 1", list(C.HISTORY_LABELS), index=list(C.HISTORY_LABELS).index(C.DEFAULT_HISTORY), key="history_select",
                       format_func=C.HISTORY_LABELS.get)
values = tables["leaf_values"][bp][f"{pair[0]}{pair[1]}:{history}"]
pair_label = f"{C.CARD_NAMES[pair[0]]} gegen {C.CARD_NAMES[pair[1]]}"
g1, g2 = st.columns([1, 2])
g1.markdown("**Ein Wert am Blatt**")
g1.graphviz_chart(tree_dot(values, "eins", pair_label, C.HISTORY_LABELS[history], dunkles_design()), width="stretch")
g2.markdown("**Vier Fortsetzungen am Blatt**")
g2.graphviz_chart(tree_dot(values, "vier", pair_label, C.HISTORY_LABELS[history], dunkles_design()), width="stretch")
st.caption("In dieser Skizze wird die erste Runde des ersten Spielers gerechnet: Es wählt der zweite. Für den zweiten Spieler läuft es genauso mit vertauschten Rollen.")

st.markdown("---")

# --- Teil A --------------------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Teil A: Stein-Schere-Papier mit doppelter Schere, von Hand nachrechenbar")
st.markdown(
    "Gewinnt oder verliert die Schere, zählt es 2 statt 1 (Beispiel aus Brown, Sandholm, Amos 2018). Im Gleichgewicht spielt jeder Stein 0,4, Papier 0,4, Schere 0,2. "
    "Spieler 1 wählt zuerst, verdeckt; nach seinem Zug wird abgebrochen. Am Blatt steht der Wert seines Zuges, wenn Spieler 2 nach den Fortsetzungen spielt."
)
cases = _rps()


def _values_text(case) -> str:
    return "; ".join("(" + ", ".join(V.number(float(v), 0) for v in row) + ")" for row in case.leaf_values)


def _rule_text(case) -> str:
    return {"eins": "alle Blätter 0: jede Strategie erhält 0",
            "drei": "min(Papier − 2·Schere, 2·Schere − Stein, 2·Stein − 2·Papier) so groß wie möglich",
            "zwei": "min(0, Papier − 2·Schere) so groß wie möglich: Papier mindestens doppelt so oft wie Schere"}[case.key]


def _solution_text(case) -> str:
    if case.unique:
        return "genau eine: " + " / ".join(V.number(float(v), 1) for v in case.vertices[0])
    return "alle Strategien" if case.key == "eins" else "viele (Papier mindestens doppelt so oft wie Schere)"


table([{"Am Blatt": c.name, "Blattwerte für Stein, Papier, Schere": _values_text(c), "Spieler 1 sucht": _rule_text(c), "Optimale Strategien": _solution_text(c),
        "Verlust im vollen Spiel": f"{V.number(float(c.lowest), 0)} bis {V.number(float(c.highest), 0)}"} for c in cases])
st.caption("Eine Strategie (Stein r, Papier p, Schere s) erhält gegen Stein p − 2s, gegen Papier 2s − r, gegen Schere 2r − 2p. Verlust im vollen Spiel = 0 minus den kleinsten dieser drei Werte "
           "(der Spielwert ist 0). Die drei Werte sind genau dann alle mindestens 0, wenn p = 2s = r ist.")
show(V.verdict_rps(cases))

st.markdown("---")

# --- Teil B ---------------------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: Leduc, was kostet ein Wert am Blatt?")
m1, m2, m3 = st.columns(3)
m1.metric("Ausnutzbarkeit der Ausgangsstrategie", V.exploit_text(s.exploit), help="Chips je Hand, beide Sitze zusammen. Gemessen im vollen Spiel mit der besten Antwort.")
m2.metric("Verlust mit einem Wert", V.loss_text(s.one), help="Verlust, der mit Runde 1 feststeht (Chips je Hand, beide Sitze zusammen). Eine von gleich guten Lösungen des linearen Programms.")
m3.metric("Verlust mit vier Fortsetzungen", V.loss_text(s.four), delta=f"{V.signed(s.four - s.one, 2)} gegen ein Wert", delta_color="inverse",
          help="Derselbe Verlust, wenn der Gegner am Blatt unter vier Fortsetzungen wählt.")
st.plotly_chart(build_bars(s.one, s.four), width="stretch", key="bars_chart")
st.caption(f"Löser der ersten Runde: lineares Programm (HiGHS). Mit CFR⁺ als Löser ({R.TRUNK_STEPS:,}".replace(",", " ")
           + f" Schritte) sind es {V.loss_text(s.one_cfr)} mit einem Wert und {V.loss_text(s.four_cfr)} mit vier Fortsetzungen. "
           f"Zum Vergleich: Die erste Runde der Ausgangsstrategie selbst verliert {V.loss_text(s.own)}.")
verdict = V.verdict_main(s.one, s.four, s.exploit, s.one_high)
if st.button("📄 PDF erstellen", key="pdf_make"):
    st.session_state["pdf_bytes"] = (bp, build_pdf(s, verdict))
if st.session_state.get("pdf_bytes", (None, None))[0] == bp:
    st.download_button("📄 PDF herunterladen", st.session_state["pdf_bytes"][1], file_name="tiefengrenze.pdf", mime="application/pdf", key="pdf_download")

st.markdown("## ❓ Kernfrage: Welchen Wert hat eine Stellung, an der man abbricht?")
show(verdict)
if bp == "exakt":
    show(V.verdict_tie(s.one, s.own, V.same_trunk_value(tables), tables["cells"]["exakt"]["eins"]["lp"]["trunk_value"][0]))
st.markdown("Ein einzelner Wert reicht in diesem Beispiel nicht, um die richtige erste Runde zu erkennen. Mehrere Werte je Blatt geben dem Gegner die Möglichkeit, sich anzupassen. Wie weit das reicht, hängt in "
            "diesem Beispiel an der Güte der Ausgangsstrategie.")

with st.expander("Alle vier Ausgangsstrategien im Vergleich"):
    rows = []
    for name in R.BLUEPRINTS:
        t = V.summary(tables, name)
        rows.append({"Ausgangsstrategie": C.BLUEPRINT_LABELS[name], "Ausnutzbarkeit": V.exploit_text(t.exploit), "Runde 1 der Ausgangsstrategie": V.loss_text(t.own),
                     "ein Wert (LP)": V.loss_text(t.one), "ein Wert (CFR⁺)": V.loss_text(t.one_cfr), "vier Fortsetzungen (LP)": V.loss_text(t.four),
                     "vier Fortsetzungen (CFR⁺)": V.loss_text(t.four_cfr)})
    table(rows)
    st.caption("Spalten außer der ersten beiden: Verlust, der mit Runde 1 feststeht, in Chips je Hand, beide Sitze zusammen. LP und CFR⁺ sind die Löser der ersten Runde.")

st.markdown("---")

# --- Gleich gute Lösungen ------------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie viel hängt an der Wahl unter gleich guten Lösungen?")
st.caption(f"Das abgebrochene Spiel kann viele optimale erste Runden haben. Aus ihnen werden je Sitz und Blattmodell {tables['span_samples']} Ecken mit zufälliger Zielfunktion gezogen (SplitMix64); "
           "für jede wird der Verlust im vollen Spiel gerechnet.")
table([{"Blattmodell": "ein Wert", "kleinster Verlust": V.loss_text(s.one_low), "größter Verlust": V.loss_text(s.one_high), "Lösung des LP": V.loss_text(s.one)},
       {"Blattmodell": "vier Fortsetzungen", "kleinster Verlust": V.loss_text(s.four_low), "größter Verlust": V.loss_text(s.four_high), "Lösung des LP": V.loss_text(s.four)}])
show(V.verdict_span(s.one_low, s.one_high, s.four_low, s.four_high, tables["span_samples"]))
st.markdown(f"**Rundung zählt mit.** Stört man die Auszahlungen um 10⁻¹² ({tables['noise_runs']} Läufe, auch in der Rechnung der Ausgangsstrategie mit CFR⁺), liegt der Verlust mit einem Wert "
            f"{V.range_text(s.noise_one_low, s.noise_one_high)}. Ob vier Fortsetzungen mehr oder weniger verlieren als ein Wert, bleibt dabei gleich.")

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------------------------------------------------------

gen = tables["generated"]
gen_max = max(v for name in gen for rule in ("first", "keep") for v in [gen[name][rule][-1]])
ten = [V.summary(tables, name).factor10 for name in R.BLUEPRINTS if name != "cfr10"]
with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(
        f"""
**Annahmen.** Leduc wie in der [Demo zur verdeckten Information]({BASE.format("verdeckte-information")}), Nullsumme, zwei Spieler. Abgebrochen wird nach der ersten Setzrunde, also am Anfang des Spiels;
eine zusätzliche Nebenbedingung für die Werte des Gegners, die Brown, Sandholm, Amos für Teilspiele mitten im Spiel brauchen (S. 3), entfällt deshalb.

**Abweichungen von der Quelle.** Die Kopien verzerren mit Faktor 5 wie bei Pluribus (Beilage, S. 25), die Arbeit zur Tiefenbegrenzung nimmt 10. Mit Faktor 10 bleibt der Verlust mit vier Fortsetzungen bei den drei guten
Ausgangsstrategien bei höchstens {V.loss_text(max(ten))}, bei der schlechten sind es {V.loss_text(V.summary(tables, "cfr10").factor10)}. Wie in Modicum, dem Programm jener Arbeit, wählt nur der Gegner; Pluribus lässt auch den eigenen Spieler wählen. Weil die
Ausgangsstrategie kein exaktes Gleichgewicht ist, schlägt die Arbeit außerdem vor, selbst erzeugte Gegnerstrategien abzuschwächen (S. 4); das ist hier nicht gebaut. Die Zahlen der Quellen (großes Poker) sind mit den hiesigen nicht vergleichbar.

**Fortsetzungen selbst erzeugen.** Statt fester Verzerrungen kann man die beste Antwort des Gegners dazunehmen, neu rechnen und wiederholen. Mit den drei guten Ausgangsstrategien bleibt der Verlust mit der Ausgangsstrategie und
zwei erzeugten Fortsetzungen bei höchstens {V.loss_text(gen_max)}. Bei schlechter Ausgangsstrategie hängen die Zahlen daran, wie man nie erreichte Lagen behandelt; sie stehen hier deshalb nicht.

**Ein anderer Weg** ist DeepStack (Moravčík u. a.): Ein gelerntes Netz schätzt die Werte am Blatt, und zu seiner Eingabe gehören die Kartenverteilungen beider Spieler (S. 6). Hier nicht gebaut.

**Grenzen.** Ein Spiel, eine Tiefengrenze, vier Ausgangsstrategien: Die Zahlen sagen nichts über andere Spiele. Die Ausgangsstrategie wird hier vorab am ganzen Spiel berechnet, was in großen Spielen nicht geht. „Exaktes Gleichgewicht“ ist eines von vielen Gleichgewichten (das, das HiGHS findet).

**Bekannte Probleme.** Die LP-Lösung hängt am Löser und kann auf anderen Rechnern anders ausfallen; die angezeigten Zahlen sind vorgerechnet und gelten für diesen Lauf.

**Nachbarn:** [Den Rest neu rechnen]({BASE.format("teilspiel")}) rechnet bis zum Ende. Bei vollständiger Information hat eine Stellung einen Wert für sich: [Minimax]({BASE.format("minimax")}) und
[AlphaZero an Hex]({BASE.format("alphazero-hex")}).
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben** sind das Spiel Leduc, eine Ausgangsstrategie $\pi = (\pi_0, \pi_1)$ und der Sitz $p$, dessen erste Runde gerechnet wird; $q = 1 - p$ ist der Gegner. **Gesucht** ist die erste Runde $\sigma_p^1$.

| Symbol | Bedeutung |
|---|---|
| $z$ | Blatt: Zustand am Ende von Runde 1 (beide Karten und der Verlauf), 45 Stück |
| $J$ | Informationsmenge von $q$ am Blatt: seine Karte und der Verlauf |
| $k$ | Fortsetzung, $k = 1$ ist $\pi_q$ selbst |
| $v_k(z)$ | Wert des Blatts, wenn $q$ in Runde 2 nach Fortsetzung $k$ und $p$ nach $\pi_p$ spielt |
| $\kappa(J)$ | Wahl von $q$ in der Informationsmenge $J$ (auch gemischt) |

**Fortsetzungen.** In jeder Informationsmenge $I$ von $q$ in Runde 2: $\sigma_q^k(I,a) \propto \pi_q(I,a)\cdot w_k(a)$ mit $w_k(a) = 5$ für die verzerrte Aktion (Aufgeben, Mitgehen bzw. Erhöhen) und sonst $1$.

**Abgebrochenes Spiel.** $p$ sucht
$$\max_{\sigma_p^1}\ \min_{\sigma_q^1,\,\kappa}\ \mathbb{E}\big[u_p\big]$$
mit $u_p$ aus den Endknoten in Runde 1 (Aufgeben) bzw. $v_{\kappa(J(z))}(z)$ an den Blättern. „Ein Wert“ ist der Fall mit nur $k = 1$.

**Verlust, der mit Runde 1 feststeht.** Mit $v_p$ als Spielwert für $p$:
$$L_p(\sigma_p^1) = v_p - \max_{\sigma_p^2}\ \min_{\sigma_q}\ u_p\big(\sigma_p^1\sigma_p^2,\ \sigma_q\big), \qquad L = L_0 + L_1.$$

**Ausnutzbarkeit** der Ausgangsstrategie: $\big(\max_{\sigma_0} u_0(\sigma_0,\pi_1) - v_0\big) + \big(\max_{\sigma_1} u_1(\pi_0,\sigma_1) + v_0\big)$, mit $v_0$ als Spielwert des ersten Spielers.

**Löser.** Sequenzform als lineares Programm (HiGHS) bzw. CFR⁺; für $L_p$ dasselbe Programm mit festgehaltenen Sequenzen der ersten Runde.

**Literatur.** N. Brown, T. Sandholm, B. Amos: Depth-Limited Solving for Imperfect-Information Games, 2018, arXiv 1805.08195 (ohne den Beweis im Anhang C gelesen).
N. Brown, T. Sandholm: Superhuman AI for multiplayer poker, Science 365, 2019 (Beilage, S. 25). M. Moravčík u. a.: DeepStack, arXiv 1701.01724 (Seiten 1 bis 20). Die Regeln von Leduc nach Southey u. a. 2005 (S. 2) und Waugh u. a. 2009 (S. 4).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
