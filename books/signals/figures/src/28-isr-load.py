"""Capítulo 28: la parte del ATmega que se come la interrupción del encoder según la velocidad."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_realworld import COUNTS, Trace, traces
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

F_CPU = 16e6
W_MAX = 600.0


def load(cycles: float, edges_per_rev: int) -> list[tuple[float, float]]:
    """Porcentaje del procesador frente a la velocidad del motor (rad/s)."""
    return [(w, min(100 * w / (2 * math.pi) * edges_per_rev * cycles / F_CPU, 130))
            for w in (W_MAX * k / 60 for k in range(61))]


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 30, 520, 230, (0, W_MAX), (0, 130))
    ax.frame(c, ticks(range(0, 601, 100), unit="rad/s"), ticks(range(0, 131, 25), unit="%"),
             "velocidad del motor", "procesador ocupado por el encoder")
    ax.curve(c, [(0, 100), (W_MAX, 100)], color=INK, dashed=True)
    for w, label in ((251.3, "consigna máxima"), (521.0, "12 V sin carga")):
        ax.curve(c, [(w, 0), (w, 130)], color=MUTE, dashed=True)
        ax.note(c, w - 4, 122, label, color=MUTE, anchor="end")
    traces(c, ax, [
        Trace(load(95, COUNTS), BLUE, "x4, cuenta de 32 bits: 95 ciclos", (20, 112)),
        Trace(load(74, COUNTS), YEL, "x4, cuenta de 16 bits: 74 ciclos", (20, 70)),
        Trace(load(95, COUNTS // 2), INK, "x2: la mitad de flancos", (330, 20)),
    ])
    return c.render()
