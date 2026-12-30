"""Capítulo 16: las concentraciones de Robertson de t = 1e-6 a 1e5, con Euler implícito y Newton.

El paso crece un 2 % en cada paso desde 1e-6; el tiempo va en escala logarítmica (en el
exponente, `la_logplot`) y y2 se multiplica por 10⁴ para que se vea al lado de las otras dos.
"""

from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_model_ref import robertson
from figures.ode_num_stiff import geometric_run, robertson_jacobian
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

FIRST_STEP: Final = 1e-6
GROWTH: Final = 1.02
T_END: Final = 1e5
Y2_SCALE: Final = 1e4
PLOT: Final = Plot(70.0, 30.0, 500.0, 260.0, (-6.0, 5.0), (0.0, 1.0))


def draw() -> str:
    c = Canvas(620, 360)
    PLOT.frame(c, decade_ticks(range(-6, 6)), ticks([0.0, 0.25, 0.5, 0.75, 1.0]),
               "tiempo t (escala logarítmica)", "concentración")
    points = [(exponent(t), y) for t, y in
              geometric_run(robertson, robertson_jacobian, (1.0, 0.0, 0.0), FIRST_STEP, GROWTH,
                            T_END)[1:]]
    series = (
        ([(x, y[0]) for x, y in points], BLUE, "y1 (A)"),
        ([(x, Y2_SCALE * y[1]) for x, y in points], YEL, "10⁴·y2 (B, muy escasa)"),
        ([(x, y[2]) for x, y in points], INK, "y3 (C)"),
    )
    for curve, color, _ in series:
        PLOT.curve(c, curve, color=color)
    legend(c, PLOT.left + 20, PLOT.top + 120, [(text, color) for _, color, text in series],
           backdrop=True)
    return c.render()
