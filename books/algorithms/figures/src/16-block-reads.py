"""Capítulo 16: lecturas de bloque por búsqueda frente al número de claves."""

import math

from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

FANOUT = 500


def draw() -> str:
    c = Canvas(620, 340)
    p = Plot(70, 40, 520, 230, (1e3, 1e12), (0, 42), x_log=True)
    labels = {3: "mil", 6: "un millón", 9: "mil millones", 12: "un billón"}
    x_ticks = [(10.0**e, labels[e]) for e in (3, 6, 9, 12)]
    p.frame(c, x_ticks, ticks(range(0, 41, 10)), "número de claves (escala logarítmica)",
            "lecturas de bloque por búsqueda", x_grid=True)
    xs = logspace(1e3, 1e12, 60)
    p.curve(c, [(n, math.log2(n)) for n in xs], color=MUTE)
    p.curve(c, [(n, math.log2(n / FANOUT)) for n in xs], color=INK, dashed=True)
    p.curve(c, [(n, math.log(n) / math.log(FANOUT)) for n in xs], color=BLUE, width=2.5)
    p.label(c, 2e9, 36, "árbol binario: log₂ n", color=MUTE)
    p.label(c, 4e7, 22.5, "búsqueda binaria por bloques", color=INK)
    p.label(c, 3e9, 7.5, "B-tree, F = 500: log₅₀₀ n", color=BLUE)
    return c.render()
