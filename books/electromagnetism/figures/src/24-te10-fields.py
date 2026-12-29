"""Capítulo 24: el modo TE10 de una guía WR-90 a 10 GHz, en sección y visto desde arriba."""

import math

from figures.em_fields import Grid, contour, current_mark, draw_contour
from figures.em_model_waves import WR90_A, WR90_B, guide_beta, waveguide_cutoff
from figures.plot_axes import Plot, decimal
from figures.style import BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

F = 10e9
MM = 1e3
PX_PER_MM = 6.0
SECTION_TOP = 40.0
TOP_VIEW_TOP = 170.0
LEFT = 60.0
E_ARROWS = 11
MIN_ARROW_PX = 6.0           # más cortas, la punta se comería la flecha
H_LEVELS = (0.25, 0.55, 0.85)
MARK_COLS, MARK_MIN = 16, 0.25
LABEL = TextStyle(size=SMALL_SIZE, color=MUTE)


def section(c: Canvas) -> None:
    w, h = WR90_A * MM * PX_PER_MM, WR90_B * MM * PX_PER_MM
    c.rect(LEFT, SECTION_TOP, w, h, tone=PLAIN, radius=0)
    for k in range(1, E_ARROWS + 1):
        frac = k / (E_ARROWS + 1)
        length = h * 0.8 * math.sin(math.pi * frac)
        x, mid = LEFT + frac * w, SECTION_TOP + h / 2
        if length > MIN_ARROW_PX:
            c.arrow([(x, mid + length / 2), (x, mid - length / 2)], color=BLUE)
    c.text(LEFT + w / 2, SECTION_TOP + h + 16, "sección: 22,86 \u00d7 10,16 mm, E en azul", LABEL)


def top_view(c: Canvas, length_mm: float) -> Plot:
    w, h = length_mm * PX_PER_MM, WR90_A * MM * PX_PER_MM
    plot = Plot(LEFT, TOP_VIEW_TOP, w, h, (0, length_mm), (0, WR90_A * MM))
    c.rect(LEFT, TOP_VIEW_TOP, w, h, tone=PLAIN, radius=0)
    return plot


def draw() -> str:
    beta = guide_beta(F, waveguide_cutoff(1, 0))
    lam_g_mm = 2 * math.pi / beta * MM
    length_mm = 2 * lam_g_mm
    c = Canvas(LEFT + length_mm * PX_PER_MM + 40, TOP_VIEW_TOP + WR90_A * MM * PX_PER_MM + 60)
    section(c)
    plot = top_view(c, length_mm)
    a_mm, b_per_mm = WR90_A * MM, beta / MM

    def stream(z: float, x: float) -> float:
        return math.sin(math.pi * x / a_mm) * math.cos(b_per_mm * z)

    grid = Grid(0, length_mm, 0, a_mm, 120, 40)
    for level in H_LEVELS:
        for sign in (1, -1):
            draw_contour(c, plot, contour(stream, grid, sign * level), color=YEL)
    for i in range(MARK_COLS):
        z = (i + 0.5) * length_mm / MARK_COLS
        e = -math.sin(b_per_mm * z)
        if abs(e) > MARK_MIN:
            current_mark(c, *plot.px(z, a_mm / 2), into=e < 0, r=3 + 4 * abs(e))
    y = TOP_VIEW_TOP + a_mm * PX_PER_MM + 14
    x0, x1 = plot.x(0), plot.x(lam_g_mm)
    c.arrow([(x0 + 2, y), (x1, y)], color=INK, width=THIN, start=True)
    c.text((x0 + x1) / 2, y + 16, f"λg = {decimal(lam_g_mm, 1)} mm", LABEL)
    c.text(LEFT, TOP_VIEW_TOP - 14,
           "vista desde arriba: H en amarillo, E entra (\u00d7) o sale (·)",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
