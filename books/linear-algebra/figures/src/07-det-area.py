"""Capítulo 7: el determinante como área con signo del paralelogramo de las columnas."""

from dataclasses import dataclass

from figures.la_matrix import entry
from figures.la_plane import Matrix2, Vec2, VectorPlane, apply
from figures.style import BLUE, BLUE_BG, MUTE, YEL, YEL_BG
from figures.svg import Canvas, Point

EXTENT = 3.3
SCALE = 40
PANEL = 2 * EXTENT * SCALE
MARGIN = 20
GAP = 40
TEXT_GAP = 22
UNIT_SQUARE: tuple[Vec2, ...] = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


@dataclass(frozen=True)
class Case:
    name: str
    matrix: Matrix2
    stroke: str
    fill: str
    offsets: tuple[Point, Point]     # rótulos de las dos columnas


CASES = (
    Case("A", ((2.0, 1.0), (0.5, 1.5)), BLUE, BLUE_BG, ((4, 14), (-38, -6))),
    Case("B", ((1.0, 2.0), (1.0, 0.5)), YEL, YEL_BG, ((-40, -6), (4, 16))),
)


def _det(m: Matrix2) -> float:
    return m[0][0] * m[1][1] - m[0][1] * m[1][0]


def _matrix_text(name: str, m: Matrix2) -> str:
    (a, b), (c, d) = m
    return f"{name} = [[{entry(a)}, {entry(b)}], [{entry(c)}, {entry(d)}]]"


def _panel(c: Canvas, left: float, case: Case) -> None:
    plane = VectorPlane(left + PANEL / 2, MARGIN + PANEL / 2, SCALE, EXTENT)
    plane.axes(c)
    for p, q in zip(UNIT_SQUARE, UNIT_SQUARE[1:] + UNIT_SQUARE[:1], strict=True):
        plane.segment(c, p, q, color=MUTE)
    plane.square_image(c, case.matrix, fill=case.fill, stroke=case.stroke)
    for k, basis in enumerate(((1.0, 0.0), (0.0, 1.0))):
        plane.vector(c, apply(case.matrix, basis), color=case.stroke,
                     label=f"{case.name}·e{'₁₂'[k]}", offset=case.offsets[k])
    bottom = MARGIN + PANEL + TEXT_GAP
    c.text(left + PANEL / 2, bottom, _matrix_text(case.name, case.matrix))
    c.text(left + PANEL / 2, bottom + TEXT_GAP, f"det({case.name}) = {entry(_det(case.matrix))}")


def draw() -> str:
    c = Canvas(2 * MARGIN + 2 * PANEL + GAP + 10, MARGIN + PANEL + 3 * TEXT_GAP)
    for k, case in enumerate(CASES):
        _panel(c, MARGIN + k * (PANEL + GAP), case)
    return c.render()
