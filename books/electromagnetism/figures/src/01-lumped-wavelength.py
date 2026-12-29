"""Capítulo 1: longitud de onda frente a frecuencia y los tamaños que dejan de ser pequeños."""

from typing import Final

from figures.em_model_constants import C0
from figures.plot_axes import Plot, logspace
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

F_RANGE: Final = (10.0, 1e10)
L_RANGE: Final = (1e-3, 1e8)
FRACTION: Final = 10               # la regla de oficio: tamaño menor que λ/10
# Tamaño, nombre (rotulado junto a su línea, en la frecuencia dada) y frecuencia del corte con λ/10.
SIZES: Final = ((0.1, "placa de 10 cm", 15.0, "≈ 300 MHz"),
                (1.0, "cable de 1 m", 15.0, "≈ 30 MHz"),
                (1e5, "línea de 100 km", 2e7, "≈ 300 Hz"))
NAME_LIFT: Final = 1.5             # el nombre va un poco por encima de su línea
NOTE_DROP: Final = 0.4             # la frecuencia, debajo y a la izquierda del punto
F_TICKS: Final = [(10.0 ** k, t) for k, t in ((1, "10 Hz"), (3, "1 kHz"), (5, "100 kHz"),
                                              (7, "10 MHz"), (9, "1 GHz"))]
L_TICKS: Final = [(10.0 ** k, t) for k, t in ((-3, "1 mm"), (-1, "10 cm"), (1, "10 m"),
                                              (3, "1 km"), (5, "100 km"), (7, "10.000 km"))]


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(100, 40, 500, 290, F_RANGE, L_RANGE, x_log=True, y_log=True)
    ax.frame(c, F_TICKS, L_TICKS, "frecuencia", "longitud de onda en el vacío", x_grid=True)
    fs = logspace(*F_RANGE, 50)
    ax.function(c, lambda f: C0 / f, fs, color=BLUE)
    ax.function(c, lambda f: C0 / f / FRACTION, fs, color=YEL)
    ax.label(c, 1.5e1, 2e7, "λ = c/f", BLUE)
    ax.label(c, 3e3, 4e2, "λ/10", YEL)
    for size, name, name_f, note in SIZES:
        ax.curve(c, [(F_RANGE[0], size), (F_RANGE[1], size)], color=MUTE, dashed=True)
        ax.label(c, name_f, size * NAME_LIFT, name, MUTE)
        corner = C0 / FRACTION / size
        c.circle(*ax.px(corner, size), 3.5, fill=YEL)
        ax.note(c, corner, size * NOTE_DROP, note, color=YEL, anchor="end")
    return c.render()
