"""Capítulo 6: el escalón de 1 V en los tres RLC de referencia, con la envolvente del de 20 Ω."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import RLC_W0, rlc_labels, rlc_zetas, step
from figures.ode_plot import steady, trajectory
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

MS: Final = 1e-3
PLOT: Final = Plot(60.0, 30.0, 560.0, 230.0, (0.0, 2.0), (0.0, 1.8))
STEPS: Final = 800
COLORS: Final = (BLUE, INK, YEL)


def draw() -> str:
    c = Canvas(660.0, 310.0)
    PLOT.frame(c, ticks((0, 0.5, 1, 1.5, 2)), ticks((0, 0.5, 1, 1.5)), "t (ms)", "v (V)")
    times = spaced(0.0, 2.0, STEPS)
    under = rlc_zetas()[0]
    envelope = [(t, 1 + steady(math.exp(-under * RLC_W0 * t * MS))) for t in times]
    trajectory(c, PLOT, envelope, color=MUTE, dashed=True)
    for zeta, color in zip(rlc_zetas(), COLORS, strict=True):
        PLOT.curve(c, [(t, step(zeta, RLC_W0, t * MS)) for t in times], color=color)
    legend(c, 420.0, 40.0, list(zip(rlc_labels(), COLORS, strict=True)), row=18.0, backdrop=True)
    PLOT.note(c, 0.62, 1.58, "envolvente 1 + e^(−σt)", color=MUTE)  # noqa: RUF001
    return c.render()
