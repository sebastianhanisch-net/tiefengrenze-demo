"""Abbildungen: die Spielbaum-Skizze mit dem Schnitt nach Runde 1 (Graphviz) und die zwei Balken (Plotly, Achsen gesperrt)."""

import plotly.graph_objects as go

import tfg_constants as C
from tfg_evaluation import loss_text, signed


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_bars(one: float, four: float):
    """Verlust, der mit Runde 1 feststeht: ein Wert gegen vier Fortsetzungen."""
    labels = ["ein Wert", "vier Fortsetzungen"]
    values = [max(one, 0.0), max(four, 0.0)]
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=[C.COLOR_ONE, C.COLOR_FOUR], text=[loss_text(one), loss_text(four)], textposition="outside",
                           cliponaxis=False, hovertemplate="%{x}: %{text}<extra></extra>", width=0.5))
    fig.update_yaxes(title_text="Verlust (Chips je Hand)", range=[0, max(max(values) * 1.25, 0.05)])
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10), showlegend=False, plot_bgcolor="rgba(0,0,0,0)", separators=", ")
    return lock_axes(fig)


def _head(dark: bool) -> str:
    edge = "#b0b0b0" if dark else "#555555"
    return ('digraph G {\n  rankdir=TB; bgcolor="transparent"; nodesep=0.25; ranksep=0.35;\n'
            '  node [shape=box, style="rounded,filled", fillcolor="#eef2f5", color="#8a99a6", fontcolor="#111111", fontname="Helvetica", fontsize=11];\n'
            f'  edge [color="{edge}", fontcolor="{edge}", fontname="Helvetica", fontsize=10];\n')


def tree_dot(values: list, mode: str, pair_label: str, history_label: str, dark: bool = False) -> str:
    """Skizze von oben nach unten: Karten, Runde 1, Abbruch am Blatt, ein Wert oder vier Äste, darunter die nicht gerechnete Runde 2.

    `values` sind die Werte des Blatts aus Sicht des ersten Spielers, je Fortsetzung; bei „eins“ zählt nur der erste (die Ausgangsstrategie)."""
    lines = [_head(dark),
             f'  start [label="Karten verteilt\\n{pair_label}"];\n  r1 [label="Runde 1: {history_label}"];\n',
             '  cut [label="Abbruch vor der öffentlichen Karte\\n= Blatt", fillcolor="#fff0d6", color="#c9803c"];\n  start -> r1 -> cut;\n']
    if mode == "eins":
        lines.append(f'  v [label="ein Wert: {signed(values[0])} Chips\\n(an den ersten Spieler)", fillcolor="#e3efe9", color="#2F6B65"];\n  cut -> v;\n')
        bottom = ["v"]
    else:
        lines.append('  q [shape=diamond, label="zweiter Spieler wählt\\neine Fortsetzung", fillcolor="#e3efe9", color="#2F6B65"];\n  cut -> q;\n')
        for i, (name, value) in enumerate(zip(C.CONTINUATION_NAMES, values)):
            lines.append(f'  f{i} [label="{name}\\n{signed(value)}"];\n  q -> f{i};\n')
        bottom = [f"f{i}" for i in range(len(values))]
    lines.append('  r2 [label="öffentliche Karte, Runde 2\\n(hier nicht gerechnet)", style="rounded,dashed", fontcolor="#888888", color="#888888"];\n')
    lines.append("".join(f"  {node} -> r2 [style=dashed];\n" for node in bottom))
    lines.append("}\n")
    return "".join(lines)
