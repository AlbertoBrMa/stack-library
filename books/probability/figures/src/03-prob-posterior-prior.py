"""Capítulo 3: P(defectuosa | marcada mala) frente a la proporción de defectuosas."""

from typing import Final

from figures.calc_common import decade_points, dot
from figures.calc_labels import legend
from figures.la_logplot import exponent
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
SENSITIVITY: Final = 0.95
FALSE_ALARMS: Final = ((0.03, BLUE, "falsas alarmas 3 %"), (0.003, YEL, "falsas alarmas 0,3 %"))
PRIOR_RANGE: Final = (0.001, 0.5)
PER_DECADE: Final = 60
REFERENCE: Final = 0.02
X_TICKS: Final = ((0.001, "0,1 %"), (0.01, "1 %"), (0.02, "2 %"), (0.1, "10 %"), (0.5, "50 %"))
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (exponent(PRIOR_RANGE[0]),
                                              exponent(PRIOR_RANGE[1])), (0.0, 1.0))
LEGEND_AT: Final = (380.0, 230.0)


def posterior(prior: float, false_alarm: float) -> float:
    hit = prior * SENSITIVITY
    return hit / (hit + (1 - prior) * false_alarm)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, [(exponent(x), text) for x, text in X_TICKS],
               ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
               "proporción de placas defectuosas (escala logarítmica)",
               "P(defectuosa | marcada mala)", x_grid=True)
    lo, hi = PRIOR_RANGE
    priors = [p for p in decade_points(-3, 0, PER_DECADE) if lo <= p <= hi] + [hi]
    rows = []
    for false_alarm, color, text in FALSE_ALARMS:
        PLOT.curve(c, [(exponent(p), posterior(p, false_alarm)) for p in priors], color=color)
        rows.append((text, color))
    y_ref = posterior(REFERENCE, FALSE_ALARMS[0][0])
    dot(PLOT, c, exponent(REFERENCE), y_ref, color=BLUE)
    PLOT.label(c, exponent(REFERENCE) + 0.05, y_ref - 0.07, decimal(round(y_ref, 2)),
               color=BLUE)
    PLOT.curve(c, [(PLOT.x_range[0], 0.5), (PLOT.x_range[1], 0.5)], color=MUTE, width=1.0)
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
