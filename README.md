# Nicht bis zum Ende rechnen: die Tiefengrenze – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-tiefengrenze-demo.streamlit.app/)**

Stück 3 der Linie **Spiele mit verdeckter Information** in der „Konzepte“-Reihe der Website „Sebastian Hanisch – Operations Research und Machine Learning“. Wurzel der Linie ist die
[Demo zur verdeckten Information](https://sebastianhanisch-verdeckte-information-demo.streamlit.app/) ([Quelltext](https://github.com/sebastian-hanisch/verdeckte-information-demo)): Sie löst das ganze Spiel auf einmal.
Stück 2, [den Rest neu rechnen](https://sebastianhanisch-teilspiel-demo.streamlit.app/), rechnet während der Partie bis zum Ende. Hier endet die Rechnung vorher.

Alles ist eine Miniatur am kleinen Poker **Leduc**: die Idee der tiefenbegrenzten Suche wie in Pluribus, nicht ein Nachbau.

## Warum dieses Problem

Bei vollständiger Information hat eine Stellung einen Wert, mit dem man die Rechnung abbrechen kann (wie in der [Minimax-Demo](https://sebastianhanisch-minimax-demo.streamlit.app/) oder bei
[AlphaZero an Hex](https://sebastianhanisch-alphazero-hex-demo.streamlit.app/)). Bei verdeckten Karten hängt der Wert einer Stellung davon ab, wie beide weiterspielen.
**Kernfrage:** Welchen Wert hat eine Stellung, an der man abbricht?

## Modell

* **Leduc:** zwei Spieler, je ein Einsatz von 1 Chip, sechs Karten (Bube, Dame, König je zweimal), eine verdeckte Karte, Setzrunde 1 (Einsatz 2), eine öffentliche Karte, Setzrunde 2 (Einsatz 4), höchstens zwei
  Erhöhungen je Runde.
* **Ausgangsstrategie:** eine vorab berechnete Strategie für das ganze Spiel. Ihre **Ausnutzbarkeit** ist, was die beste Antwort über den Spielwert hinaus gewinnt, in Chips je Hand, beide Sitze zusammen. (Die Wurzeldemo nennt
  die größere der beiden Lücken, nicht ihre Summe.) Vier Stufen: das exakte Gleichgewicht (eines von vielen, das HiGHS findet) und CFR⁺ mit 1 000, 100 und 10 Schritten.
* **Abbruch:** nach der ersten Setzrunde. Am Blatt (45 Stück) steht **ein Wert** (beide spielen Runde 2 nach der Ausgangsstrategie), oder der Gegner wählt, je eigener Karte und Verlauf, eine von **vier Fortsetzungen**: die
  Ausgangsstrategie oder eine Kopie, in der das Gewicht von Aufgeben, Mitgehen bzw. Erhöhen mit 5 multipliziert ist (neu normiert).
* **Runde 1:** als lineares Programm (Sequenzform), jeder Sitz für sich; zum Vergleich auch mit CFR⁺.
* **Maß:** der **Verlust, der mit Runde 1 feststeht** (Chips je Hand, beide Sitze zusammen): was die berechnete erste Runde im vollen Spiel auch dann noch verliert, wenn die zweite Runde danach bestmöglich gespielt wird.
  Ein LP im vollen Spiel mit festgehaltener erster Runde; er hängt nicht davon ab, wie man die zweite Runde rechnet.

Formeln im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Schritt | Verfahren | Datei |
|---|---|---|
| Ausgangsstrategie | Sequenzform-LP (HiGHS) bzw. CFR⁺ | `tfg_seqform.py`, `tfg_cfr.py` |
| Rumpf (Runde 1 mit Werten an den Blättern) | eigenes Spiel, LP bzw. CFR⁺ | `tfg_rumpf.py` |
| Verlust | LP im vollen Spiel mit festgehaltener erster Runde | `tfg_rumpf.py` |
| Teil A (Handbeispiel) | Eckenaufzählung in Brüchen | `tfg_rps.py` |

Teil B ist vorgerechnet (`data/tables.json`, `python tools/make_grid.py`), mit einem Hash über die Rechendateien.

## Befunde (gemessen, keine Behauptungen)

### Teil A: Stein-Schere-Papier mit doppelter Schere

Gewinnt oder verliert die Schere, zählt es 2; das Gleichgewicht ist Stein 0,4, Papier 0,4, Schere 0,2. Spieler 1 wählt zuerst, verdeckt; danach wird abgebrochen (Beispiel aus Brown, Sandholm, Amos 2018, S. 2).

| Am Blatt | Optimale Strategien für Spieler 1 | Verlust im vollen Spiel |
|---|---|---|
| ein Wert (Gleichgewicht): jedes Blatt 0 | alle | 0 bis 2 |
| drei Fortsetzungen (Stein, Papier, Schere) | genau eine: 0,4 / 0,4 / 0,2 | 0 |
| zwei Fortsetzungen (Gleichgewicht, immer Stein) | Papier mindestens doppelt so oft wie Schere | 0 bis 2 |

### Teil B: Leduc

Verlust, der mit Runde 1 feststeht, in Chips je Hand, beide Sitze zusammen. LP und CFR⁺ sind die Löser der ersten Runde.

| Ausgangsstrategie (Ausnutzbarkeit) | Runde 1 der Ausgangsstrategie selbst | ein Wert, LP | ein Wert, CFR⁺ | vier Fortsetzungen, LP | vier Fortsetzungen, CFR⁺ |
|---|---|---|---|---|---|
| exaktes Gleichgewicht (0) | 0 | 0,47 | 0,29 | 0 | unter 0,001 |
| CFR⁺, 1 000 Schritte (0,0005) | unter 0,001 | 0,11 | 0,20 | unter 0,001 | unter 0,001 |
| CFR⁺, 100 Schritte (0,027) | 0,006 | 0,12 | 0,12 | 0,004 | 0,004 |
| CFR⁺, 10 Schritte (1,22) | 0,24 | 0,30 | 0,44 | 0,48 | 0,47 |

**Die Zahl mit einem Wert ist die Wahl eines Lösers unter gleich guten Lösungen.** Aus diesen wurden je Sitz 200 Ecken mit zufälliger Zielfunktion gezogen; außerdem wurden die Auszahlungen um 10⁻¹² gestört (5 Läufe,
auch in der Rechnung der Ausgangsstrategie mit CFR⁺):

| Ausgangsstrategie | ein Wert: gezogene Lösungen | ein Wert (LP): unter Störung | vier Fortsetzungen: gezogene Lösungen |
|---|---|---|---|
| exaktes Gleichgewicht | 0,10 bis 0,54 | 0,47 | 0 |
| CFR⁺, 1 000 Schritte | 0,10 bis 0,11 | 0,11 bis 0,18 | unter 0,001 |
| CFR⁺, 100 Schritte | 0,12 | 0,12 | 0,004 |
| CFR⁺, 10 Schritte | 0,30 bis 0,71 | 0,30 | 0,48 |

* **Ein Wert am Blatt reicht nicht.** Mit den exakten Gleichgewichtswerten hat die erste Runde des Gleichgewichts selbst im abgebrochenen Spiel denselben Wert wie die Lösung des LP (−0,0856 Chips für den ersten Spieler): Sie
  verliert nichts, die LP-Lösung verliert 0,47. Am abgebrochenen Spiel lässt sich die richtige Wahl nicht erkennen. Bei den guten Näherungen (1 000 und 100 Schritte) sind die gezogenen Lösungen fast gleich und verlieren trotzdem
  0,10 bis 0,12.
* **Vier Fortsetzungen holen den Verlust bei guter Ausgangsstrategie fast ganz zurück:** höchstens 0,004 (exakt, 1 000 und 100 Schritte; alle gezogenen Lösungen).
* **Bei schlechter Ausgangsstrategie (10 Schritte) nicht:** Die Lösungen mit vier Fortsetzungen verlieren 0,48, die LP-Lösung mit einem Wert nur 0,30 (CFR⁺: 0,44 gegen 0,47). Nicht jede Lösung mit einem Wert ist besser:
  Unter den gezogenen gibt es welche bis 0,71.
* **Störung um 10⁻¹²:** Die Richtungen bleiben in allen 5 Läufen gleich; die Zahl mit einem Wert schwankt bei 1 000 Schritten zwischen 0,11 und 0,18.
* **Faktor 10 statt 5** (wie in der Tiefenbegrenzungs-Arbeit): höchstens 0,006 bei den drei guten Ausgangsstrategien, 0,44 bei 10 Schritten.
* **Selbst erzeugte Fortsetzungen** (beste Antwort des Gegners dazunehmen, neu rechnen): Mit der Ausgangsstrategie und zwei erzeugten bleibt der Verlust bei den drei guten Ausgangsstrategien bei höchstens 0,007. Gilt unter beiden
  Regeln für nie erreichte Lagen (erste Aktion bzw. Ausgangsstrategie behalten). Bei schlechter Ausgangsstrategie hängen die Zahlen an dieser Regel und werden nicht genannt.

Ein anderer Weg ist DeepStack (Moravčík u. a., arXiv 1701.01724, S. 6): Ein gelerntes Netz schätzt die Werte am Blatt, und zu seiner Eingabe gehören die Kartenverteilungen beider Spieler. Hier nicht gebaut.

## Ehrliche Grenzen

* Ein Spiel (Leduc), eine Tiefengrenze, vier Ausgangsstrategien: Die Zahlen sagen nichts über andere Spiele.
* Die Ausgangsstrategie wird hier vorab am ganzen Spiel berechnet, was in großen Spielen nicht geht. Abgebrochen wird am Anfang des Spiels.
* Die LP-Lösung hängt am Löser; die Zahlen aus `data/tables.json` gelten für diesen Lauf. Eine andere Plattform kann eine andere der gleich guten Lösungen wählen.
* „Alle gezogenen“ Lösungen sind 200 zufällige Ecken je Sitz, nicht alle Lösungen.

## Befunde und Korrekturen gegenüber dem Plan

1. **„Mit schlechter Ausgangsstrategie schaden die Fortsetzungen“ gilt nur für die gewählten Löser.** Geplant war 0,48 gegen 0,30. Das sind die Zahlen der LP-Lösung. Unter den gleich guten Lösungen mit einem Wert gibt es
   solche bis 0,71, also schlechter als mit vier Fortsetzungen. Die Demo sagt deshalb: Mit den Lösungen von LP und CFR⁺ holen die Fortsetzungen hier nichts zurück.
2. **„Viele erste Runden sehen gleich gut aus“ gilt deutlich beim exakten Gleichgewicht.** Bei 1 000 und 100 Schritten streuen die gezogenen Lösungen kaum (0,10 bis 0,11 bzw. 0,12); dort liegt es nicht an der Wahl, sondern
   daran, dass das Optimum des abgebrochenen Spiels nicht die beste erste Runde im ganzen Spiel ist. Unter Störung um 10⁻¹² rückt der Wert bei 1 000 Schritten auf bis zu 0,18.
3. Nur ein Maß und zwei Blattmodelle (ein Wert, vier Fortsetzungen): das Maß „mit Ausgangsstrategie in Runde 2“ und die Kurve über die Zahl der Fortsetzungen entfallen.
4. Die Tabellenzahlen des Plans (LP und CFR⁺ als Löser) wurden mit dem Code der Demo neu gemessen und stimmen.

## Verifikation

* **Teil A** gegen eine Rasteraufzählung in Brüchen mit eigener Auszahlungstabelle.
* **Blattwerte** gegen eine eigene Rechnung der zweiten Setzrunde.
* **Verlust mit festgehaltener erster Runde** gegen Schranken aus CFR⁺ in dem Spiel, in dem die erste Runde als Zufall gespielt wird.
* **Rumpfwert** gegen die beste Antwort im Rumpfbaum und gegen zufällige erste Runden.
* **Randfälle:** die 45 Blätter (auch Bube gegen Bube), Faktor 1, Formate der Zahlen, fehlende Reihen.
* **Zahl → Test:** Teil A in `tests/test_claims.py` und `tests/test_oracle_tiefengrenze.py`; die Tabellen und Befunde von Teil B in `tests/test_claims.py` (gegen `data/tables.json`), Stichproben davon rechnet
  `tests/test_measurements.py` neu (CFR⁺ fast genau, LP nach Richtung und Größe); Verdikttexte in `tests/test_verdicts.py`.

## Tests

115 Tests (`pytest tests/`), auf dem Entwicklungsrechner einige Minuten.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tfg_rumpf.py` | Rumpfspiel, Fortsetzungen, Verlust, gezogene Lösungen |
| `tfg_rps.py` | Teil A in Brüchen |
| `tfg_tables.py`, `tools/make_grid.py`, `data/tables.json` | vorgerechnete Reihen mit Erzeuger-Hash |
| `tfg_evaluation.py` | Kennzahlen und Verdikte |
| `tfg_visualization.py`, `tfg_layout.py` | Skizze, Balken, fester Kopf |
| `tfg_presets.py`, `tfg_constants.py` | Presets, Permalink, Konstanten |
| `tfg_pdf_export.py` | PDF-Export |
| `tfg_games.py`, `tfg_tree.py`, `tfg_strategy.py`, `tfg_cfr.py`, `tfg_seqform.py`, `tfg_rng.py` | wörtliche Kopien aus der Wurzeldemo (`tests/test_copies.py`) |
| `tests/` | Orakel, Messungen, Aussagen, Verdikte, Oberfläche |

## Bewusst nicht umgesetzt

Spiele mit mehr als zwei Spielern, ein gelerntes Netz an den Blättern, Abbruch mitten im Spiel (mit der Nebenbedingung für die Gegnerwerte aus der Quelle), mehr als vier Fortsetzungen, andere Verzerrungsfaktoren als 5 und 10,
Fortsetzungen auch für den eigenen Spieler (so macht es Pluribus; hier wählt wie in Modicum nur der Gegner).

## Quellen

* N. Brown, T. Sandholm, B. Amos: Depth-Limited Solving for Imperfect-Information Games, 2018, arXiv 1805.08195 (ohne den Beweis im Anhang C gelesen).
* N. Brown, T. Sandholm: Superhuman AI for multiplayer poker, Science 365, 2019, Beilage S. 25 (Faktor 5, vier Fortsetzungen).
* M. Moravčík u. a.: DeepStack, arXiv 1701.01724 (Seiten 1 bis 20).
* Regeln von Leduc: Southey u. a. 2005 (S. 2), Waugh u. a. 2009 (S. 4).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Messreihen neu rechnen (nur nach Änderung an den Quelldateien des Hashes, dauert einige Minuten): `python tools/make_grid.py`.

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
