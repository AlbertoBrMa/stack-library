"""Capítulo 14: la red homopolar de la red de referencia."""

from figures.grid_faults import impedance
from figures.grid_model import ref_line
from figures.grid_oneline import bus, feeder, ground
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

HALF = 34.0                                   # semilongitud de cada barra
NODES: dict[str, Point] = {
    "N1": (190, 50), "N3": (420, 50), "N2": (190, 220), "N4": (420, 220), "N5": (580, 135),
}
# Línea: desplazamiento de sus extremos en la barra de origen y en la de destino.
OFFSETS: dict[str, tuple[float, float]] = {
    "L13": (HALF - 4, -HALF + 4), "L12": (10, 10), "L24": (HALF - 4, -HALF + 4),
    "L34": (10, 10), "L35": (HALF - 6, -HALF + 6), "L45": (HALF - 6, -HALF + 6),
}
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def _link(name: str) -> tuple[Point, Point, str]:
    line, (da, db) = ref_line(name), OFFSETS[name]
    (xa, ya), (xb, yb) = NODES[line.start], NODES[line.end]
    return (xa + da, ya), (xb + db, yb), name


def _shunt(c: Canvas, node: str, text: str) -> None:
    x, y = NODES[node]
    sx = x - 18
    impedance(c, (sx, y), (sx, y + 56), "")
    c.text(sx - 12, y + 28, text, TextStyle(anchor="end", size=SMALL_SIZE))
    ground(c, sx, y + 56)


def draw() -> str:
    c = Canvas(660, 300)
    for name, (x, y) in NODES.items():
        bus(c, x - HALF, x + HALF, y, name)
    for start, end, label in map(_link, OFFSETS):
        horizontal = start[1] == end[1]
        feeder(c, start, end, "" if horizontal else label)
        if horizontal:
            c.text((start[0] + end[0]) / 2, start[1] - 12, label, TextStyle(size=SMALL_SIZE))
    _shunt(c, "N1", "Z0 de T1")
    _shunt(c, "N3", "Z0 de T3")
    c.text(20, 262, "Líneas con z0 = 0,18 + j1,20 Ω/km. "
           "T1 y T3 son YNd: cada uno es su Z0 a tierra.",
           NOTE)
    c.text(20, 282, "G1 y G3 quedan detrás del triángulo de 20 kV "
           "y no forman parte de la red homopolar.",
           NOTE)
    return c.render()
