"""Capítulo 17: corriente de modo diferencial y de modo común en un cable que sale de una placa."""

from figures.pcb_emc import board_outline, part
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 200
WIRE_START = 230
WIRE_END = 600
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def cable(c: Canvas, top: float) -> tuple[float, float]:
    y_sig, y_ret = top + 90, top + 110
    for y in (y_sig, y_ret):
        c.line([(WIRE_START, y), (WIRE_END, y)], color=INK, width=2)
    c.text(WIRE_END + 6, y_sig, "señal", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(WIRE_END + 6, y_ret, "retorno", TextStyle(anchor="start", size=SMALL_SIZE))
    return y_sig, y_ret


def board(c: Canvas, top: float, title: str) -> None:
    board_outline(c, 30, top + 40, 200, 120, title)
    part(c, 60, top + 80, 60, 40, "U1")
    c.line([(120, top + 90), (WIRE_START, top + 90)], color=INK, width=2)
    c.line([(120, top + 110), (WIRE_START, top + 110)], color=INK, width=2)


def differential(c: Canvas, top: float) -> None:
    board(c, top, "Modo diferencial")
    y_sig, y_ret = cable(c, top)
    for x in (300, 440):
        c.arrow([(x, y_sig - 10), (x + 70, y_sig - 10)], color=BLUE)
        c.arrow([(x + 70, y_ret + 10), (x, y_ret + 10)], color=BLUE)
    c.text(415, top + 150, "ida y vuelta iguales y opuestas: los campos se cancelan", SMALL)
    c.text(415, top + 168, "solo radia el área pequeña entre los dos hilos", SMALL)


def common(c: Canvas, top: float) -> None:
    board(c, top, "Modo común")
    y_sig, y_ret = cable(c, top)
    for x in (300, 440):
        c.arrow([(x, y_sig - 10), (x + 70, y_sig - 10)], color=YEL)
        c.arrow([(x, y_ret + 10), (x + 70, y_ret + 10)], color=YEL)
    c.path(f"M {WIRE_END - 20} {y_ret + 24} Q 420 {top + 200} {150} {top + 164}",
           stroke=YEL, width=THIN)
    c.polygon([(150, top + 164), (162, top + 162), (158, top + 172)], fill=YEL)
    c.text(400, top + 186, "vuelve por el aire (capacidad parásita con el entorno)",
           TextStyle(size=SMALL_SIZE, color=YEL))
    c.circle(WIRE_START - 18, top + 130, 10, fill="none", stroke=MUTE)
    c.text(WIRE_START - 18, top + 130, "~", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(WIRE_START - 32, top + 148, "ruido de masa", TextStyle(anchor="end", size=SMALL_SIZE,
                                                                   color=MUTE))
    c.text(415, top + 60, "los dos hilos en el mismo sentido: el cable es una antena", SMALL)


def draw() -> str:
    c = Canvas(W + 60, 2 * VIEW + 20)
    differential(c, 0)
    common(c, VIEW + 10)
    return c.render()
