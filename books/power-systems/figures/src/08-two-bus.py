"""Capítulo 8: la red de dos nudos (referencia, línea y carga) con sus datos."""

from figures.grid_lines import series
from figures.grid_model import REF_LOADS, S_BASE_MVA, line_pu, ref_line
from figures.grid_oneline import TERMINAL_RADIUS, load, terminal
from figures.plot_axes import decimal
from figures.style import ACCENT, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)
X1, X2 = 80.0, 440.0
LINE = ref_line("L12")
LOAD = next(ld for ld in REF_LOADS if ld.bus == LINE.end)


def _impedance() -> str:
    z = line_pu(LINE.km)[0]
    return f"{decimal(z.real, 5)} + j{decimal(z.imag, 5)} p.u. ({LINE.name} sin capacidad)"


def _load() -> str:
    p, q = LOAD.p_mw / S_BASE_MVA, LOAD.q_mvar / S_BASE_MVA
    return f"{decimal(p, 1)} + j{decimal(q, 1)} p.u. ({LOAD.name})"


def draw() -> str:
    c = Canvas(620, 130)
    y = 60.0
    terminal(c, X1, y, "1: V1 = 1∠0 (referencia)")
    terminal(c, X2, y, "2: V2 = ? (PQ)")
    series(c, X1 + TERMINAL_RADIUS, X2 - TERMINAL_RADIUS, y, "Z = R + jX", tone=ACCENT)
    c.text((X1 + X2) / 2, y + 30, _impedance(), NOTE)
    load(c, X2, y + TERMINAL_RADIUS, "S = P + jQ")
    side = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(X2 + 8, y + 40, _load(), side)
    return c.render()
