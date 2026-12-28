"""Capítulo 11: reactiva máxima de un SVC (Q = Bmáx·V²) y de un STATCOM (Q = Imáx·V) de 100 Mvar."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(600, 360)
    ax = Plot(70, 40, 500, 250, (0, 1.1), (0, 120))
    ax.frame(c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1), ticks(range(0, 121, 20)),
             "tensión del nudo (p.u.)", "reactiva máxima (Mvar)")
    ax.function(c, lambda v: 100 * v, color=BLUE)
    ax.function(c, lambda v: 100 * v * v, color=YEL)
    ax.curve(c, [(0.8, 0), (0.8, 120)], color=MUTE, dashed=True)
    for v in (0.5, 0.8, 1.0):
        c.circle(*ax.px(v, 100 * v), 3.5, fill=BLUE)
        c.circle(*ax.px(v, 100 * v * v), 3.5, fill=YEL)
    ax.label(c, 0.08, 100, "STATCOM: 100·V (80 Mvar a 0,8 p.u.)", BLUE)
    ax.label(c, 0.08, 85, "SVC: 100·V² (64 Mvar a 0,8 p.u.)", YEL)
    return c.render()
