"""Capítulo 13: superposición de una falta trifásica (red de prefalta más red de falta)."""

from figures.grid_faults import impedance, voltage_source
from figures.grid_oneline import GEN_RADIUS, fault_mark, generator, ground
from figures.style import BLUE, MUTE, SMALL_SIZE, STROKE
from figures.svg import Canvas, TextStyle

PANEL_W, PANEL_H = 300.0, 170.0
CAPTION = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
TITLE = TextStyle(anchor="start")
SIGN = TextStyle(size=22)


def _network(c: Canvas, x: float, y: float) -> tuple[float, float]:
    """Caja de la red pasiva; devuelve sus puntos de unión izquierdo y derecho (y del centro)."""
    c.rect(x + 110, y + 60, 100, 50)
    c.text(x + 160, y + 78, "líneas y", TextStyle(size=SMALL_SIZE))
    c.text(x + 160, y + 94, "transformadores", TextStyle(size=SMALL_SIZE))
    return x + 110, x + 210


def _node(c: Canvas, x: float, y: float) -> None:
    c.line([(x, y - 18), (x, y + 18)], width=5)
    c.text(x, y - 28, "k", TextStyle(size=SMALL_SIZE))


def _prefault(c: Canvas, x: float, y: float) -> None:
    c.text(x, y + 14, "Red de prefalta (flujo de cargas)", TITLE)
    left, right = _network(c, x, y)
    mid = y + 85
    gx = x + 34
    generator(c, gx, mid - GEN_RADIUS)
    c.text(gx - GEN_RADIUS - 6, mid, "E''", TextStyle(anchor="end", size=SMALL_SIZE))
    c.line([(gx, mid + GEN_RADIUS), (gx, mid + GEN_RADIUS + 14)])
    ground(c, gx, mid + GEN_RADIUS + 14)
    impedance(c, (gx + GEN_RADIUS, mid), (left, mid), "X''d")
    _node(c, right + 40, mid)
    c.line([(right, mid), (right + 40, mid)])
    c.text(right + 50, mid, "Vk", TextStyle(anchor="start"))
    c.text(x, y + PANEL_H - 8, "sin falta: corriente de carga", CAPTION)


def _fault_net(c: Canvas, x: float, y: float) -> None:
    c.text(x, y + 14, "Red de falta (fuentes apagadas)", TITLE)
    left, right = _network(c, x, y)
    mid = y + 85
    gx = x + 50
    c.line([(gx, mid), (left, mid)])
    impedance(c, (gx, mid), (gx, mid + 50), "X''d")
    ground(c, gx, mid + 50)
    node = right + 30
    _node(c, node, mid)
    c.line([(right, mid), (node, mid), (node + 30, mid)], color=BLUE)
    bottom = voltage_source(c, node + 30, mid, "\N{MINUS SIGN}Vk")
    c.line([bottom, (bottom[0], bottom[1] + 6)], color=BLUE)
    ground(c, bottom[0], bottom[1] + 6)
    c.text(x, y + PANEL_H - 8, "única fuente: \N{MINUS SIGN}Vk en el punto de falta", CAPTION)


def _thevenin(c: Canvas, x: float, y: float) -> None:
    c.text(x, y, "La red de falta vista desde k: Ik = Vk / Zkk", TITLE)
    sx, top = x + 60, y + 30
    bottom = voltage_source(c, sx, top + 20, "Vk")
    c.line([(sx, top), (sx, top + 20)])
    c.line([bottom, (sx, bottom[1] + 8)])
    ground(c, sx, bottom[1] + 8)
    impedance(c, (sx, top), (sx + 170, top), "Zkk")
    kx = sx + 230
    c.line([(sx + 170, top), (kx, top)], color=BLUE)
    c.arrow([(sx + 178, top), (sx + 215, top)], color=BLUE)
    c.text(sx + 196, top + 14, "Ik", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.line([(kx, top), (kx, bottom[1] + 8)], color=BLUE, width=STROKE)
    fault_mark(c, kx, top + 30, "falta")
    ground(c, kx, bottom[1] + 8)


def draw() -> str:
    c = Canvas(660, 370)
    _prefault(c, 10, 10)
    c.text(325, 95, "+", SIGN)
    _fault_net(c, 345, 10)
    c.line([(10, 200), (650, 200)], color=MUTE, width=1, dashed=True)
    _thevenin(c, 10, 230)
    c.text(10, 355, "La red durante la falta es la suma de las dos de arriba.", CAPTION)
    return c.render()
