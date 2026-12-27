"""Capítulo 3: ns por acceso al sumar un array en orden, al azar y encadenado (medido)."""

from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

# GCC 16 con -O2 en un Ryzen 7 7800X3D; el mejor de tres. Tamaños en KiB.
SIZES = [16, 64, 256, 1024, 4096, 16384, 65536]
IN_ORDER = [0.35, 0.35, 0.34, 0.35, 0.35, 0.35, 0.55]
RANDOM = [0.35, 0.36, 0.41, 0.65, 0.66, 0.70, 1.37]
CHAINED = [1.20, 2.60, 3.57, 6.77, 10.47, 11.98, 13.03]
X_TICKS = [(16, "16 KiB"), (64, "64 KiB"), (256, "256 KiB"), (1024, "1 MiB"),
           (4096, "4 MiB"), (16384, "16 MiB"), (65536, "64 MiB")]
Y_TICKS = [(0.2, "0,2"), (0.5, "0,5"), (1.0, "1"), (2.0, "2"), (5.0, "5"), (10.0, "10"),
           (20.0, "20")]
CACHES = [(32, "L1: 32 KiB"), (1024, "L2: 1 MiB")]


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(70, 50, 520, 280, (12, 98304), (0.2, 20), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "tamaño del array", "ns por acceso")
    for size, text in CACHES:
        ax.curve(c, [(size, 0.2), (size, 20)], color=MUTE, dashed=True, width=1.0)
        ax.label(c, size, 16, text, MUTE)
    ax.note(c, 90000, 17.5, "L3: 96 MiB →", color=MUTE, anchor="end")
    for values, color in ((IN_ORDER, INK), (RANDOM, BLUE), (CHAINED, YEL)):
        ax.curve(c, list(zip(SIZES, values, strict=True)), color=color)
        for n, t in zip(SIZES, values, strict=True):
            c.circle(*ax.px(n, t), 3.5, fill=color)
    ax.label(c, 20, 6, "encadenados", YEL)
    ax.label(c, 2500, 0.95, "al azar", BLUE)
    ax.label(c, 2500, 0.27, "en orden", INK)
    return c.render()
