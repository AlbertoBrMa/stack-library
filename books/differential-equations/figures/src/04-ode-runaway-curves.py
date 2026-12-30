"""Capítulo 4: calor generado y evacuado del IRLZ44N sin disipador, y su línea de fases con 6 A."""

from functools import partial
from typing import Final

from figures.calc_labels import legend
from figures.ode_first import phase_line
from figures.ode_first_model import (
    MOSFET_RTH,
    mosfet_critical_current,
    mosfet_equilibria,
    mosfet_generated,
    mosfet_heating,
)
from figures.ode_plot import trajectory
from figures.plot_axes import AXIS_TEXT, Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 430.0
RISE_SPAN: Final = (0.0, 400.0)
GRAPH: Final = Plot(70.0, 30.0, 480.0, 250.0, RISE_SPAN, (0.0, 8.0))
LINE: Final = Plot(70.0, 370.0, 480.0, 30.0, RISE_SPAN, (0.0, 1.0))
LINE_CURRENT: Final = 6.0
CURRENTS: Final = ((5.0, BLUE), (mosfet_critical_current(), INK), (7.0, YEL))
LEVEL: Final = 0.5
STEPS: Final = 200
CURVE_W: Final = 2.0
LEGEND_AT: Final = (100.0, 60.0)
TITLE_RISE: Final = 24.0
LABEL_DROP: Final = 22.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    GRAPH.frame(c, ticks(range(0, 401, 100), unit="K"), ticks(range(0, 9, 2), unit="W"),
                "subida de temperatura ΔT", "potencia")
    GRAPH.function(c, lambda d: d / MOSFET_RTH, steps=2, color=MUTE)
    rows = [("evacuado: ΔT/Rθ", MUTE)]
    for current, color in CURRENTS:
        points = sample(partial(mosfet_generated, current=current), *RISE_SPAN, STEPS)
        trajectory(c, GRAPH, points, color=color, width=CURVE_W)
        rows.append((f"generado con {decimal(current, 2)} A", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    equilibria = mosfet_equilibria(LINE_CURRENT)
    phase_line(c, LINE, partial(mosfet_heating, current=LINE_CURRENT), equilibria, LEVEL)
    x0, y0 = LINE.px(RISE_SPAN[0], LEVEL)
    c.text(x0, y0 - TITLE_RISE, f"línea de fases con {decimal(LINE_CURRENT)} A", AXIS_TEXT)
    for point in equilibria:
        x, y = LINE.px(point, LEVEL)
        c.text(x, y + LABEL_DROP, f"{decimal(point, 1)} K", AXIS_TEXT)
    return c.render()
