"""Capítulo 8: disparo magnético (10·In, curva C) frente a la Icc mínima de cada circuito."""

from figures.inst_cables import Bar, margin_bars
from figures.inst_model_faults import circuit_end
from figures.inst_model_house import DESIGNED_CIRCUITS
from figures.inst_model_protection import MAGNETIC
from figures.plot_axes import decimal
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CURVE_C = MAGNETIC["C"][1]       # Im = 10·In en la curva C (GUÍA-BT-22)
TOP = 50.0


def draw() -> str:
    bars = []
    for name, circuit in DESIGNED_CIRCUITS.items():
        needed = CURVE_C * circuit.breaker
        minimum = circuit_end(name, "min")
        note = f"{decimal(round(needed))} de {decimal(round(minimum))} A"
        label = f"{name} ({decimal(circuit.section)} mm², C{decimal(circuit.breaker)})"
        bars.append(Bar(label, needed, minimum, note))
    c = Canvas(640, TOP + len(bars) * 30 + 10)
    c.text(20, 20, f"relleno: {decimal(CURVE_C)}·In, lo que necesita el magnético; "
                   "caja: Icc mínima al final",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    margin_bars(c, 20, TOP, 520, bars, label_width=170)
    return c.render()
