"""Capítulo 6: Monte Carlo del LM317 centrado con dos suposiciones para la referencia."""

import random
from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.rel_design import bin_counts, histogram
from figures.style import ACCENT, INK, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

N = 20_000
LO, HI = 4.65, 5.35
BINS = 70


def lm317(vref: float, iadj: float, r1: float, r2: float) -> float:
    return vref * (1 + r2 / r1) + iadj * r2


def run(vref: Callable[[random.Random], float]) -> list[float]:
    """El mismo orden de sorteos que la función `montecarlo` del capítulo (semilla 317)."""
    azar = random.Random(317)  # noqa: S311 (sorteos de la figura, con semilla fija)
    out = []
    for _ in range(N):
        iadj = azar.uniform(0, 100e-6)
        r1 = 240 * (1 + azar.uniform(-0.01, 0.01))
        r2 = 715 * (1 + azar.uniform(-0.01, 0.01))
        out.append(lm317(vref(azar), iadj, r1, r2))
    return out


def draw() -> str:
    c = Canvas(640, 400)
    cases = [
        ("referencia normal (límites en ±3σ)",  # noqa: RUF001
         run(lambda a: a.gauss(1.25, 0.05 / 3)), ACCENT),
        ("referencia uniforme entre 1,2 y 1,3 V", run(lambda a: a.uniform(1.2, 1.3)), WARM),
    ]
    for k, (name, values, tone) in enumerate(cases):
        top = 40 + k * 170
        ax = Plot(80, top, 520, 120, (LO, HI), (0, 1200))
        last = k == 1
        x_ticks = ticks([4.7, 4.8, 4.9, 5.0, 5.1, 5.2, 5.3], digits=1, unit="V") if last else []
        ax.frame(c, x_ticks, ticks([0, 600, 1200]), "tensión de salida" if last else "", "")
        histogram(ax, c, bin_counts(values, LO, HI, BINS), LO, HI, tone=tone)
        for v in (4.75, 5.25):
            c.line([ax.px(v, 0), ax.px(v, 1200)], color=INK)
        for v in (4.704, 5.323):
            c.line([ax.px(v, 0), ax.px(v, 1200)], color=MUTE, dashed=True)
        c.text(80, top - 16, name, TextStyle(anchor="start", size=SMALL_SIZE + 2, weight="600"))
        if k == 0:
            c.line([(390, top - 16), (410, top - 16)], color=INK)
            c.text(415, top - 16, "especificación", TextStyle(anchor="start", size=SMALL_SIZE))
            c.line([(510, top - 16), (530, top - 16)], color=MUTE, dashed=True)
            c.text(535, top - 16, "peor caso",
                   TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
