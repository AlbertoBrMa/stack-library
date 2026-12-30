"""Capítulo 22: tres descensos de gradiente sobre el cuenco (x² + 10y²)/2 desde (10, 1)."""

from typing import Final

from figures.calc_labels import legend
from figures.calc_multi_model import BOWL_START, Momentum, bowl, descent_path
from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 250.0
PLOT: Final = Plot(50.0, 24.0, 530.0, 162.0, (-1.0, 11.0), (-1.5, 1.5))
GRID: Final = Grid(-1.0, 11.0, -1.5, 1.5, 241, 61)
LEVELS: Final = (0.5, 2.0, 4.5, 8.0, 12.5, 18.0, 24.5, 32.0, 40.5, 50.0)
SMALL_STEP: Final = Momentum(0.02)
NEAR_LIMIT: Final = Momentum(0.19)
HEAVY_BALL: Final = Momentum(0.1, 0.5)
STEPS: Final = 60
DOT_R: Final = 2.2
LEGEND_AT: Final = (0.0, 1.3)     # esquina de la leyenda, en unidades de la gráfica
LEGEND_ROW: Final = 16.0          # px entre filas


def path(c: Canvas, settings: Momentum, color: str) -> None:
    points = [PLOT.px(x, y) for x, y in descent_path(settings, STEPS)]
    c.line(points, color=color)
    for px, py in points:
        c.circle(px, py, DOT_R, fill=color)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 11, 2)), ticks((-1, 0, 1)), "x", "y")
    for level in LEVELS:
        draw_contour(c, PLOT, contour(bowl, GRID, level), color=MUTE)
    path(c, SMALL_STEP, BLUE)
    path(c, NEAR_LIMIT, YEL)
    path(c, HEAVY_BALL, INK)
    c.circle(*PLOT.px(*BOWL_START), DOT_R * 2, fill=INK)
    rows = [(f"paso {decimal(SMALL_STEP.step)}", BLUE), (f"paso {decimal(NEAR_LIMIT.step)}", YEL),
            (f"paso {decimal(HEAVY_BALL.step)} y momento {decimal(HEAVY_BALL.beta)}", INK)]
    legend(c, *PLOT.px(*LEGEND_AT), rows, row=LEGEND_ROW, backdrop=True)
    return c.render()
