"""Capítulo 22: los tres colores del DFS al encontrar el ciclo tests → migrar → tests."""

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

BLACK: Tone = Tone(INK, INK, BG)
GRAY: Tone = Tone(MUTE, MUTE, BG)
COL = [70, 220, 370, 500]
NODES = {"instalar": (COL[0], 150), "bd": (COL[0], 330), "lint": (COL[1], 50),
         "tipos": (COL[1], 150), "tests": (COL[1], 250), "migrar": (COL[1], 380),
         "imagen": (COL[2], 150), "desplegar": (COL[3], 150)}
DEPS = {"lint": ["instalar"], "tipos": ["instalar"], "tests": ["instalar", "migrar"],
        "migrar": ["bd", "tests"], "imagen": ["lint", "tipos", "tests"],
        "desplegar": ["imagen", "migrar"]}
VISITED = {("instalar", "lint"), ("lint", "imagen"), ("imagen", "desplegar"),
           ("instalar", "tipos"), ("instalar", "tests"), ("tests", "migrar")}
BACK = ("migrar", "tests")
TONES = (dict.fromkeys(["lint", "imagen", "desplegar", "tipos"], BLACK)
         | dict.fromkeys(["instalar", "tests", "migrar"], GRAY) | {"bd": PLAIN})
R = 34
STACK_X, STACK_Y = 570, 250


def draw() -> str:
    c = Canvas(680, 470)
    edges = []
    for task, previous in DEPS.items():
        for p in previous:
            edge = (p, task)
            if edge == BACK:
                edges.append(Edge(p, task, directed=True, color=YEL, width=3, bend=-24))
            elif edge == BACK[::-1]:
                edges.append(Edge(p, task, directed=True, color=BLUE, width=3, bend=-24))
            elif edge in VISITED:
                edges.append(Edge(p, task, directed=True, color=BLUE, width=3))
            else:
                edges.append(Edge(p, task, directed=True, color=MUTE))
    draw_graph(c, NODES, edges, tones=TONES, r=R)
    # La pila del camino actual, con la cima arriba.
    for i, name in enumerate(["migrar", "tests", "instalar"]):
        c.rect(STACK_X, STACK_Y + i * 32, 90, 32, tone=ACCENT if i == 0 else PLAIN, radius=0)
        c.text(STACK_X + 45, STACK_Y + i * 32 + 16, name, TextStyle(size=SMALL_SIZE, mono=True))
    c.text(STACK_X + 45, STACK_Y - 14, "pila (cima arriba)", TextStyle(size=SMALL_SIZE, color=MUTE))
    legend = [(BLACK, "negro: terminado"), (GRAY, "gris: en la pila"),
              (PLAIN, "blanco: sin visitar")]
    for i, (tone, text) in enumerate(legend):
        y = 450
        x = 40 + i * 200
        c.circle(x, y, 8, fill=tone.fill, stroke=tone.stroke)
        c.text(x + 14, y, text, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    return c.render()
