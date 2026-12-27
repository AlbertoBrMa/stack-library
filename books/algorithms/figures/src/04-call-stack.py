"""Capítulo 4: la pila de llamadas de potencia(3, 13) y lo que devuelve cada marco."""

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

FRAME_W = 190
FRAME_H = 40
LEFT = 20
TOP = 30
CODE = TextStyle(mono=True)
RETURN = TextStyle(size=SMALL_SIZE, mono=True, color=BLUE, anchor="start")
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")

# De la cima (arriba) al fondo: la llamada y lo que devuelve.
FRAMES = [
    ("potencia(3, 0)", "devuelve 1"),
    ("potencia(3, 1)", "devuelve 1 · 1 · 3 = 3"),
    ("potencia(3, 3)", "devuelve 3 · 3 · 3 = 27"),
    ("potencia(3, 6)", "devuelve 27 · 27 = 729"),
    ("potencia(3, 13)", "devuelve 729 · 729 · 3 = 1594323"),
]


def draw() -> str:
    c = Canvas(560, TOP + len(FRAMES) * FRAME_H + 40)
    c.text(LEFT, 14, "cima: la llamada más reciente", NOTE)
    for row, (call, result) in enumerate(FRAMES):
        y = TOP + row * FRAME_H
        c.rect(LEFT, y, FRAME_W, FRAME_H, tone=ACCENT if row == 0 else PLAIN, radius=0)
        c.text(LEFT + FRAME_W / 2, y + FRAME_H / 2, call, CODE)
        x = LEFT + FRAME_W + 18
        c.text(x + 30, y + FRAME_H / 2, result, RETURN)
        if row + 1 < len(FRAMES):
            # el valor baja al marco que esperaba esta llamada
            c.arrow([(x + 10, y + FRAME_H / 2 + 6), (x + 10, y + FRAME_H * 1.5 - 6)],
                    color=BLUE)
    bottom = TOP + len(FRAMES) * FRAME_H
    c.text(LEFT, bottom + 20, "fondo: la primera llamada", NOTE)
    return c.render()
