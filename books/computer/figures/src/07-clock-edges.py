"""Capítulo 7: la señal de reloj, sus flancos de subida y el periodo de un ciclo."""

from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

START = 80
PERIOD = 90
CYCLES = 4
HIGH = 20
LOW = 60
MARK_TOP = LOW + 8
MARK_BOTTOM = LOW + 30
SPAN_Y = 120


def wave() -> list[Point]:
    """Empieza abajo; sube en cada flanco y baja a mitad de periodo."""
    points: list[Point] = [(START, LOW)]
    for cycle in range(CYCLES):
        edge = START + PERIOD / 3 + cycle * PERIOD
        points += [(edge, LOW), (edge, HIGH), (edge + PERIOD / 2, HIGH), (edge + PERIOD / 2, LOW)]
    points.append((START + CYCLES * PERIOD + PERIOD / 3, LOW))
    return points


def draw() -> str:
    canvas = Canvas(520, 156)
    canvas.text(12, (HIGH + LOW) / 2, "reloj", TextStyle(anchor="start", weight="600"))
    canvas.text(START - 8, HIGH, "1", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    canvas.text(START - 8, LOW, "0", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    canvas.line(wave(), width=2)
    edges = [START + PERIOD / 3 + cycle * PERIOD for cycle in range(CYCLES)]
    for x in edges:
        canvas.arrow([(x, MARK_BOTTOM), (x, MARK_TOP)], color=BLUE)
    last = edges[-1] + 14
    label = TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start")
    canvas.text(last, (MARK_TOP + MARK_BOTTOM) / 2, "flancos de subida", label)
    canvas.arrow([(edges[0], SPAN_Y), (edges[1], SPAN_Y)], color=MUTE, start=True)
    for x in edges[:2]:
        canvas.line([(x, SPAN_Y - 8), (x, SPAN_Y + 8)], color=MUTE, width=1)
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    canvas.text(edges[0], SPAN_Y + 22, "un ciclo (periodo = 1 / frecuencia)", note)
    return canvas.render()
