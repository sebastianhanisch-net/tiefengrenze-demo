"""PDF-Export (fpdf2, Kernschriften): Auswahl, Kennzahlen und Verdikt. Erst nach Klick erzeugt."""

from __future__ import annotations

from fpdf import FPDF

import tfg_constants as C
import tfg_evaluation as V

_REPLACE = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "…": "...", "⁺": "+", "·": "*", "≤": "<=", "≥": ">="}


def latin(text: str) -> str:
    """Kernschriften kennen nur Latin-1 (Umlaute gehören dazu): Sonderzeichen ersetzen, Markdown-Zeichen entfernen."""
    for a, b in _REPLACE.items():
        text = text.replace(a, b)
    return text.replace("**", "").replace("`", "").encode("latin-1", "replace").decode("latin-1")


def build_pdf(s: V.Summary, verdict: tuple[str, str]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, latin("Nicht bis zum Ende rechnen: die Tiefengrenze (Leduc-Poker)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    lines = [
        f"Ausgangsstrategie: {C.BLUEPRINT_LABELS[s.name]}; Ausnutzbarkeit {V.exploit_text(s.exploit)} Chips je Hand, beide Sitze zusammen.",
        f"Verlust, der mit Runde 1 feststeht (Chips je Hand, beide Sitze zusammen): erste Runde der Ausgangsstrategie selbst {V.loss_text(s.own)}; "
        f"ein Wert am Blatt {V.loss_text(s.one)} (LP) bzw. {V.loss_text(s.one_cfr)} (CFR⁺ als Löser); vier Fortsetzungen {V.loss_text(s.four)} bzw. {V.loss_text(s.four_cfr)}.",
        verdict[1],
    ]
    for line in lines:
        pdf.multi_cell(0, 5, latin(line), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, latin("Leduc-Poker ist ein kleines Lehrspiel, keine Aussage über echtes Poker. Alle Zahlen sind eigene Rechnung; die Tests der Demo rechnen Stichproben davon nach."),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
