"""Capítulo 26: los tres términos del campo Eθ del dipolo elemental frente a kr."""

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

KR_RANGE = (0.05, 20.0)
Y_RANGE = (1e-3, 1e4)
TERMS = [(3, "cuasiestático: 1/(kr)³", MUTE), (2, "inducción: 1/(kr)²", YEL),
         (1, "radiación: 1/(kr)", BLUE)]
LEGEND_AT = (1.6, 2000.0)       # primera muestra de la leyenda, en unidades de la gráfica
LEGEND_STEP, LEGEND_SAMPLE, LEGEND_W = 22, 26, 210
X_TICKS = ticks([0.05, 0.1, 0.5, 1, 5, 10, 20])
X_NAME = "kr = 2\N{GREEK SMALL LETTER PI}r/\N{GREEK SMALL LETTER LAMDA}"


def legend(c: Canvas, p: Plot) -> None:
    """Leyenda en el hueco de arriba a la derecha, una muestra de línea por término."""
    x, y = p.px(*LEGEND_AT)
    c.backdrop(x - 8, y - 14, LEGEND_W, LEGEND_STEP * len(TERMS) + 6, radius=4)
    for k, (_, name, color) in enumerate(TERMS):
        x, y = p.px(*LEGEND_AT)
        y += k * LEGEND_STEP
        c.line([(x, y), (x + LEGEND_SAMPLE, y)], color=color)
        style = TextStyle(anchor="start", size=SMALL_SIZE, color=color)
        c.text(x + LEGEND_SAMPLE + 8, y, name, style)


def draw() -> str:
    c = Canvas(640, 380)
    p = Plot(80, 40, 520, 270, KR_RANGE, Y_RANGE, x_log=True, y_log=True)
    lo, hi = Y_RANGE
    near = [p.px(KR_RANGE[0], lo), p.px(1, lo), p.px(1, hi), p.px(KR_RANGE[0], hi)]
    c.polygon(near, fill=BLUE_BG, opacity=0.7)
    p.frame(c, X_TICKS, decades(*Y_RANGE), X_NAME, "tamaño relativo del término", x_grid=True)
    xs = logspace(*KR_RANGE, 200)
    for power, _, color in TERMS:
        p.curve(c, [(x, x**-power) for x in xs if x**-power >= lo], color=color)
    legend(c, p)
    c.line([p.px(1, lo), p.px(1, hi)], color=INK, dashed=True)
    p.note(c, 1.08, 4e-3, "r = \N{GREEK SMALL LETTER LAMDA}/2\N{GREEK SMALL LETTER PI}")
    p.note(c, 0.07, 2e-3, "campo cercano", color=MUTE)
    p.note(c, 18, 0.4, "campo lejano", color=MUTE, anchor="end")
    return c.render()
