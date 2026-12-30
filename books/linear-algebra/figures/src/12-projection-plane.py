"""Capítulo 12: la proyección de b sobre un plano C(A) de R³ y el error perpendicular."""

from typing import Final

from figures.em_vectors import Oblique, Vec3, arrow3, label3, path3
from figures.style import BLUE, BLUE_BG, INK, MUTE, THIN, YEL
from figures.svg import Canvas

A1: Final[Vec3] = (2.4, 0.0, 0.0)
A2: Final[Vec3] = (0.0, 2.6, 0.0)
B: Final[Vec3] = (1.6, 2.2, 2.3)
LOW: Final = -0.5
HIGH: Final = 1.5
MARK: Final = 0.25
ORIGIN: Final[Vec3] = (0.0, 0.0, 0.0)


def _combo(s: float, t: float) -> Vec3:
    return (s * A1[0] + t * A2[0], s * A1[1] + t * A2[1], s * A1[2] + t * A2[2])


def _right_angle(c: Canvas, proj: Oblique, p: Vec3) -> None:
    """Cuadradito en p entre la vertical (el error) y la dirección de -a₂ (dentro del plano)."""
    x, y, z = p
    corner = [(x, y - MARK, z), (x, y - MARK, z + MARK), (x, y, z + MARK)]
    path3(c, proj, corner, color=MUTE, width=THIN)


def draw() -> str:
    c = Canvas(590, 300)
    proj = Oblique((225, 190), 70)
    patch = [_combo(LOW, LOW), _combo(HIGH, LOW), _combo(HIGH, HIGH), _combo(LOW, HIGH)]
    c.polygon([proj.px(q) for q in patch], fill=BLUE_BG, stroke=BLUE)
    label3(c, proj, _combo(HIGH, HIGH), "C(A)", color=BLUE, offset=(-26, -12))
    arrow3(c, proj, ORIGIN, A1, color=BLUE)
    arrow3(c, proj, ORIGIN, A2, color=BLUE)
    label3(c, proj, A1, "a₁", color=BLUE, offset=(-10, 12))
    label3(c, proj, A2, "a₂", color=BLUE, offset=(8, 14))
    p: Vec3 = (B[0], B[1], 0.0)
    _right_angle(c, proj, p)
    arrow3(c, proj, ORIGIN, p, color=YEL)
    label3(c, proj, p, "p", color=YEL, offset=(10, 12))
    path3(c, proj, [B, p], color=INK, dashed=True)
    label3(c, proj, (B[0], B[1], B[2] / 2), "e = b \N{MINUS SIGN} p", offset=(12, 0),
           anchor="start")
    arrow3(c, proj, ORIGIN, B, color=INK)
    label3(c, proj, B, "b", offset=(0, -12))
    return c.render()
