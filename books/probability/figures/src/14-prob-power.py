"""Capítulo 14: potencia de la t de una muestra frente al tamaño del efecto, con n = 10, 20 y 40."""

from functools import partial
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_stat_test_model import power_approx, power_simulated
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 260, (0.0, 1.5), (0.0, 1.0))
SIZES: Final = ((10, YEL), (20, BLUE), (40, INK))
EFFECTS: Final = (0.25, 0.5, 0.75, 1.0, 1.25)
RUNS: Final = 2000
TARGET: Final = 0.8


def draw() -> str:
    c = Canvas(640, 350)
    AX.frame(c, ticks((0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5), digits=2),
             ticks((0, 0.2, 0.4, 0.6, 0.8, 1.0), digits=1), "tamaño del efecto d", "potencia")
    c.line([AX.px(0.0, TARGET), AX.px(1.5, TARGET)], color=MUTE, width=THIN, dashed=True)
    for seed, (n, color) in enumerate(SIZES):
        AX.function(c, partial(power_approx, n=n), color=color)
        points = [(d, power_simulated(d, n, RUNS, seed)) for d in EFFECTS]
        dots(AX, c, points, color=color)
    legend(c, AX.x(0.03), AX.y(0.93), [(f"n = {n}", color) for n, color in SIZES], backdrop=True)
    AX.note(c, 0.72, 0.06, "curvas: aproximación; puntos: simulación", color=MUTE)
    return c.render()
