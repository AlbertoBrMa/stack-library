"""Capítulo 4: coeficiente de simultaneidad de la ITC-BT-10 dividido por el número de viviendas."""

from figures.inst_model_supply import simultaneity
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

N_MAX = 100
MARKS = ((10, (13.0, 89.0)), (20, (23.0, 78.0)), (100, (80.0, 60.0)))


def share(n: int) -> float:
    return 100 * simultaneity(n) / n


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0.0, N_MAX), (40.0, 100.0))
    ax.frame(c, ticks(range(0, N_MAX + 1, 10)), ticks(range(40, 101, 10), unit=" %"),
             "número de viviendas n", "coeficiente / n")
    ax.curve(c, [(n, share(n)) for n in range(1, N_MAX + 1)], color=BLUE)
    c.line([ax.px(0, 50), ax.px(N_MAX, 50)], color=YEL, dashed=True)
    ax.label(c, 30, 46, "límite: 50 % (cada vivienda más suma 0,5)", YEL)
    for n, (lx, ly) in MARKS:
        c.circle(*ax.px(n, share(n)), 3, fill=BLUE)
        ax.label(c, lx, ly, f"n = {n}: {round(share(n))} %", BLUE)
    ax.label(c, 5, 97, "100 % hasta 3 viviendas")
    return c.render()
