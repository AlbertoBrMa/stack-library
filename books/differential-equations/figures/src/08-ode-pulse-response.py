"""Capítulo 8: un pulso de 1 V y 0,2 ms en el RLC de 20 Ω como resta de dos escalones."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import RLC_W0, rlc_zetas, step
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

MS: Final = 1e-3
WIDTH_MS: Final = 0.2
PLOT: Final = Plot(60.0, 30.0, 560.0, 290.0, (0.0, 1.5), (-1.8, 2.6))
STEPS: Final = 900


def _step(t_ms: float) -> float:
    return step(rlc_zetas()[0], RLC_W0, t_ms * MS) if t_ms >= 0 else 0.0


def draw() -> str:
    c = Canvas(660.0, 385.0)
    PLOT.frame(c, ticks((0, 0.25, 0.5, 0.75, 1, 1.25, 1.5)),
               ticks((-1.5, -1, -0.5, 0, 0.5, 1, 1.5)), "t (ms)", "tensión (V)")
    pulse = [(0.0, 0.0), (0.0, 1.0), (WIDTH_MS, 1.0), (WIDTH_MS, 0.0), (1.5, 0.0)]
    PLOT.curve(c, pulse, color=MUTE)
    times = spaced(0.0, 1.5, STEPS)
    PLOT.curve(c, [(t, _step(t)) for t in times], color=BLUE, dashed=True)
    PLOT.curve(c, [(t, -_step(t - WIDTH_MS)) for t in times], color=YEL, dashed=True)
    PLOT.curve(c, [(t, _step(t) - _step(t - WIDTH_MS)) for t in times], color=INK)
    rows = [("entrada: pulso de 0,2 ms", MUTE), ("escalón en 0", BLUE),
            ("menos escalón en 0,2 ms", YEL), ("salida: la suma", INK)]
    legend(c, 440.0, 40.0, rows, row=18.0, backdrop=True)
    return c.render()
