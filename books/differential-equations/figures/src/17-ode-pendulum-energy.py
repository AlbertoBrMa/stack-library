"""Capítulo 17: error relativo de la energía del péndulo desde 2 rad durante 5000 s (h = 50 ms).

RK4 es una recta que baja; de Verlet se dibuja la banda entre el mínimo y el máximo de cada
tramo de 25 s, porque oscila dos veces por periodo y la curva completa sería un borrón.
"""

from typing import Final

from figures.calc_labels import legend
from figures.ode_num_symplectic import band, energy_error, pend_rk4, pend_verlet
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

H: Final = 0.05
STEPS: Final = 100_000
BINS: Final = 200
START: Final = (2.0, 0.0)
PERCENT: Final = 100.0
OPACITY: Final = 0.45
T_END: Final = H * STEPS
PLOT: Final = Plot(70.0, 30.0, 480.0, 260.0, (0.0, T_END), (-4.0, 1.0))


def draw() -> str:
    c = Canvas(600, 360)
    PLOT.frame(c, ticks([0.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0]),
               ticks([-4.0, -3.0, -2.0, -1.0, 0.0, 1.0], unit=" %"),
               "tiempo (s)", "error relativo de la energía")
    width = T_END / BINS
    rows = band([PERCENT * e for e in energy_error(pend_verlet, START, H, STEPS)], BINS)
    top = [PLOT.px((k + 0.5) * width, hi) for k, (_, hi) in enumerate(rows)]
    bottom = [PLOT.px((k + 0.5) * width, lo) for k, (lo, _) in enumerate(rows)]
    c.polygon([*top, *reversed(bottom)], fill=BLUE, opacity=OPACITY)
    rk4 = energy_error(pend_rk4, START, H, STEPS)
    PLOT.curve(c, [(0.0, 0.0)] + [((k + 1) * H * BINS, PERCENT * rk4[(k + 1) * BINS - 1])
                                  for k in range(STEPS // BINS)], color=MUTE)
    legend(c, PLOT.left + 20, PLOT.bottom - 50,
           [("Verlet: mínimo y máximo cada 25 s", BLUE), ("RK4", MUTE)], backdrop=True)
    return c.render()
