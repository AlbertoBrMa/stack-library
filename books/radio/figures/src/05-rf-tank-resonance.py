"""Capítulo 5: respuesta normalizada de un tanque LC paralelo para Q = 10 y Q = 100."""

from collections.abc import Callable
from math import sqrt

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH = 600
HEIGHT = 330
PLOT = Plot(70.0, 24.0, 500.0, 250.0, (0.8, 1.2), (0.0, 1.05))
QS = ((10.0, BLUE), (100.0, YEL))


def _curve(q: float) -> Callable[[float], float]:
    return lambda x: response(x, q)


def response(x: float, q: float) -> float:
    """|Z| / R_p del tanque paralelo, con x = f / f0."""
    return 1 / sqrt(1 + q * q * (x - 1 / x) ** 2)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(
        c,
        ticks((0.8, 0.9, 1.0, 1.1, 1.2), 1),
        ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
        "frecuencia / f₀",
        "|Z| / Rp",
    )
    PLOT.curve(c, [(1.0, 0.0), (1.0, 1.05)], color=INK, dashed=True)
    rows = []
    for q, color in QS:
        PLOT.function(c, _curve(q), color=color, steps=800)
        rows.append((f"Q = {q:g}", color))
    legend(c, 380.0, 40.0, rows, backdrop=True)
    return c.render()
