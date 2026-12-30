"""Capítulo 7: operaciones del desarrollo por cofactores, de Cramer con la LU y de la LU.

El eje vertical es el exponente del número de operaciones (`la_logplot`): así la figura no
depende del último bit de la libm de la máquina.
"""

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

SIZES = range(2, 26)
OPS_PER_SECOND = 10**9
SECONDS_PER_YEAR = 365.25 * 24 * 3600
PLOT = Plot(70, 30, 500, 280, (2.0, 25.0), (0.0, 28.0))


def cofactor_ops(n: int) -> int:
    """M(1) = 0 y M(n) = n·M(n - 1) + 2n - 1, como cuenta el capítulo."""
    m = 0
    for k in range(2, n + 1):
        m = k * m + 2 * k - 1
    return m


def lu_ops(n: int) -> int:
    return (4 * n**3 - 3 * n**2 - n) // 6


def cramer_ops(n: int) -> int:
    return (n + 1) * lu_ops(n)


def draw() -> str:
    c = Canvas(640, 365)
    PLOT.frame(c, ticks(range(5, 26, 5)), decade_ticks(range(0, 29, 4)), "tamaño n", "operaciones")
    year = exponent(OPS_PER_SECOND * SECONDS_PER_YEAR)
    c.line([PLOT.px(2, year), PLOT.px(25, year)], color=MUTE)
    PLOT.note(c, 2.4, year + 1.0, "un año a 10⁹ operaciones por segundo", color=MUTE)
    for count, color in ((cofactor_ops, YEL), (cramer_ops, MUTE), (lu_ops, BLUE)):
        PLOT.curve(c, [(n, exponent(count(n))) for n in SIZES], color=color)
    legend(c, PLOT.left + 20, PLOT.top + 20,
           [("cofactores (≈ n!)", YEL), ("Cramer con la LU (≈ 2n⁴/3)", MUTE),
            ("eliminación, LU (≈ 2n³/3)", BLUE)], backdrop=True)
    return c.render()
