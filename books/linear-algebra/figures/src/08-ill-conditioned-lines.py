"""Capítulo 8: el mismo cambio en b mueve poco el corte de dos rectas perpendiculares y mucho el
de dos casi paralelas."""

from dataclasses import dataclass

from figures.la_plane import Vec2, VectorPlane
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

EXTENT = 2.6
SCALE = 50
PANEL = 2 * EXTENT * SCALE
MARGIN = 20
GAP = 40
TEXT_GAP = 22
SOLUTION = (1.0, 1.0)
MINUS = "\N{MINUS SIGN}"
SHARED = ((0.0, 2.0), (2.0, 0.0))            # x + y = 2, la misma en los dos casos


@dataclass(frozen=True)
class Case:
    title: str
    line: tuple[Vec2, Vec2]
    shifted: tuple[Vec2, Vec2]
    moved: Vec2
    caption: str


CASES = (
    Case(f"x {MINUS} y = 0", ((0.0, 0.0), (1.0, 1.0)), ((0.05, 0.0), (1.05, 1.0)), (1.025, 0.975),
         f"x {MINUS} y = 0,05: el corte apenas se mueve"),
    Case("x + 1,05·y = 2,05", ((1.0, 1.0), (2.05, 0.0)), ((0.0, 2.0), (2.1, 0.0)), (0.0, 2.0),
         "x + 1,05·y = 2,1: el corte salta a (0, 2)"),
)


def _panel(c: Canvas, left: float, case: Case) -> None:
    plane = VectorPlane(left + PANEL / 2, MARGIN + PANEL / 2, SCALE, EXTENT)
    plane.axes(c)
    plane.line_through(c, *SHARED, color=INK, width=1.5)
    plane.line_through(c, *case.line, color=BLUE, width=1.5)
    plane.line_through(c, *case.shifted, color=YEL, dashed=True, width=1.5)
    plane.dot(c, SOLUTION, color=BLUE)
    plane.dot(c, case.moved, color=YEL, hollow=True)
    bottom = MARGIN + PANEL + TEXT_GAP
    c.text(left + PANEL / 2, bottom, f"x + y = 2 y {case.title}")
    c.text(left + PANEL / 2, bottom + TEXT_GAP, case.caption)


def draw() -> str:
    c = Canvas(2 * MARGIN + 2 * PANEL + GAP + 10, MARGIN + PANEL + 3 * TEXT_GAP)
    for k, case in enumerate(CASES):
        _panel(c, MARGIN + k * (PANEL + GAP), case)
    return c.render()
