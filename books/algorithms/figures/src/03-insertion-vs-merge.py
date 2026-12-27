"""Capítulo 3: tiempos medidos de la inserción y de mergesort en Python (máquina del autor)."""

from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

# Microsegundos por ordenación: la mejor de siete tandas con timeit, CPython 3.14.
SIZES = [8, 16, 32, 64, 128, 256, 1024]
INSERTION = [0.9, 2.8, 9.9, 46.0, 169.5, 673.4, 11820.6]
MERGE = [3.0, 7.1, 16.0, 35.5, 80.0, 173.9, 862.9]
X_TICKS = [(n, str(n)) for n in SIZES]
US = "\N{MICRO SIGN}s"
Y_TICKS = [(1.0, f"1 {US}"), (10.0, f"10 {US}"), (100.0, f"100 {US}"), (1000.0, "1 ms"),
           (10000.0, "10 ms")]


def draw() -> str:
    c = Canvas(620, 380)
    ax = Plot(80, 40, 480, 270, (8, 1024), (0.5, 20000), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "elementos", "tiempo por ordenación", x_grid=True)
    for values, color in ((INSERTION, YEL), (MERGE, BLUE)):
        ax.curve(c, list(zip(SIZES, values, strict=True)), color=color)
        for n, t in zip(SIZES, values, strict=True):
            c.circle(*ax.px(n, t), 3.5, fill=color)
    ax.curve(c, [(50, 0.5), (50, 20000)], color=MUTE, dashed=True, width=1.0)
    ax.note(c, 53, 4000, "cruce: unos 50", color=MUTE)
    ax.label(c, 30, 700, "inserción, Θ(n²)", YEL)
    ax.label(c, 300, 60, "mergesort, Θ(n log n)", BLUE)
    return c.render()
