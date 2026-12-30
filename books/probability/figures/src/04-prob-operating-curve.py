"""Capítulo 4: curvas características de dos planes de muestreo de lotes de 200 placas."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_basic_model import hypergeometric
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
LOT: Final = 200
DEFECTIVE_MAX: Final = 40
PLANS: Final = ((27, 0, BLUE, "27 probadas, ninguna mala"),
                (50, 1, YEL, "50 probadas, una mala como mucho"))
MARKS: Final = ((4, "2 %"), (20, "10 %"))
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (0.0, DEFECTIVE_MAX), (0.0, 1.0))
LEGEND_AT: Final = (330.0, 120.0)


def accept(sample: int, allowed: int, defective: int) -> float:
    return sum(hypergeometric(LOT, defective, sample, k) for k in range(allowed + 1))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, DEFECTIVE_MAX + 1, 5)), ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
               "placas defectuosas en el lote de 200", "P(aceptar el lote)")
    for defective, text in MARKS:
        PLOT.curve(c, [(defective, 0.0), (defective, 1.0)], color=MUTE, width=1.0, dashed=True)
        PLOT.note(c, defective + 0.5, 0.96, text, color=MUTE)
    rows = []
    for sample, allowed, color, text in PLANS:
        points = [(float(d), accept(sample, allowed, d)) for d in range(DEFECTIVE_MAX + 1)]
        PLOT.curve(c, points, color=color)
        rows.append((text, color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
