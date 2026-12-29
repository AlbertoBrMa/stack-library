"""Capítulo 14: un imán cilíndrico como solenoide de corrientes ligadas; líneas de B y de H."""

from collections.abc import Callable

from figures.em_fields import current_mark, draw_line, field_line, tag
from figures.em_magneto import axis, draw_lines, inside
from figures.em_model_constants import MU0
from figures.em_model_magneto import solenoid_field
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

RADIUS = 0.5
LENGTH = 1.2
SHEETS = 240                 # espiras con que se modela la corriente superficial: tan juntas
                             # (5 mm) que el campo es suave a la escala del paso de las líneas
MARKS = 8                    # marcas de corriente que se dibujan en cada borde
MAGNETIZATION = SHEETS / LENGTH   # A/m equivalentes con 1 A por espira
SPAN_X = 2.4
SPAN_Y = 1.3
PLOT_W = 520
PLOT_H = PLOT_W * SPAN_Y / SPAN_X      # misma escala en x y en y
TITLE_H = 30
PANEL_H = PLOT_H + TITLE_H
STEP = 0.01
STEPS = 2000
B_SEEDS = [(0.0, y) for y in (-0.42, -0.25, -0.1, 0.1, 0.25, 0.42)]
H_SEEDS = [0.12, 0.3, 0.42]
FACE_GAP = 0.01
MARK_R = 4.0
MAGNET_TONE = Tone(YEL_BG, MUTE)


def b_field(x: float, y: float) -> tuple[float, float]:
    b_rho, b_z = solenoid_field(RADIUS, LENGTH, SHEETS, abs(y), x)
    return b_z, (b_rho if y >= 0 else -b_rho)


def in_magnet(x: float, y: float) -> bool:
    return abs(x) < LENGTH / 2 and abs(y) < RADIUS


def h_field(x: float, y: float) -> tuple[float, float]:
    bx, by = b_field(x, y)
    m = MAGNETIZATION if in_magnet(x, y) else 0.0
    return bx / MU0 - m, by / MU0


def magnet(c: Canvas, plot: Plot) -> None:
    left, top = plot.px(-LENGTH / 2, RADIUS)
    right, bottom = plot.px(LENGTH / 2, -RADIUS)
    c.rect(left, top, right - left, bottom - top, tone=MAGNET_TONE, radius=2)
    for n in range(MARKS):
        x = -LENGTH / 2 + LENGTH * (n + 0.5) / MARKS
        current_mark(c, *plot.px(x, RADIUS), into=False, r=MARK_R)
        current_mark(c, *plot.px(x, -RADIUS), into=True, r=MARK_R)
    tag(c, plot, -LENGTH / 2 - 0.12, 0.0, "S", INK)
    tag(c, plot, LENGTH / 2 + 0.12, 0.0, "N", INK)


def sink(plot: Plot) -> Callable[[float, float], bool]:
    """Las líneas de H acaban en la cara sur, por dentro o por fuera, o al salir de la figura."""
    out = inside(plot)

    def stop(x: float, y: float) -> bool:
        return out(x, y) or (abs(x + LENGTH / 2) < 2 * STEP and abs(y) < RADIUS)

    return stop


def h_lines(c: Canvas, plot: Plot) -> None:
    stop = sink(plot)
    for y0 in H_SEEDS:
        for sign in (1.0, -1.0):
            for x0 in (LENGTH / 2 + FACE_GAP, LENGTH / 2 - FACE_GAP):
                line = field_line(h_field, (x0, sign * y0), step=STEP, steps=STEPS, stop=stop)
                draw_line(c, plot, line, color=YEL, arrow_at=0.5)


def panel(c: Canvas, top: float, title: str) -> Plot:
    plot = Plot(20, top, PLOT_W, PLOT_H, (-SPAN_X, SPAN_X), (-SPAN_Y, SPAN_Y))
    axis(c, plot, (-SPAN_X, 0.0), (SPAN_X, 0.0))
    c.text(20, top - 10, title, TextStyle(anchor="start"))
    return plot


def draw() -> str:
    c = Canvas(560, 2 * PANEL_H + TITLE_H)
    top = panel(c, TITLE_H, "B: líneas cerradas")
    magnet(c, top)
    draw_lines(c, top, b_field, B_SEEDS, step=STEP, steps=STEPS, color=BLUE, arrow_at=0.4)
    bottom = panel(c, PANEL_H + 2 * TITLE_H, "H: de la cara N a la cara S")
    magnet(c, bottom)
    h_lines(c, bottom)
    tag(c, top, 0.0, 0.0, "M \N{RIGHTWARDS ARROW}", MUTE)
    return c.render()
