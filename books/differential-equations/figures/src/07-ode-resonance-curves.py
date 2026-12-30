"""Capítulo 7: amplitud y fase de y'' + 2ζω0·y' + ω0²·y = ω0²·cos ωt frente a ω/ω0."""

import cmath
import math
from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import response
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

TOP: Final = Plot(70.0, 30.0, 540.0, 200.0, (0.0, 2.5), (0.0, 10.0))
BOTTOM: Final = Plot(70.0, 300.0, 540.0, 150.0, (0.0, 2.5), (-180.0, 0.0))
STEPS: Final = 1000
CURVES: Final = ((0.05, BLUE), (0.1, INK), (0.3, YEL), (0.707, MUTE))
R_TICKS: Final = (0, 0.5, 1, 1.5, 2, 2.5)


def _phase(zeta: float, r: float) -> float:
    return steady(math.degrees(cmath.phase(response(zeta, r))))


def draw() -> str:
    c = Canvas(660.0, 510.0)
    TOP.frame(c, ticks(R_TICKS), ticks((0, 2, 4, 6, 8, 10)), "ω/ω0", "amplitud |H|")
    BOTTOM.frame(c, ticks(R_TICKS), ticks((-180, -135, -90, -45, 0)), "ω/ω0", "fase (grados)")
    ratios = spaced(0.0, 2.5, STEPS)
    for zeta, color in CURVES:
        TOP.curve(c, [(r, steady(abs(response(zeta, r)))) for r in ratios], color=color)
        BOTTOM.curve(c, [(r, _phase(zeta, r)) for r in ratios], color=color)
    rows = [(f"ζ = {zeta:g}".replace(".", ","), color) for zeta, color in CURVES]
    legend(c, 470.0, 50.0, rows, row=20.0, backdrop=True)
    return c.render()
