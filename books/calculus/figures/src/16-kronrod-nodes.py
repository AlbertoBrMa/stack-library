"""Capítulo 16: nodos y pesos de Gauss-Kronrod de 15 puntos y de Gauss de 7 en [-1, 1]."""

from figures.calc_apply_adaptive import GAUSS_WEIGHTS, KRONROD_NODES, KRONROD_WEIGHTS
from figures.calc_common import dot
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

DOT = 5.0


def symmetric(nodes: tuple[float, ...], weights: tuple[float, ...]) -> list[tuple[float, float]]:
    """Los pares (nodo, peso) en -x y +x; el centro (x = 0) solo una vez."""
    pairs = {(sign * x, w) for x, w in zip(nodes, weights, strict=True) for sign in (-1, 1)}
    return sorted(pairs)


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 40, 520, 220, (-1.05, 1.05), (0, 0.45))
    ax.frame(c, ticks([-1, -0.5, 0, 0.5, 1]), ticks([0, 0.1, 0.2, 0.3, 0.4]), "nodo", "peso")
    ax.stems(c, symmetric(KRONROD_NODES, KRONROD_WEIGHTS), color=YEL)
    gauss_nodes = KRONROD_NODES[1::2]
    for x, w in symmetric(gauss_nodes, GAUSS_WEIGHTS):
        dot(ax, c, x, w, color=BLUE, r=DOT)
    ax.label(c, -1.0, 0.41, "● Gauss, 7 puntos", BLUE)
    ax.label(c, -0.3, 0.3, "| Kronrod, 15 puntos", YEL)
    return c.render()
