"""Capítulo 18: el TVS de un USB-C mal y bien colocado, con el recorrido de la descarga."""

from figures.pcb_emc import board_outline, copper, part
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 210
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def via(c: Canvas, x: float, y: float) -> None:
    c.circle(x, y, 5, fill="none", stroke=MUTE)
    c.circle(x, y, 2, fill=MUTE)


def connector(c: Canvas, top: float) -> None:
    part(c, 40, top + 70, 50, 70, "J1")
    c.text(65, top + 172, "USB-C", SMALL)


def bad(c: Canvas, top: float) -> None:
    board_outline(c, 30, top + 40, W - 60, 150, "Mal: el TVS junto al chip y su masa por una pista")
    connector(c, top)
    part(c, 380, top + 80, 90, 60, "U3 CH340C")
    part(c, 320, top + 95, 36, 30, "U2")
    for y in (top + 95, top + 115):
        copper(c, [(90, y), (380, y)])
    copper(c, [(338, top + 125), (338, top + 160), (430, top + 160), (430, top + 140)], color=MUTE)
    c.text(384, top + 176, "masa del TVS: 22 mm de pista hasta el chip", SMALL)
    c.arrow([(70, top + 60), (200, top + 60), (395, top + 60), (395, top + 80)], color=BLUE)
    c.text(230, top + 50, "la descarga cruza la placa y el chip", TextStyle(size=SMALL_SIZE,
                                                                         color=BLUE))


def good(c: Canvas, top: float) -> None:
    title = "Bien: el TVS pegado al conector y su masa al plano"
    board_outline(c, 30, top + 40, W - 60, 150, title)
    connector(c, top)
    part(c, 110, top + 92, 36, 36, "U2")
    part(c, 380, top + 80, 90, 60, "U3 CH340C")
    for y in (top + 100, top + 120):
        copper(c, [(90, y), (380, y)])
    for x in (120, 136):
        via(c, x, top + 145)
    for x, y in ((52, top + 62), (78, top + 62), (52, top + 150), (78, top + 150)):
        via(c, x, y)
    c.arrow([(65, top + 82), (128, top + 82), (128, top + 138)], color=BLUE)
    c.text(150, top + 176, "la descarga baja por el TVS y sus vías al plano",
           TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    c.line([(160, top + 74), (370, top + 74)], color=MUTE, width=THIN, dashed=True)
    c.text(265, top + 62, "20 mm de pista hasta el chip: ahora ayudan", SMALL)
    c.text(330, top + 144, "malla de J1: cuatro vías al plano", LEFT)
    c.text(330, top + 160, "las líneas pasan por debajo de U2, sin ramales", LEFT)


def draw() -> str:
    c = Canvas(W, 2 * VIEW)
    bad(c, 0)
    good(c, VIEW)
    return c.render()
