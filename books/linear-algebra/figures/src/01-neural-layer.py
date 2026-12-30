"""Capítulo 1: una capa de red neuronal con tres entradas y dos salidas, z = W·x + b."""

from typing import Final

from figures.la_matrix import entry
from figures.linalg import dot
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, YEL, text_width
from figures.svg import Canvas, Point, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 300.0
NODE_R: Final = 22.0
INPUT_X: Final = 90.0
OUTPUT_X: Final = 380.0
INPUT_YS: Final = (60.0, 150.0, 240.0)
OUTPUT_YS: Final = (95.0, 205.0)
INPUTS: Final = (2.0, 1.0, 4.0)
WEIGHTS: Final = ((0.5, -1.0, 0.25), (2.0, 0.0, -0.5))
BIASES: Final = (0.1, -2.5)
COLORS: Final = (BLUE, YEL)
WEIGHT_AT: Final = 0.7          # fracción del camino de la entrada a la salida para el rótulo
LABEL_PAD: Final = 9.0
LABEL_H: Final = 16.0
RESULT_X: Final = OUTPUT_X + 40.0
SUBSCRIPTS: Final = ("\N{SUBSCRIPT ONE}", "\N{SUBSCRIPT TWO}", "\N{SUBSCRIPT THREE}")
SMALL: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def node(c: Canvas, at: Point, name: str, color: str) -> None:
    c.circle(at[0], at[1], NODE_R, fill=BG, stroke=color)
    c.text(at[0], at[1], name, TextStyle(color=color, italic=True))


def weight_label(c: Canvas, start: Point, end: Point, value: float, color: str) -> None:
    x = start[0] + WEIGHT_AT * (end[0] - start[0])
    y = start[1] + WEIGHT_AT * (end[1] - start[1])
    text = entry(value)
    half = text_width(text, SMALL_SIZE, mono=True) / 2 + LABEL_PAD / 2
    c.backdrop(x - half, y - LABEL_H / 2, 2 * half, LABEL_H, radius=4)
    c.text(x, y, text, TextStyle(size=SMALL_SIZE, color=color, mono=True))


def output_result(c: Canvas, i: int) -> None:
    z = dot(WEIGHTS[i], INPUTS) + BIASES[i]
    y = OUTPUT_YS[i]
    c.text(RESULT_X, y - 10, f"z{SUBSCRIPTS[i]} = {entry(round(z, 6))}",
           TextStyle(anchor="start", color=COLORS[i]))
    c.text(RESULT_X, y + 10, f"sesgo {entry(BIASES[i])}; ReLU \N{RIGHTWARDS ARROW} "
           f"{entry(max(0.0, round(z, 6)))}", SMALL)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    for i, out_y in enumerate(OUTPUT_YS):
        for in_y in INPUT_YS:
            c.line([(INPUT_X + NODE_R, in_y), (OUTPUT_X - NODE_R, out_y)], color=COLORS[i])
    for i, out_y in enumerate(OUTPUT_YS):
        for j, in_y in enumerate(INPUT_YS):
            weight_label(c, (INPUT_X, in_y), (OUTPUT_X, out_y), WEIGHTS[i][j], COLORS[i])
    for j, in_y in enumerate(INPUT_YS):
        node(c, (INPUT_X, in_y), f"x{SUBSCRIPTS[j]}", INK)
        c.text(INPUT_X - NODE_R - 8, in_y, entry(INPUTS[j]),
               TextStyle(anchor="end", color=MUTE, mono=True))
    for i, out_y in enumerate(OUTPUT_YS):
        node(c, (OUTPUT_X, out_y), f"z{SUBSCRIPTS[i]}", COLORS[i])
        output_result(c, i)
    return c.render()
