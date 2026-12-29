"""Capítulo 10: cada tramo de una rejilla no uniforme es un condensador entre dos nodos."""

from figures.em_induction import NETWORK_PLATES, capacitor
from figures.em_laplace import node
from figures.style import BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, WARM, YEL_BG
from figures.svg import Canvas, TextStyle

XS = (60.0, 150.0, 260.0, 390.0, 470.0)       # columnas de la rejilla graduada, en px
YS = (30.0, 90.0, 160.0, 260.0, 320.0)       # filas; la interfaz pasa por la del nodo central
CI, CJ = 2, 2
INTERFACE = YS[CJ]
CHAR_PX = 0.55 * SMALL_SIZE
DIM_GAP = 26.0                               # px entre el borde de la celda y una cota


def mid(a: float, b: float) -> float:
    return (a + b) / 2


def backdrop_text(c: Canvas, x: float, y: float, text: str, style: TextStyle) -> None:
    width = len(text) * CHAR_PX + 4
    c.backdrop(x - width / 2, y - 9, width, 18, radius=3)
    c.text(x, y, text, style)


def media(c: Canvas) -> None:
    c.rect(XS[0], INTERFACE, XS[-1] - XS[0], YS[-1] - INTERFACE, tone=WARM, radius=0, width=0)
    c.line([(XS[0], INTERFACE), (XS[-1], INTERFACE)], color=INK, width=THIN)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(XS[-1] + 10, mid(YS[0], INTERFACE), "aire", small)
    c.text(XS[-1] + 10, mid(INTERFACE, YS[-1]), "FR-4", small)
    for x in XS:
        c.line([(x, YS[0]), (x, YS[-1])], color=MUTE, width=THIN, dashed=True)
    for y in YS:
        c.line([(XS[0], y), (XS[-1], y)], color=MUTE, width=THIN, dashed=True)


def cell(c: Canvas) -> tuple[float, float, float, float]:
    left, right = mid(XS[CI - 1], XS[CI]), mid(XS[CI], XS[CI + 1])
    top, bottom = mid(YS[CJ - 1], YS[CJ]), mid(YS[CJ], YS[CJ + 1])
    c.line([(left, top), (right, top), (right, bottom), (left, bottom), (left, top)],
           color=INK, width=THIN, dashed=True)
    return left, right, top, bottom


def links(c: Canvas) -> None:
    centre = (XS[CI], YS[CJ])
    for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        other = (XS[CI + di], YS[CJ + dj])
        capacitor(c, centre, other, plates=NETWORK_PLATES)
        node(c, other, fill=YEL_BG)
    node(c, centre, fill=BLUE_BG, r=6.0)


def dimensions(c: Canvas, right: float, top: float, bottom: float) -> None:
    y = YS[-1] + DIM_GAP
    c.arrow([(XS[CI], y), (XS[CI + 1], y)], width=THIN, start=True)
    c.text(mid(XS[CI], XS[CI + 1]), y + 14, "L", TextStyle(size=SMALL_SIZE))
    x = right + 12
    c.arrow([(x, top), (x, INTERFACE)], color=MUTE, width=THIN, start=True)
    c.arrow([(x, INTERFACE), (x, bottom)], color=MUTE, width=THIN, start=True)
    style = TextStyle(size=SMALL_SIZE)
    backdrop_text(c, x + 30, mid(top, INTERFACE), "A arriba", style)
    backdrop_text(c, x + 30, mid(INTERFACE, bottom), "A abajo", style)


def draw() -> str:
    c = Canvas(560, 420)
    media(c)
    left, right, top, bottom = cell(c)
    links(c)
    dimensions(c, right, top, bottom)
    c.text(left - 6, top + 10, "celda de Gauss", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(XS[0], YS[-1] + DIM_GAP + 44,
           "C del tramo = (ε aire · A arriba + ε FR-4 · A abajo) / L",
           TextStyle(anchor="start"))
    return c.render()
