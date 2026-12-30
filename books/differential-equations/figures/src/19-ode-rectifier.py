"""Capítulo 19: el rectificador de media onda con el BDF del proyecto, con y sin paso máximo.

Tres periodos de la fuente (gris discontinuo): la salida con h_max = 1 ms (azul) recarga el
condensador en cada pico; sin límite (amarillo, con un punto en cada paso aceptado), el paso se
alarga durante la descarga y en el segundo periodo salta por encima del pico.
"""

from typing import Final

from figures.calc_labels import legend
from figures.ode_num_bdf import bdf, rectifier, source
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

T_SHOW: Final = 0.06
MS: Final = 1e3
H_MAX: Final = 1e-3
DOT: Final = 2.0
PLOT: Final = Plot(70.0, 30.0, 480.0, 280.0, (0.0, T_SHOW * MS), (-14.0, 14.0))


def visible(h_max: float) -> list[tuple[float, float]]:
    run = bdf(rectifier, (0.0, T_SHOW), [0.0], rtol=1e-6, atol=1e-8, h_max=h_max)
    return [(steady(t * MS), steady(y[0])) for t, y in zip(run.ts, run.ys, strict=True)]


def draw() -> str:
    c = Canvas(600, 380)
    PLOT.frame(c, ticks([0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0]),
               ticks([-10.0, -5.0, 0.0, 5.0, 10.0]), "tiempo (ms)", "tensión (V)")
    PLOT.curve(c, [(t * MS, steady(source(t))) for t in spaced(0.0, T_SHOW, 600)],
               color=MUTE, dashed=True)
    free = visible(float("inf"))
    PLOT.curve(c, free, color=YEL)
    for t, v in free:
        c.circle(*PLOT.px(t, v), DOT, fill=YEL)
    PLOT.curve(c, visible(H_MAX), color=BLUE)
    legend(c, PLOT.left + 14, PLOT.bottom - 50,
           [("fuente", MUTE), ("salida con h_max = 1 ms", BLUE), ("salida sin límite", YEL)],
           backdrop=True)
    return c.render()
