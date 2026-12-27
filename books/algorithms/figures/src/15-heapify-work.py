"""Capítulo 15: nodos por altura y trabajo máximo al construir un montículo de 1023 nodos."""

from figures.plot_axes import Plot, ticks
from figures.style import ACCENT, WARM
from figures.svg import Canvas

HEIGHTS = range(10)
BAR = 13


def draw() -> str:
    nodes = [512 >> k for k in HEIGHTS]
    work = [k * n for k, n in zip(HEIGHTS, nodes, strict=True)]
    c = Canvas(600, 330)
    p = Plot(70, 50, 500, 210, (-0.5, 9.5), (0, 560))
    p.frame(c, ticks(HEIGHTS), ticks(range(0, 561, 100)), "altura del nodo sobre las hojas",
            "nodos (azul) y niveles bajados como mucho (amarillo)")
    for k in HEIGHTS:
        for value, dx, tone in ((nodes[k], -BAR, ACCENT), (work[k], 0, WARM)):
            if value:
                c.rect(p.x(k) + dx, p.y(value), BAR, p.y(0) - p.y(value), tone=tone, radius=0)
    p.label(c, 4.6, 450, f"total: {sum(nodes)} nodos, {sum(work)} niveles bajados")
    return c.render()
