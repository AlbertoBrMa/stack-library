"""Capítulo 17: sumas parciales de dos series geométricas, de razón 0,5 y -0,8."""

from typing import Final

from figures.calc_common import dots
from figures.calc_series import partial_sums
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TERMS: Final = 21
RATIOS: Final = ((0.5, BLUE), (-0.8, YEL))


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 40, 530, 250, (0.0, 20.0), (0.0, 2.2))
    ax.frame(c, ticks(range(0, 21, 5)), ticks((0.0, 0.5, 1.0, 1.5, 2.0)),
             "N (último exponente sumado)", "suma parcial")
    for ratio, color in RATIOS:
        limit = 1 / (1 - ratio)
        ax.curve(c, [(0.0, limit), (20.0, limit)], color=color, dashed=True, width=1.0)
        sums = partial_sums(ratio**n for n in range(TERMS))
        dots(ax, c, list(enumerate(sums)), color=color, joined=True)
    ax.label(c, 8.0, 1.85, "r = 0,5: se acerca a 2 por debajo", BLUE)
    ax.label(c, 6.0, 1.08, "r = \N{MINUS SIGN}0,8: salta alrededor de 1/1,8 ≈ 0,556", YEL)
    ax.note(c, 19.6, 0.42, "la suma, discontinua", color=MUTE, anchor="end")
    return c.render()
