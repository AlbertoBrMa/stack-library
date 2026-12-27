"""Capítulo 22: un nudo de imports circulares y el DAG de componentes."""

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

IMPORTS = {"app": ["rutas", "config"], "rutas": ["servicios", "modelos"],
           "servicios": ["modelos", "notificar"], "modelos": ["config", "servicios"],
           "notificar": ["servicios"], "config": []}
KNOT = {"servicios", "modelos", "notificar"}
NODES = {"app": (60, 190), "rutas": (190, 80), "config": (190, 300), "servicios": (370, 100),
         "notificar": (550, 100), "modelos": (370, 290)}
R = 38
DAG_R = 30
BOX = (310, 45, 300, 300)
DAG_Y = 490
DAG = {"app": (60, DAG_Y), "rutas": (190, DAG_Y), "nudo": (340, DAG_Y), "config": (530, DAG_Y)}


def draw() -> str:
    c = Canvas(620, 540)
    x, y, w, h = BOX
    c.rect(x, y, w, h, tone=WARM, dashed=True)
    c.text(x + w - 8, y + h - 12, "componente fuertemente conexa",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    edges = []
    for a, targets in IMPORTS.items():
        for b in targets:
            both = a in KNOT and b in KNOT
            mutual = a in IMPORTS[b]
            edges.append(Edge(a, b, directed=True, color=BLUE if both else INK,
                              width=2.5 if both else 1.5, bend=14 if mutual else 0))
    draw_graph(c, NODES, edges, tones=dict.fromkeys(KNOT, ACCENT), r=R)
    c.line([(10, 380), (610, 380)], color=MUTE, dashed=True)
    c.text(10, 397, "grafo de componentes (un DAG)",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    dag_edges = [Edge("app", "rutas", directed=True), Edge("rutas", "nudo", directed=True),
                 Edge("nudo", "config", directed=True),
                 Edge("app", "config", directed=True, bend=-70)]
    draw_graph(c, DAG, dag_edges, tones={"nudo": ACCENT, "app": PLAIN}, r=DAG_R)
    return c.render()
