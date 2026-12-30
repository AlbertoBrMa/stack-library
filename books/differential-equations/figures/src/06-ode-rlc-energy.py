"""Capítulo 6: la energía del RLC de 20 Ω que se descarga desde 1 V, entre condensador y bobina."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_model_ref import RLC_C, RLC_L
from figures.ode_osc_model import RLC_W0, free_state, rlc_zetas
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

MS: Final = 1e-3
MICRO: Final = 1e6
HALF: Final = 0.5
PLOT: Final = Plot(60.0, 30.0, 560.0, 220.0, (0.0, 2.0), (0.0, 0.5))
STEPS: Final = 800
NAMES: Final = ("en el condensador, ½·C·v²", "en la bobina, ½·L·i²", "total")


def _energies(t_ms: float) -> tuple[float, float]:
    v, dv = free_state(rlc_zetas()[0], RLC_W0, 1.0, 0.0, t_ms * MS)
    i = RLC_C * dv
    return HALF * RLC_C * v * v * MICRO, HALF * RLC_L * i * i * MICRO


def draw() -> str:
    c = Canvas(660.0, 305.0)
    PLOT.frame(c, ticks((0, 0.5, 1, 1.5, 2)), ticks((0, 0.1, 0.2, 0.3, 0.4, 0.5)),
               "t (ms)", "energía (μJ)")
    rows = [(t, *_energies(t)) for t in spaced(0.0, 2.0, STEPS)]
    PLOT.curve(c, [(t, ec) for t, ec, _ in rows], color=BLUE)
    PLOT.curve(c, [(t, el) for t, _, el in rows], color=YEL)
    PLOT.curve(c, [(t, ec + el) for t, ec, el in rows], color=INK)
    legend(c, 400.0, 50.0, list(zip(NAMES, (BLUE, YEL, INK), strict=True)), row=20.0,
           backdrop=True)
    return c.render()
