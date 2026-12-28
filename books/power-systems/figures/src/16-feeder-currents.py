"""Capítulo 16: corrientes de falta máximas y mínimas en los nudos del alimentador de referencia."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

# kA en B0…B6, calculadas en el capítulo con la IEC 60909 (y comprobadas con pandapower)
MAX_3PH = (9.65, 5.75, 3.99, 3.03, 2.44, 2.04, 1.75)
MIN_2PH = (7.14, 4.26, 2.92, 2.20, 1.76, 1.47, 1.26)
MAX_1PH = (0.476, 0.450, 0.427, 0.405, 0.386, 0.368, 0.352)
MIN_1PH = (0.431, 0.408, 0.387, 0.367, 0.349, 0.333, 0.318)


def draw() -> str:
    c = Canvas(640, 330)
    p = Plot(70, 30, 540, 230, (0, 6), (0.1, 20), y_log=True)
    x_ticks = [(float(k), f"B{k}") for k in range(7)]
    p.frame(c, x_ticks, ticks([0.1, 0.2, 0.5, 1, 2, 5, 10, 20]), "nudo del alimentador",
            "corriente de falta (kA, escala logarítmica)", x_grid=True)
    for values, color, dashed in ((MAX_3PH, BLUE, False), (MIN_2PH, BLUE, True),
                                  (MAX_1PH, YEL, False), (MIN_1PH, YEL, True)):
        pts = [(float(k), v) for k, v in enumerate(values)]
        p.curve(c, pts, color=color, dashed=dashed)
        for x, y in pts:
            c.circle(*p.px(x, y), 3, fill=color)
    p.label(c, 3.2, 4.2, "trifásica, caso máximo", BLUE)
    p.label(c, 0.15, 2.3, "fase-fase, caso mínimo", BLUE)
    p.label(c, 3.2, 0.62, "fase-tierra, máxima", YEL)
    p.label(c, 3.2, 0.25, "fase-tierra, mínima", YEL)
    return c.render()
