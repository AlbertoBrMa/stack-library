"""Capítulo 18: los estados de una fuente de alimentación y sus transiciones semanales."""

from typing import Final

from figures.dsa import Edge, draw_graph
from figures.la_eig import self_loop
from figures.la_eig_markov_model import (
    DEGRADED_STAY,
    DEGRADED_TO_FAILED,
    HEALTHY_STAY,
    HEALTHY_TO_DEGRADED,
    HEALTHY_TO_FAILED,
    REPAIR,
)
from figures.plot_axes import decimal
from figures.style import MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 290.0
ROW: Final = 160.0
R: Final = 24.0
NODES: Final = {"S": (90.0, ROW), "D": (300.0, ROW), "A": (510.0, ROW)}
NAMES: Final = {"S": "sana", "D": "degradada", "A": "averiada"}
OVER: Final = -100.0        # S → A pasa por encima del bucle de D
UNDER: Final = -100.0       # A → S (reparación) pasa por debajo
NAME_GAP: Final = 16.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    edges = [
        Edge("S", "D", decimal(HEALTHY_TO_DEGRADED), directed=True),
        Edge("D", "A", decimal(DEGRADED_TO_FAILED), directed=True),
        Edge("S", "A", decimal(HEALTHY_TO_FAILED), directed=True, bend=OVER),
        Edge("A", "S", f"reparación {decimal(REPAIR)}", directed=True, color=YEL, dashed=True,
             bend=UNDER),
    ]
    draw_graph(c, NODES, edges, r=R)
    stays = {"S": decimal(HEALTHY_STAY), "D": decimal(DEGRADED_STAY),
             "A": f"1 ({decimal(1 - REPAIR)})"}
    for name, (x, y) in NODES.items():
        self_loop(c, (x, y), R, stays[name])
        c.text(x, y + R + NAME_GAP, NAMES[name], TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
