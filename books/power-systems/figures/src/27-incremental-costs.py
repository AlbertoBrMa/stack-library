"""Capítulo 27: costes incrementales de los tres generadores de ejemplo y la recta de λ."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

# (nombre, b, c, mínimo, máximo, color): los datos de ejemplo del capítulo.
UNITS = [
    ("G1", 20.0, 0.010, 100.0, 500.0, INK),
    ("G2", 22.0, 0.008, 100.0, 450.0, YEL),
    ("G3", 24.0, 0.012, 50.0, 250.0, BLUE),
]
LAMBDA_800 = 27.081
LAMBDA_1150 = 29.45
P_MAX = 520.0
DOT = 3.5


def incremental(b: float, c: float, p: float) -> float:
    return b + 2 * c * p


def draw() -> str:
    canvas = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0.0, P_MAX), (20.0, 31.0))
    ax.frame(canvas, ticks([0, 100, 200, 300, 400, 500], 0),
             ticks([20, 22, 24, 26, 28, 30], 0),
             "potencia del generador (MW)", "coste incremental (€/MWh)")
    for name, b, c, lo, hi, color in UNITS:
        ax.curve(canvas, [(lo, incremental(b, c, lo)), (hi, incremental(b, c, hi))], color=color)
        canvas.circle(*ax.px(hi, incremental(b, c, hi)), DOT, fill=color)
        ax.note(canvas, lo - 8, incremental(b, c, lo), name, color=color, anchor="end")
    ax.curve(canvas, [(0.0, LAMBDA_800), (P_MAX, LAMBDA_800)], color=BLUE, dashed=True)
    ax.curve(canvas, [(0.0, LAMBDA_1150), (P_MAX, LAMBDA_1150)], color=MUTE, dashed=True)
    for _, b, c, lo, hi, color in UNITS:
        p = min(max((LAMBDA_800 - b) / (2 * c), lo), hi)
        canvas.circle(*ax.px(p, LAMBDA_800), DOT, fill=color)
    ax.label(canvas, 290.0, 22.6, "azul: λ = 27,08 con 800 MW", BLUE)
    ax.label(canvas, 290.0, 21.2, "gris: λ = 29,45 con 1150 MW", MUTE)
    return canvas.render()
