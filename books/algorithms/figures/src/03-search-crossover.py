"""Capítulo 3: ns por búsqueda lineal, binaria y binaria sin saltos en C (medido)."""

from figures.plot_axes import Plot
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

# GCC 16 con -O2 en un Ryzen 7 7800X3D; un millón de consultas al azar, el mejor de cinco.
SIZES = [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]
LINEAR = [7.4, 8.6, 10.4, 13.6, 20.0, 33.1, 58.8, 110.4, 213.2, 418.4]
BINARY = [11.0, 14.2, 17.5, 20.9, 24.2, 27.3, 30.8, 34.4, 38.0, 41.1]
BRANCHLESS = [2.1, 2.6, 3.2, 3.8, 4.4, 5.0, 5.6, 6.3, 7.0, 7.7]
X_TICKS = [(n, str(n)) for n in SIZES]
Y_TICKS = [(1.0, "1"), (2.0, "2"), (5.0, "5"), (10.0, "10"), (20.0, "20"), (50.0, "50"),
           (100.0, "100"), (200.0, "200"), (500.0, "500")]


def draw() -> str:
    c = Canvas(620, 380)
    ax = Plot(70, 40, 500, 270, (8, 4096), (1, 500), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "elementos del array", "ns por búsqueda")
    for values, color in ((LINEAR, YEL), (BINARY, INK), (BRANCHLESS, BLUE)):
        ax.curve(c, list(zip(SIZES, values, strict=True)), color=color)
        for n, t in zip(SIZES, values, strict=True):
            c.circle(*ax.px(n, t), 3.5, fill=color)
    ax.label(c, 600, 160, "lineal", YEL)
    ax.label(c, 1100, 20, "binaria", INK)
    ax.label(c, 1100, 3.2, "binaria sin saltos", BLUE)
    return c.render()
