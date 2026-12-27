"""Capítulo 19: el mismo grafo dirigido como dibujo, matriz de adyacencia y CSR."""

from figures.dsa import Edge, array_row, draw_graph
from figures.dsa_graphs import cell_grid
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

EDGES = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 5)]
NODES = {"0": (40, 110), "1": (120, 50), "2": (120, 170), "3": (200, 110),
         "4": (280, 50), "5": (280, 170)}
N = 6
START = [0, 2, 3, 4, 6, 7, 7]
TARGETS = [1, 2, 3, 3, 4, 5, 5]
LABEL = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
MATRIX_X, MATRIX_Y, CELL = 390, 40, 28
ROW_Y = (300, 400)
ROW_X = 120


def draw() -> str:
    c = Canvas(620, 470)
    draw_graph(c, NODES, [Edge(str(a), str(b), directed=True) for a, b in EDGES])
    cells = [["1" if (r, k) in EDGES else "0" for k in range(N)] for r in range(N)]
    tones = dict.fromkeys(EDGES, ACCENT)
    cell_grid(c, MATRIX_X, MATRIX_Y, cells, cell=CELL, tones=tones,
              row_labels=[str(i) for i in range(N)], col_labels=[str(i) for i in range(N)])
    c.text(MATRIX_X + N * CELL / 2, MATRIX_Y + N * CELL + 18, "matriz de adyacencia",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(ROW_X - 14, ROW_Y[0] + 17, "inicio", LABEL)
    array_row(c, ROW_X, ROW_Y[0], [str(v) for v in START], tones={3: WARM, 4: WARM})
    c.text(ROW_X - 14, ROW_Y[1] + 17, "vecinos", LABEL)
    array_row(c, ROW_X, ROW_Y[1], [str(v) for v in TARGETS], tones={4: ACCENT, 5: ACCENT})
    # inicio[3] y inicio[4] señalan dónde empiezan y acaban los vecinos de 3.
    # (casilla de inicio, casilla de vecinos, desplazamiento dentro de esa casilla)
    for i, target, dx in ((3, 4, 20), (4, 6, 2)):
        x0 = ROW_X + i * 40 + 20
        x1 = ROW_X + target * 40 + dx
        c.arrow([(x0, ROW_Y[0] + 34), (x0, ROW_Y[0] + 62), (x1, ROW_Y[0] + 62),
                 (x1, ROW_Y[1] - 18)], color=BLUE)
    c.text(ROW_X + 7 * 40 + 16, ROW_Y[1] + 17, "vecinos de 3: casillas 4 y 5",
           TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start"))
    return c.render()
