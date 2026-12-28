"""Capítulo 13: potencial de la superficie sobre el anillo de la vivienda y sobre una pica sola."""

from typing import Final

from figures.grid_renewables import shade
from figures.inst_model_earth import HOUSE_PLAN, RHO_SOIL, RING_DEPTH, ring_length
from figures.inst_model_electrodes import (
    ROD_LENGTH,
    Segment,
    ring_segments,
    rod_segments,
    surface_fraction,
)
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

X_MID: Final = 6.0                  # corte por el centro del lado de 12 m
Y_SPAN: Final = (-12.0, 20.0)       # m; la casa ocupa de 0 a 8
STEPS: Final = 64


def _profile(segments: list[Segment]) -> list[tuple[float, float]]:
    lo, hi = Y_SPAN
    ys = [lo + k * (hi - lo) / STEPS for k in range(STEPS + 1)]
    return [(y, 100 * surface_fraction(segments, RHO_SOIL, X_MID, y)) for y in ys]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, Y_SPAN, (0, 100))
    shade(c, ax, 0, HOUSE_PLAN[1])
    ax.frame(c, ticks([-12, -8, -4, 0, 4, 8, 12, 16, 20]), ticks([0, 20, 40, 60, 80, 100]),
             "distancia por el centro de la casa (m)", "potencial de la superficie (% de RA·Id)")
    ring = _profile(ring_segments())
    rod = _profile(rod_segments(X_MID, 4.0))
    ax.curve(c, ring, color=BLUE)
    ax.curve(c, rod, color=YEL, dashed=True)
    ax.label(c, 9.5, 62, f"anillo de {decimal(ring_length())} m a {decimal(RING_DEPTH)} m", BLUE)
    ax.label(c, 5.2, 88, f"una pica de {decimal(ROD_LENGTH)} m", YEL)
    ax.note(c, 4, 6, "planta de la casa", color=MUTE, anchor="middle")
    return c.render()
