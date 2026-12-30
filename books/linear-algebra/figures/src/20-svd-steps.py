"""Capítulo 20: la circunferencia pasa por Vᵀ, Σ y U hasta la elipse de A = [[3, 0], [4, 5]]."""

import math
from typing import Final, NamedTuple

from figures.calc_func import title
from figures.la_plane import Matrix2, Vec2, VectorPlane, apply
from figures.plot_axes import decimal
from figures.style import BLUE, YEL
from figures.svg import Canvas, Point

A: Final[Matrix2] = ((3.0, 0.0), (4.0, 5.0))
SIGMA: Final = (math.sqrt(45), math.sqrt(5))
ROOT2: Final = math.sqrt(2)
V1: Final[Vec2] = (1 / ROOT2, 1 / ROOT2)
V2: Final[Vec2] = (-1 / ROOT2, 1 / ROOT2)
VT: Final[Matrix2] = (V1, V2)
STRETCH: Final[Matrix2] = ((SIGMA[0], 0.0), (0.0, SIGMA[1]))
PANEL: Final = 320.0
SMALL: Final = (1.5, 92.0)       # alcance y escala de los planos de arriba
LARGE: Final = (7.5, 18.5)       # y de los de abajo
TITLE_DY: Final = 22.0
ABOVE: Final[Point] = (-60.0, -14.0)   # el rótulo de σ₁ no pisa el nombre del eje x
BESIDE: Final[Point] = (6.0, -10.0)


class Panel(NamedTuple):
    heading: str
    shape: Matrix2                # lo que se hace con la circunferencia
    arrows: tuple[Vec2, Vec2]
    names: tuple[str, str]
    reach: tuple[float, float]
    tick: float


def _panels() -> list[Panel]:
    s1, s2 = decimal(round(SIGMA[0], 2)), decimal(round(SIGMA[1], 2))
    i2: Matrix2 = ((1.0, 0.0), (0.0, 1.0))
    return [
        Panel("1. Circunferencia unidad", i2, (V1, V2), ("v₁", "v₂"), SMALL, 1.0),
        Panel("2. Tras Vᵀ: girada", VT, ((1.0, 0.0), (0.0, 1.0)), ("Vᵀ·v₁", "Vᵀ·v₂"), SMALL, 1.0),
        Panel("3. Tras Σ: estirada", STRETCH, ((SIGMA[0], 0.0), (0.0, SIGMA[1])),
              (f"σ₁ = {s1}", f"σ₂ = {s2}"), LARGE, 2.0),
        Panel("4. Tras U: la imagen por A", A, (apply(A, V1), apply(A, V2)),
              ("σ₁·u₁", "σ₂·u₂"), LARGE, 2.0),
    ]


def _draw_panel(c: Canvas, corner: Point, panel: Panel) -> None:
    x, y = corner
    extent, scale = panel.reach
    plane = VectorPlane(x + PANEL / 2, y + TITLE_DY + PANEL / 2, scale, extent)
    title(c, x + 10, y + 10, panel.heading)
    plane.axes(c, panel.tick)
    plane.circle_image(c, panel.shape)
    for arrow, name, color in zip(panel.arrows, panel.names, (BLUE, YEL), strict=True):
        offset = ABOVE if name.startswith("σ₁ =") else BESIDE
        plane.vector(c, arrow, color=color, label=name, offset=offset)


def draw() -> str:
    c = Canvas(2 * PANEL, 2 * (PANEL + TITLE_DY))
    for k, panel in enumerate(_panels()):
        _draw_panel(c, ((k % 2) * PANEL, (k // 2) * (PANEL + TITLE_DY)), panel)
    return c.render()
