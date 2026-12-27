"""Capítulo 27: un filtro de Bloom de 16 bits con dos elementos y dos consultas."""

from figures.dsa import CELL_W, array_row
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

M = 16
ADDED = {"ana": (1, 6, 11), "luis": (4, 6, 14)}
QUERIES = {"pepe": (1, 9, 14), "sara": (4, 11, 14)}
X0, ROW_Y = 30, 150


def cell_x(i: float) -> float:
    return X0 + i * CELL_W + CELL_W / 2


def fan(c: Canvas, name: str, at: float, y: float, targets: tuple[int, ...], *,
        color: str, down: bool) -> None:
    c.text(at, y, name, TextStyle(mono=True, weight="600", color=color))
    start_y = y + (12 if down else -12)
    end_y = ROW_Y - 3 if down else ROW_Y + 34 + 24
    for t in targets:
        c.arrow([(at, start_y), (cell_x(t), end_y)], color=color, width=1.2)


def draw() -> str:
    c = Canvas(X0 * 2 + M * CELL_W, 330)
    on = {p for ps in ADDED.values() for p in ps}
    values = ["1" if i in on else "0" for i in range(M)]
    array_row(c, X0, ROW_Y, values, tones=dict.fromkeys(on, ACCENT), indices=False)
    for i in range(M):
        c.text(cell_x(i), ROW_Y + 34 + 11, str(i), TextStyle(size=SMALL_SIZE, color=MUTE,
                                                            mono=True))
    fan(c, "ana", cell_x(3), 40, ADDED["ana"], color=BLUE, down=True)
    fan(c, "luis", cell_x(11), 40, ADDED["luis"], color=BLUE, down=True)
    fan(c, "pepe", cell_x(4), 270, QUERIES["pepe"], color=INK, down=False)
    fan(c, "sara", cell_x(12), 270, QUERIES["sara"], color=YEL, down=False)
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(cell_x(4), 292, "bit 9 a 0: seguro que no está", note)
    c.text(cell_x(12), 292, "todos a 1: falso positivo", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(cell_x(7.5), 14, "añadidos (k = 3)", note)
    return c.render()
