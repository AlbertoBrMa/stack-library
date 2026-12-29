"""Capítulo 28: el dipolo troceado, los triángulos de las funciones base y la corriente."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH, HEIGHT = 640, 290
SEGMENTS = 8
LEFT, RIGHT = 80, 560               # extremos del hilo
BASE_Y = 190                        # eje de las funciones (corriente nula)
WIRE_Y = 230
TRIANGLE_H = 55                     # altura de un triángulo de valor 1
CURRENT_H = 150                     # altura de la corriente en el centro
SOURCE_R = 9
HIGHLIGHT = {2: YEL, SEGMENTS // 2: BLUE}
LABEL = TextStyle(size=SMALL_SIZE, color=MUTE)


def node_x(m: int) -> float:
    return LEFT + (RIGHT - LEFT) * m / SEGMENTS


def triangle(c: Canvas, m: int, height: float, color: str, width: float) -> None:
    points = [(node_x(m - 1), BASE_Y), (node_x(m), BASE_Y - height), (node_x(m + 1), BASE_Y)]
    c.line(points, color=color, width=width)


def amplitude(m: int) -> float:
    """Corriente senoidal de muestra en el nodo m (1 en el centro, 0 en las puntas)."""
    return math.sin(math.pi * min(m, SEGMENTS - m) / SEGMENTS)


def wire(c: Canvas) -> None:
    mid = node_x(SEGMENTS // 2)
    c.line([(LEFT, WIRE_Y), (mid - SOURCE_R, WIRE_Y)], color=INK, width=3)
    c.line([(mid + SOURCE_R, WIRE_Y), (RIGHT, WIRE_Y)], color=INK, width=3)
    c.circle(mid, WIRE_Y, SOURCE_R, fill="none", stroke=INK)
    c.path(f"M {mid - 5} {WIRE_Y} q 2.5 -5 5 0 t 5 0", stroke=INK, width=THIN)
    for m in range(SEGMENTS + 1):
        c.line([(node_x(m), BASE_Y), (node_x(m), WIRE_Y + 8)], color=MUTE, width=THIN,
               dashed=True)
    c.text(LEFT, WIRE_Y + 22, "\N{MINUS SIGN}L/2", LABEL)
    c.text(RIGHT, WIRE_Y + 22, "L/2", LABEL)
    c.text(mid, WIRE_Y + 26, "generador (hueco nulo)", LABEL)
    c.arrow([(node_x(6), WIRE_Y + 18), (node_x(7), WIRE_Y + 18)], color=MUTE, width=THIN,
            start=True)
    c.text((node_x(6) + node_x(7)) / 2, WIRE_Y + 32, "Δ", LABEL)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    wire(c)
    c.line([(LEFT, BASE_Y), (RIGHT, BASE_Y)], color=MUTE, width=THIN)
    for m in range(1, SEGMENTS):
        color = HIGHLIGHT.get(m, MUTE)
        triangle(c, m, TRIANGLE_H, color, 2.0 if m in HIGHLIGHT else THIN)
    current = [(node_x(m), BASE_Y - CURRENT_H * amplitude(m)) for m in range(SEGMENTS + 1)]
    c.line(current, color=INK, width=2.0)
    for x, y in current[1:-1]:
        c.circle(x, y, 3.5, fill=INK)
    start = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.text(node_x(5) + 12, BASE_Y - CURRENT_H * amplitude(5) - 12,
           "I(z) = Σ In·Tn(z): lineal a trozos", start)
    c.text(node_x(2), BASE_Y - TRIANGLE_H - 12, "T2", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(node_x(4) + 8, BASE_Y - TRIANGLE_H + 8, "T4", TextStyle(anchor="start",
           size=SMALL_SIZE, color=BLUE))
    return c.render()
