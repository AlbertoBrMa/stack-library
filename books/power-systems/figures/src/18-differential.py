"""Capítulo 18: característica porcentual de la diferencial, con cuatro casos."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

POINTS = (
    (0.97, 0.05, "carga, error de TI del 5 %", INK, 2.2, 0.35),
    (7.72, 4.56, "falta externa, TI saturado", MUTE, 6.2, 3.0),
    (3.0, 6.0, "falta interna y corriente de inserción", BLUE, 0.3, 7.0),
)


KNEE = 2.0   # Ir donde cambia la pendiente


def threshold(ir: float) -> float:
    return max(0.3, 0.3 * ir) if ir <= KNEE else 0.6 + 0.8 * (ir - KNEE)


def draw() -> str:
    c = Canvas(600, 400)
    ax = Plot(70, 40, 480, 280, (0, 10), (0, 10))
    xs = [k / 20 for k in range(201)]
    edge = [(x, threshold(x)) for x in xs]
    c.polygon([*(ax.px(x, y) for x, y in edge), ax.px(10, 10), ax.px(0, 10)], fill=BLUE_BG)
    ax.frame(c, ticks(range(0, 11, 2)), ticks(range(0, 11, 2)),
             "corriente de frenado Ir (veces la nominal)",
             "corriente diferencial Id (veces la nominal)")
    ax.curve(c, edge, color=BLUE, width=2.5)
    ax.label(c, 0.3, 9.2, "disparo", BLUE)
    ax.label(c, 7.5, 1.0, "bloqueo", INK)
    for ir, idiff, text, color, lx, ly in POINTS:
        c.circle(*ax.px(ir, idiff), 5, fill=color)
        ax.label(c, lx, ly, text, color)
    c.circle(*ax.px(3.0, 6.0), 9, fill="none", stroke=YEL)
    return c.render()
