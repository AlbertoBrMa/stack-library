"""Capítulo 25: tiempos máximos de disparo de un diferencial y las lecturas del acta."""

from figures.grid_renewables import shade
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

GUIDE = ((1.0, 200.0), (2.0, 150.0), (5.0, 40.0))     # GUÍA-BT-ANEXO 4, 2.8.b (ms)
PRODUCT_AT_IDN = 300.0                                 # UNE-EN 61008-1 con IΔn (capítulo 12)
READINGS = {                                           # acta inventada del capítulo (ms)
    "ID1": ((1, 24), (2, 16), (5, 11)),
    "ID2": ((1, 31), (2, 19), (5, 12)),
    "ID-C13": ((0.5, 20), (1, 22), (2, 15), (5, 10)),
}
COLORS = {"ID1": INK, "ID2": MUTE, "ID-C13": BLUE}
X_MAX, Y_MAX = 5.5, 350.0
HALF = 0.25                                            # medio ancho de cada marca


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(60, 34, 550, 240, (0, X_MAX), (0, Y_MAX))
    shade(c, ax, 0.0, 0.5, warm=True)
    ax.note(c, 0.25, 330.0, "no debe", color=MUTE, anchor="middle")
    ax.note(c, 0.25, 312.0, "disparar", color=MUTE, anchor="middle")
    ax.frame(c, ticks([0.5, 1, 2, 3, 4, 5], unit="· IΔn"), ticks(range(0, 351, 50), unit="ms"),
             "corriente de prueba", "tiempo de disparo")
    for x, limit in GUIDE:
        ax.curve(c, [(x - HALF, limit), (x + HALF, limit)], color=YEL)
    ax.curve(c, [(1 - HALF, PRODUCT_AT_IDN), (1 + HALF, PRODUCT_AT_IDN)], color=INK, dashed=True)
    ax.label(c, 1 + HALF, 300.0, "300 ms con IΔn (norma de producto)", INK)
    ax.label(c, 1 + HALF, 200.0, "200 ms con IΔn (guía de verificación)", YEL)
    ax.label(c, 2 + HALF, 150.0, "150 ms con 2 · IΔn", YEL)
    ax.label(c, 3.75, 75.0, "40 ms con 5 · IΔn", YEL)
    for name, points in READINGS.items():
        for x, t in points:
            px, py = ax.px(x, t)
            c.circle(px, py, 4.0, fill=COLORS[name], stroke=COLORS[name])
    ax.label(c, 0.55, 95.0, "ID-C13 dispara con 0,5 · IΔn", BLUE)
    ax.note(c, 4.7, 22.0, "lecturas del acta", color=MUTE, anchor="end")
    return c.render()
