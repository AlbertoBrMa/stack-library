"""Capítulo 8: el RLC de 20 Ω con un escalón y con el escalón partido en dos (conformador ZV)."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import RLC_W0, rlc_zetas, step, zv_shaper
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

MS: Final = 1e-3
PLOT: Final = Plot(60.0, 30.0, 560.0, 230.0, (0.0, 2.0), (0.0, 1.8))
STEPS: Final = 800


def _step(t_ms: float) -> float:
    return step(rlc_zetas()[0], RLC_W0, t_ms * MS) if t_ms >= 0 else 0.0


def draw() -> str:
    c = Canvas(660.0, 320.0)
    PLOT.frame(c, ticks((0, 0.5, 1, 1.5, 2)), ticks((0, 0.5, 1, 1.5)), "t (ms)", "v (V)")
    a1, a2, delay = zv_shaper(rlc_zetas()[0], RLC_W0)
    d = delay / MS
    PLOT.curve(c, [(0.0, 0.0), (0.0, a1), (d, a1), (d, 1.0), (2.0, 1.0)], color=YEL)
    times = spaced(0.0, 2.0, STEPS)
    PLOT.curve(c, [(t, _step(t)) for t in times], color=MUTE)
    PLOT.curve(c, [(t, a1 * _step(t) + a2 * _step(t - d)) for t in times], color=BLUE)
    rows = [("respuesta al escalón", MUTE), ("entrada conformada", YEL),
            ("respuesta conformada", BLUE)]
    legend(c, 420.0, 45.0, rows, row=18.0, backdrop=True)
    return c.render()
