"""Capítulo 11: la ganancia de la etapa según la hoja de datos y según el lote medido."""

import random

from figures.plot_axes import Plot, ticks
from figures.rel_design import bin_counts, histogram
from figures.style import ACCENT, INK, MUTE, MUTED, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

N = 20_000
LO, HI = 1.88, 2.13
BINS = 100
COPIES = [2.019, 2.002, 2.001, 1.997, 2.013]     # las cinco copias de muestra del capítulo
WORST = (1.896, 2.115)


def gain(r1: float, r2: float, vos: float) -> float:
    return (1 + r2 / r1) * (1 + vos)


def datasheet() -> list[float]:
    """El mismo orden de sorteos que `montecarlo` del capítulo (semilla 11)."""
    azar = random.Random(11)  # noqa: S311 (sorteos de la figura, con semilla fija)
    out = []
    for _ in range(N):
        r1, r2, _r3 = (10e3 * (1 + azar.uniform(-0.05, 0.05)) for _ in range(3))
        azar.uniform(-0.10, 0.10)
        out.append(gain(r1, r2, azar.uniform(-4.5e-3, 4.5e-3)))
    return out


def measured_lot() -> list[float]:
    """El bootstrap de `montecarlo_lote` (semilla 12) con las veinte resistencias de muestra."""
    azar_lote = random.Random(2026)  # noqa: S311 (muestras de la figura, con semilla fija)
    lot = [round(10_000 * (1 + azar_lote.gauss(0.004, 0.006))) / 10_000 - 1 for _ in range(20)]
    azar = random.Random(12)  # noqa: S311 (sorteos de la figura, con semilla fija)
    out = []
    for _ in range(N):
        r1, r2, _r3 = (10e3 * (1 + azar.choice(lot)) for _ in range(3))
        azar.uniform(-0.10, 0.10)
        out.append(gain(r1, r2, azar.uniform(-4.5e-3, 4.5e-3)))
    return out


def draw() -> str:
    c = Canvas(640, 420)
    panels = [("con las tolerancias de la hoja de datos", datasheet(), MUTED, 800),
              ("con tu lote de resistencias (bootstrap)", measured_lot(), ACCENT, 4000)]
    for k, (name, values, tone, top_count) in enumerate(panels):
        top = 40 + k * 170
        ax = Plot(80, top, 520, 120, (LO, HI), (0, top_count))
        last = k == 1
        x_ticks = ticks([1.9, 1.95, 2.0, 2.05, 2.1], digits=2) if last else []
        ax.frame(c, x_ticks, ticks([0, top_count // 2, top_count]),
                 "ganancia en continua, V(TP3)/V(TP1)" if last else "", "")
        histogram(ax, c, bin_counts(values, LO, HI, BINS), LO, HI, tone=tone, gap=0.4)
        for v in WORST:
            c.line([ax.px(v, 0), ax.px(v, top_count)], color=MUTE, dashed=True)
        for v in COPIES:
            c.circle(ax.x(v), ax.bottom - 5, 4.5, fill=YEL, stroke=INK)
        c.text(80, top - 16, name, TextStyle(anchor="start", size=SMALL_SIZE + 2, weight="600"))
    c.text(600, 408, "punto: copia medida (muestra)   discontinua: peor caso",
           TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    return c.render()
