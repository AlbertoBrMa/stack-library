"""Capítulo 7: flexión de las patillas del electrolítico en una placa que vibra a 1 g."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_osc_model import (
    GRAVITY_ACCEL,
    cap_glued_parameters,
    cap_parameters,
    response,
)
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

MICRO: Final = 1e6
ZETA_DIGITS: Final = 1             # cifras significativas de ζ en la leyenda
PLOT: Final = Plot(70.0, 30.0, 540.0, 240.0, (20.0, 500.0), (-0.5, 3.0))
STEPS: Final = 960


def _deflection_um(w0: float, zeta: float, f: float) -> float:
    """Amplitud de z = x - y (μm) con la base acelerando a 1 g: (a/ω0²)·|H(ω/ω0)|."""
    return steady(GRAVITY_ACCEL / (w0 * w0) * abs(response(zeta, 2 * math.pi * f / w0)) * MICRO)


def _hz(w0: float) -> int:
    return round(w0 / (2 * math.pi))


def draw() -> str:
    c = Canvas(660.0, 345.0)
    loose, glued = cap_parameters(), cap_glued_parameters()
    PLOT.frame(c, ticks((20, 100, _hz(loose[0]), 200, _hz(glued[0]), 400, 500)),
               decade_ticks(range(0, 4)), "frecuencia de la vibración (Hz)",
               "flexión de las patillas (μm, escala log)", x_grid=True)
    freqs = spaced(20.0, 500.0, STEPS)
    rows = []
    for (w0, zeta), color, state in ((loose, BLUE, "suelto"), (glued, YEL, "pegado")):
        PLOT.curve(c, [(f, exponent(_deflection_um(w0, zeta, f))) for f in freqs], color=color)
        name = f"{state}: {_hz(w0)} Hz, ζ = {decimal(steady(zeta, ZETA_DIGITS))}"
        rows.append((name, color))
    legend(c, 400.0, 50.0, rows, row=20.0, backdrop=True)
    return c.render()
