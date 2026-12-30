"""Capítulo 9: respuesta al impulso de los tres RLC de referencia, h(t)/ω0."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import RLC_W0, impulse, rlc_labels, rlc_zetas
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

MS: Final = 1e-3
PLOT: Final = Plot(60.0, 30.0, 560.0, 230.0, (0.0, 2.0), (-0.8, 1.0))
STEPS: Final = 800
COLORS: Final = (BLUE, INK, YEL)


def draw() -> str:
    c = Canvas(660.0, 320.0)
    PLOT.frame(c, ticks((0, 0.5, 1, 1.5, 2)), ticks((-0.8, -0.4, 0, 0.4, 0.8)), "t (ms)",
               "h(t) / ω0")
    zero = PLOT.y(0.0)
    c.line([(PLOT.left, zero), (PLOT.right, zero)], color=MUTE, width=THIN)
    times = spaced(0.0, 2.0, STEPS)
    for zeta, color in zip(rlc_zetas(), COLORS, strict=True):
        PLOT.curve(c, [(t, impulse(zeta, RLC_W0, t * MS) / RLC_W0) for t in times], color=color)
    legend(c, 420.0, 40.0, list(zip(rlc_labels(), COLORS, strict=True)), row=18.0, backdrop=True)
    return c.render()
