"""Capítulo 12: Van der Pol con μ = 10, en el tiempo y en el plano de Liénard."""

from typing import Final

from figures.calc_func import title
from figures.ode_model_ref import van_der_pol
from figures.ode_plot import Point, rk4, steady, trajectory
from figures.plot_axes import Plot, sample, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

MU: Final = 10.0
TIME: Final = Plot(70, 50, 540, 170, (0.0, 60.0), (-2.5, 2.5))
LIENARD: Final = Plot(70, 310, 540, 250, (-2.5, 2.5), (-1.0, 1.0))
STEP: Final = 0.005
STEPS: Final = 12000                # 60 s, algo más de tres periodos de 19,1
SETTLED_FROM: Final = 6000          # los últimos 30 s, ya sobre el ciclo
CUBIC_STEPS: Final = 200
LIENARD_TITLE: Final = "Plano de Liénard: w = x\N{PRIME}/μ + x³/3 \N{MINUS SIGN} x"
SLOW_ARROWS: Final = ((1.75, 1.55), (-1.75, -1.55))     # tramos lentos: de x0 a x1 por la cúbica
JUMP_LEVEL: Final = 0.85            # flechas de los saltos, por fuera del ciclo
JUMP_HALF: Final = 0.3
DOUBLE_GAP: Final = 0.08


def _cubic(x: float) -> float:
    return x**3 / 3 - x


def _lienard(points: list[tuple[float, tuple[float, ...]]]) -> list[Point]:
    return [(y[0], steady(y[1] / MU + _cubic(y[0]))) for _t, y in points]


def draw() -> str:
    c = Canvas(660, 620)
    points = rk4(van_der_pol(MU), 0.0, (2.0, 0.0), STEP, STEPS)
    title(c, 20, 16, "x(t), μ = 10")
    TIME.frame(c, ticks((0, 10, 20, 30, 40, 50, 60)), ticks((-2, -1, 0, 1, 2)), "t", "x")
    TIME.curve(c, [(t, y[0]) for t, y in points], color=BLUE)
    title(c, 20, 276, LIENARD_TITLE)
    LIENARD.frame(c, ticks((-2, -1, 0, 1, 2)), ticks((-1, -0.5, 0, 0.5, 1)), "x", "w")
    trajectory(c, LIENARD, sample(_cubic, *LIENARD.x_range, CUBIC_STEPS), color=MUTE, dashed=True)
    trajectory(c, LIENARD, _lienard(points[SETTLED_FROM:]), color=BLUE)
    for x0, x1 in SLOW_ARROWS:
        c.arrow([LIENARD.px(x0, _cubic(x0)), LIENARD.px(x1, _cubic(x1))], color=BLUE)
    for level, direction in ((-JUMP_LEVEL, -1.0), (JUMP_LEVEL, 1.0)):
        tip = LIENARD.px(direction * JUMP_HALF, level)
        c.arrow([LIENARD.px(-direction * JUMP_HALF, level), tip], color=BLUE)
        c.arrow([LIENARD.px(-direction * JUMP_HALF, level),
                 LIENARD.px(direction * (JUMP_HALF - DOUBLE_GAP), level)], color=BLUE)
    return c.render()
