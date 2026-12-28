"""Konstanten: Regler, Presets, Beschriftungen und Farben. Die Rechenparameter (Faktor, Schritte) stehen in tfg_rumpf, die Messreihen in tfg_tables."""

BLUEPRINT_LABELS = {
    "exakt": "Exaktes Gleichgewicht (LP)",
    "cfr1000": "CFR⁺, 1 000 Schritte",
    "cfr100": "CFR⁺, 100 Schritte",
    "cfr10": "CFR⁺, 10 Schritte (schlecht)",
}
DEFAULT_BLUEPRINT = "cfr1000"

CARD_NAMES = ("Bube", "Dame", "König")
CARD_PAIRS = [(a, b) for a in range(3) for b in range(3)]            # zwei Karten je Rang: auch Bube gegen Bube gibt es
HISTORY_LABELS = {                                                   # Verlauf von Runde 1 (c schieben bzw. mitgehen, r setzen bzw. erhöhen)
    "cc": "schieben, schieben",
    "rc": "setzen, mitgehen",
    "crc": "schieben, setzen, mitgehen",
    "rrc": "setzen, erhöhen, mitgehen",
    "crrc": "schieben, setzen, erhöhen, mitgehen",
}
DEFAULT_PAIR = (0, 2)                                                # Bube gegen König
DEFAULT_HISTORY = "cc"

CONTINUATION_NAMES = ("Ausgangsstrategie", "mehr Aufgeben", "mehr Mitgehen", "mehr Erhöhen")

# Ab diesen Werten (Chips je Hand, beide Sitze zusammen) wechselt das Verdikt
RECOVERED_LIMIT = 0.01          # höchstens so viel Verlust bleibt: „die Fortsetzungen holen ihn zurück“

COLOR_ONE = "#c9803c"
COLOR_FOUR = "#2F6B65"

PRESETS = {
    "Ein Wert reicht nicht": {"bp": "cfr1000"},
    "Sogar mit exakten Werten": {"bp": "exakt"},
    "Schlechte Ausgangsstrategie": {"bp": "cfr10"},
}
PRESET_HELP = {
    "Ein Wert reicht nicht": "Gute Ausgangsstrategie (CFR⁺ mit 1 000 Schritten): ein Wert am Blatt gegen vier Fortsetzungen.",
    "Sogar mit exakten Werten": "Die Werte am Blatt kommen aus einem exakten Gleichgewicht, und trotzdem kann ein Wert die erste Runde nicht festlegen.",
    "Schlechte Ausgangsstrategie": "Ausgangsstrategie aus nur 10 Schritten: hier verlieren die Lösungen von LP und CFR⁺ mit vier Fortsetzungen mehr als mit einem Wert.",
}
