"""Diagramas de estados: un óvalo por estado y una flecha (recta o curva) por transición."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import ARROW_LENGTH, INK, MUTE, PLAIN, SMALL_SIZE, STROKE, Tone, text_width
from figures.svg import Canvas, Point, TextStyle, arrow_head, num, shorten

LINE_HEIGHT = 15
LABEL_PAD = 3
INITIAL_DOT = 4


@dataclass(frozen=True)
class State:
    """Estado centrado en (`x`, `y`); `rx` y `ry` son los semiejes del óvalo."""

    name: str
    x: float
    y: float
    rx: float = 62
    ry: float = 26
    detail: str = ""
    tone: Tone = PLAIN

    @property
    def center(self) -> Point:
        return (self.x, self.y)

    def boundary(self, toward: Point) -> Point:
        """Punto del borde del óvalo en la dirección de `toward`."""
        dx, dy = toward[0] - self.x, toward[1] - self.y
        if dx == 0 and dy == 0:
            return self.center
        t = 1 / math.sqrt((dx / self.rx) ** 2 + (dy / self.ry) ** 2)
        return (self.x + dx * t, self.y + dy * t)


@dataclass(frozen=True)
class Transition:
    """Flecha de `src` a `dst`.

    `bend` separa la curva de la recta, en píxeles, hacia la izquierda según se va de `src` a
    `dst` (negativo: hacia la derecha). La etiqueta va en el punto medio de la curva, desplazada
    `label_dx`, `label_dy`; con `\\n` se parte en varias líneas.
    """

    src: str
    dst: str
    label: str = ""
    bend: float = 0
    label_dx: float = 0
    label_dy: float = 0


def control_point(start: Point, end: Point, bend: float) -> Point:
    mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy) or 1.0
    # Normal a la izquierda en coordenadas de pantalla (la y crece hacia abajo).
    return (mx + dy / length * bend, my - dx / length * bend)


def curve_midpoint(start: Point, control: Point, end: Point) -> Point:
    """Punto de la curva de Bézier cuadrática en t = 0,5."""
    return (
        0.25 * start[0] + 0.5 * control[0] + 0.25 * end[0],
        0.25 * start[1] + 0.5 * control[1] + 0.25 * end[1],
    )


def draw_state(canvas: Canvas, state: State) -> None:
    canvas.parts.append(
        f'<ellipse cx="{num(state.x)}" cy="{num(state.y)}" rx="{num(state.rx)}"'
        f' ry="{num(state.ry)}" fill="{state.tone.fill}" stroke="{state.tone.stroke}"'
        f' stroke-width="{num(STROKE)}"/>'
    )
    title = TextStyle(weight="600", color=state.tone.text)
    if state.detail:
        canvas.text(state.x, state.y - 8, state.name, title)
        canvas.text(state.x, state.y + 9, state.detail, TextStyle(size=SMALL_SIZE, color=MUTE))
    else:
        canvas.text(state.x, state.y, state.name, title)


def draw_label(canvas: Canvas, x: float, y: float, label: str) -> None:
    """Etiqueta en letra pequeña sobre un fondo del color de la página, para que tape la línea."""
    lines = label.split("\n")
    width = max(text_width(line, SMALL_SIZE) for line in lines) + 2 * LABEL_PAD
    height = len(lines) * LINE_HEIGHT + LABEL_PAD
    canvas.backdrop(x - width / 2, y - height / 2, width, height, radius=3)
    top = y - (len(lines) - 1) * LINE_HEIGHT / 2
    for i, line in enumerate(lines):
        canvas.text(x, top + i * LINE_HEIGHT, line, TextStyle(size=SMALL_SIZE, color=INK))


def draw_transition(canvas: Canvas, src: State, dst: State, item: Transition) -> None:
    control = control_point(src.center, dst.center, item.bend)
    start = src.boundary(control)
    end = dst.boundary(control)
    tail = shorten(end, control, ARROW_LENGTH - 1)
    canvas.path(
        f"M {num(start[0])} {num(start[1])} Q {num(control[0])} {num(control[1])}"
        f" {num(tail[0])} {num(tail[1])}"
    )
    canvas.polygon(arrow_head(end, control), fill=INK)
    if item.label:
        mx, my = curve_midpoint(start, control, end)
        draw_label(canvas, mx + item.label_dx, my + item.label_dy, item.label)


def state_diagram(
    width: float, height: float, states: Sequence[State], transitions: Sequence[Transition],
    *, initial: str = "", initial_from: Point = (0, 0), notes: Sequence[tuple[Point, str]] = (),
) -> str:
    """Diagrama completo; `initial` marca el estado de arranque con una flecha que sale de
    `initial_from`; `notes` son textos sueltos en gris, alineados a la izquierda."""
    by_name = {state.name: state for state in states}
    missing = {name for t in transitions for name in (t.src, t.dst)} - by_name.keys()
    if initial:
        missing |= {initial} - by_name.keys()
    if missing:
        msg = f"transiciones hacia estados que no existen: {', '.join(sorted(missing))}"
        raise ValueError(msg)
    loops = sorted({t.src for t in transitions if t.src == t.dst})
    if loops:
        msg = f"las transiciones de un estado a sí mismo no se saben dibujar: {', '.join(loops)}"
        raise ValueError(msg)
    canvas = Canvas(width, height)
    for item in transitions:
        draw_transition(canvas, by_name[item.src], by_name[item.dst], item)
    if initial:
        target = by_name[initial]
        canvas.circle(initial_from[0], initial_from[1], INITIAL_DOT, fill=INK)
        canvas.arrow([initial_from, target.boundary(initial_from)])
    for state in states:
        draw_state(canvas, state)
    note_style = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    for (x, y), text in notes:
        canvas.text(x, y, text, note_style)
    return canvas.render()

