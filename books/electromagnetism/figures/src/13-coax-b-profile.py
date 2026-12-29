"""Capítulo 13: B frente a la distancia al eje en el coaxial de referencia (Belden 8240) con 1 A."""

from figures.em_model_coax import COAX_A, COAX_B
from figures.em_model_magneto import coax_field
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE, YEL_BG
from figures.svg import Canvas

CURRENT = 1.0
MM = 1e3
UT = 1e6
STEPS = 600
DIELECTRIC = "dieléctrico: \u03bc0\u00b7I/(2\u03c0\u03c1)"
X_MAX = 2.0                 # mm
Y_MAX = 500.0               # microteslas


def band(c: Canvas, plot: Plot, x0: float, x1: float, fill: str) -> None:
    lo, hi = plot.y_range
    corners = [plot.px(x0, lo), plot.px(x1, lo), plot.px(x1, hi), plot.px(x0, hi)]
    c.polygon(corners, fill=fill, opacity=0.6)


def draw() -> str:
    c = Canvas(600, 380)
    plot = Plot(80, 40, 480, 270, (0.0, X_MAX), (0.0, Y_MAX))
    band(c, plot, 0.0, COAX_A * MM, YEL_BG)
    band(c, plot, COAX_B * MM - 0.02, COAX_B * MM + 0.02, BLUE_BG)
    plot.frame(c, ticks([0, 0.5, 1.0, 1.5, 2.0], unit="mm"),
               ticks([0, 100, 200, 300, 400, 500], unit="\N{MICRO SIGN}T"),
               "distancia al eje \N{GREEK SMALL LETTER RHO}", "|B| con 1 A")
    xs = [X_MAX * k / STEPS for k in range(STEPS + 1)]
    points = [(x, coax_field(CURRENT, x / MM, COAX_A, COAX_B) * UT) for x in xs]
    plot.curve(c, points, color=BLUE)
    plot.label(c, 0.6, 470, "sombreado: conductor interior", MUTE)
    plot.label(c, 0.55, 300, DIELECTRIC, BLUE)
    plot.label(c, 1.49, 200, "malla", MUTE)
    plot.label(c, 1.55, 40, "fuera: B = 0", MUTE)
    return c.render()
