"""Capítulo 17: las bobinas de la transferencia inalámbrica en corte, con el campo de la emisora."""

from typing import Final

from figures.em_fields import current_mark
from figures.em_induction import label
from figures.em_magneto import axis, draw_lines
from figures.em_model_induction import WPT_COIL
from figures.em_model_magneto import loop_field
from figures.plot_axes import Plot
from figures.style import BG, BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

MM: Final = 1e-3
GAP: Final = 20 * MM                     # entre centros de las espiras enfrentadas
TUBE_LEN: Final = 40 * MM
TUBE_MARGIN: Final = 2 * MM              # el bobinado empieza a 2 mm del borde del tubo
TUBE_R: Final = 37.5 * MM
SPAN_Z: Final = (-35 * MM, 90 * MM)
SPAN_R: Final = (-62 * MM, 62 * MM)
SEEDS_R: Final = (6, 14, 22, 29, 34)     # mm, semillas en el plano medio de la emisora
STEP: Final = 0.4 * MM
STEPS: Final = 2500
MARK_R: Final = 2.2
WIDTH: Final = 620.0
HEIGHT: Final = 600.0 * (SPAN_R[1] - SPAN_R[0]) / (SPAN_Z[1] - SPAN_Z[0])


def emitter_field(z: float, r: float) -> tuple[float, float]:
    """(B_z, B_r) de la emisora con 1 A, en el plano del corte (r negativo: la otra mitad)."""
    bz = br = 0.0
    for zk in WPT_COIL.positions():
        b_rho, b_z = loop_field(WPT_COIL.radius, r, z - zk)
        bz += b_z
        br += b_rho if r >= 0 else -b_rho
    return bz, br


def tube(c: Canvas, plot: Plot, start: float) -> None:
    for r in (TUBE_R, -TUBE_R):
        c.line([plot.px(start, r), plot.px(start + TUBE_LEN, r)], color=MUTE, width=THIN)


def turns(c: Canvas, plot: Plot, start: float, *, driven: bool) -> None:
    for z in WPT_COIL.positions(start):
        for r, into in ((WPT_COIL.radius, False), (-WPT_COIL.radius, True)):
            if driven:
                current_mark(c, *plot.px(z, r), into, r=MARK_R, fill=BG)
            else:
                c.circle(*plot.px(z, r), MARK_R, fill=BG, stroke=INK)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT + 40)
    plot = Plot(10, 10, WIDTH - 20, HEIGHT - 20, SPAN_Z, SPAN_R)
    second = WPT_COIL.length + GAP
    axis(c, plot, (SPAN_Z[0], 0.0), (SPAN_Z[1], 0.0))
    tube(c, plot, -TUBE_LEN + WPT_COIL.length + TUBE_MARGIN)
    tube(c, plot, second - TUBE_MARGIN)
    seeds = [(WPT_COIL.length / 2, sign * r * MM) for r in SEEDS_R for sign in (1, -1)]
    draw_lines(c, plot, emitter_field, seeds, step=STEP, steps=STEPS, color=BLUE, arrow_at=0.5)
    turns(c, plot, 0.0, driven=True)
    turns(c, plot, second, driven=False)
    y_dim = plot.y(SPAN_R[1] * 0.9)
    c.arrow([(plot.x(WPT_COIL.length), y_dim), (plot.x(second), y_dim)], color=YEL, width=THIN,
            start=True)
    label(c, plot.x((WPT_COIL.length + second) / 2), y_dim - 12, "s", color=YEL)
    label(c, plot.x(WPT_COIL.length / 2), HEIGHT + 10, "emisora (i1)")
    label(c, plot.x(second + WPT_COIL.length / 2), HEIGHT + 10, "receptora")
    return c.render()
