"""Capítulo 9: respuesta al impulso del RLC de 20 Ω identificada con una MLS (1 y 16 periodos)."""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.ode_osc_ident import SAMPLE_DT, identified, pulse_response
from figures.ode_osc_model import RLC_W0
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

MS: Final = 1e3
SHOWN: Final = 200
PLOT: Final = Plot(60.0, 30.0, 560.0, 230.0, (0.0, 2.0), (-0.8, 1.0))


def _scaled(values: list[float]) -> list[tuple[float, float]]:
    return [(k * SAMPLE_DT * MS, v / RLC_W0) for k, v in enumerate(values[:SHOWN])]


def draw() -> str:
    c = Canvas(660.0, 320.0)
    PLOT.frame(c, ticks((0, 0.5, 1, 1.5, 2)), ticks((-0.8, -0.4, 0, 0.4, 0.8)), "t (ms)",
               "h(t) / ω0")
    estimates = identified()
    PLOT.curve(c, _scaled(estimates[1]), color=YEL)
    dots(PLOT, c, _scaled(estimates[16])[::4], color=BLUE)
    PLOT.curve(c, _scaled([pulse_response(k) for k in range(SHOWN)]), color=INK)
    rows = [("verdadera", INK), ("estimada, 1 periodo", YEL), ("estimada, 16 periodos (●)", BLUE)]
    legend(c, 400.0, 40.0, rows, row=18.0, backdrop=True)
    return c.render()
