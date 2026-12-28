"""Capítulo 12: cebado del generador en derivación sobre la curva de vacío."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas


def e0(i_f: float) -> float:
    return 6.0 + 300.0 * i_f / (0.5 + i_f)


def steps(r: float) -> list[tuple[float, float]]:
    """Escalones del cebado: de la curva a la recta y de la recta a la curva."""
    pts = [(0.0, 0.0)]
    i_f = 0.0
    for _ in range(14):
        e = e0(i_f)
        pts.append((i_f, e))
        i_f = e / r
        pts.append((i_f, e))
    return pts


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 1.6), (0, 260))
    ax.frame(c, ticks([0, 0.4, 0.8, 1.2, 1.6], 1, "A"), ticks(range(0, 261, 50), unit="V"),
             "corriente de campo", "tensión en vacío a 1500 rpm")
    ax.function(c, e0, color=BLUE)
    ax.curve(c, [(0, 0), (1.17, 1.17 * 220.5)], color=YEL)
    ax.curve(c, [(0, 0), (0.64, 0.64 * 400.0)], color=MUTE)
    ax.curve(c, [(0, 0), (0.37, 0.37 * 700.0)], color=MUTE, dashed=True)
    ax.curve(c, steps(220.5), color=INK, width=1.0)
    ax.label(c, 1.18, 247, "220,5 Ω", YEL)
    ax.label(c, 0.65, 247, "400 Ω", MUTE)
    ax.label(c, 0.38, 247, "700 Ω", MUTE)
    ax.label(c, 1.25, 205, "curva de vacío", BLUE)
    ax.note(c, 0.92, 190, "199 V", color=INK)
    return c.render()
