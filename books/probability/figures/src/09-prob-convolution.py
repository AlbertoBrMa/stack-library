"""Capítulo 9: la suma de dos dados y las sumas de una, dos y tres uniformes."""

from fractions import Fraction
from typing import Final

from figures.calc_func import title
from figures.calc_labels import legend
from figures.plot_axes import Plot, Tick, spaced, ticks
from figures.prob_limit_plot import uniform_sum_pdf
from figures.prob_plot import normal_pdf, pmf
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

FACES: Final = range(1, 7)
STEPS: Final = 600
SUMMANDS: Final = ((1, MUTE), (2, BLUE), (3, YEL))
UNIFORM_VAR: Final = 1 / 12


def two_dice() -> list[tuple[int, float]]:
    sums: dict[int, Fraction] = {}
    for a in FACES:
        for b in FACES:
            sums[a + b] = sums.get(a + b, Fraction(0)) + Fraction(1, 36)
    return [(s, float(p)) for s, p in sorted(sums.items())]


def draw() -> str:
    c = Canvas(640, 600)
    top = Plot(80, 40, 520, 180, (1.0, 13.0), (0, 0.18))
    sixths: list[Tick] = [(k / 36, f"{k}/36" if k else "0") for k in range(7)]
    top.frame(c, ticks(range(2, 13)), sixths, "suma de dos dados", "")
    pmf(c, top, two_dice())
    title(c, 80, 16, "Dos dados: P(A + B = s)")
    bottom = Plot(80, 340, 520, 180, (-0.2, 3.2), (0, 1.1))
    bottom.frame(c, ticks([0, 0.5, 1, 1.5, 2, 2.5, 3], 1), ticks([0, 0.25, 0.5, 0.75, 1], 2),
                 "s", "")
    for n, color in SUMMANDS:
        edges = [(0.0, 0.0)] if n == 1 else []
        points = [(x, uniform_sum_pdf(x, n)) for x in spaced(0.0, float(n), STEPS)]
        closing = [(float(n), 0.0)] if n == 1 else []
        bottom.curve(c, edges + points + closing, color=color, width=2)
    bottom.function(c, lambda x: normal_pdf(x, 1.5, (3 * UNIFORM_VAR) ** 0.5),
                    spaced(0.0, 3.0, STEPS), dashed=True, color=INK)
    title(c, 80, 316, "Densidad de la suma de n uniformes en [0, 1]")
    legend(c, 430, 360, [("n = 1", MUTE), ("n = 2", BLUE), ("n = 3", YEL),
                         ("normal, media 1,5, varianza 1/4", INK)], backdrop=True)
    return c.render()
