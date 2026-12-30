"""Capítulo 21: varianza explicada por cada componente, con la covarianza y estandarizando."""

from typing import Final

from figures.calc_labels import legend
from figures.la_svd_pca_model import explained, pca, sensor_data
from figures.plot_axes import Plot, decimal, ticks
from figures.style import ACCENT, MUTED
from figures.svg import Canvas

PERCENT: Final = 100.0
BAR_W: Final = 26.0
SHOWN: Final = 0.5          # por debajo de este porcentaje no se escribe la cifra
TOP: Final = 112.0


def draw() -> str:
    rows = sensor_data()
    series = ((explained(pca(rows).variances), MUTED, -1),
              (explained(pca(rows, standardize=True).variances), ACCENT, 1))
    c = Canvas(560, 330)
    ax = Plot(70, 40, 440, 220, (0.5, 5.5), (0.0, TOP))
    ax.frame(c, ticks((1, 2, 3, 4, 5)), ticks((0, 25, 50, 75, 100)),
             "componente principal", "varianza explicada (%)")
    for fractions, tone, side in series:
        for k, fraction in enumerate(fractions, start=1):
            x = ax.x(k) + side * BAR_W / 2 - BAR_W / 2
            top = ax.y(PERCENT * fraction)
            c.rect(x, top, BAR_W, ax.bottom - top, tone=tone, radius=1, width=1)
            if PERCENT * fraction >= SHOWN:
                ax.note(c, k + side * 0.13, PERCENT * fraction + 4,
                        decimal(round(PERCENT * fraction, 2)), color=tone.stroke, anchor="middle")
    legend(c, 330, 70, [("con la covarianza (unidades)", MUTED.stroke),
                        ("estandarizados (correlación)", ACCENT.stroke)], backdrop=True)
    return c.render()
