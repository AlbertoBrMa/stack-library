"""Capítulo 8: el ruido de los dos sensores con sus elipses de Mahalanobis y ejes principales."""

import math
from typing import Final

from figures.la_plane import apply, rounded_arc
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.prob_limit_model import SENSOR_RHO, SENSOR_SIGMAS, sensor_cholesky, sensor_noise
from figures.prob_plot import rng, scatter
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

POINTS: Final = 2000
EXTENT: Final = 1.4
SIZE: Final = 400
RADII: Final = (1.0, 2.0)
CIRCLE_STEPS: Final = 120
AXIS_REACH: Final = 2.0       # los ejes principales llegan hasta la elipse de r = 2
TICKS: Final = ticks([-1.0, -0.5, 0.0, 0.5, 1.0], 1)


def principal_axes() -> list[tuple[float, tuple[float, float]]]:
    """Autovalores y autovectores unitarios de Σ (2 por 2, simétrica)."""
    s1, s2 = SENSOR_SIGMAS
    a, b, d = s1 * s1, SENSOR_RHO * s1 * s2, s2 * s2
    half_trace, root = (a + d) / 2, math.hypot((a - d) / 2, b)
    axes = []
    for lam in (half_trace + root, half_trace - root):
        vx, vy = b, lam - a
        norm = math.hypot(vx, vy)
        axes.append((lam, (vx / norm, vy / norm)))
    return axes


def normal_share(r: float) -> float:
    """Probabilidad de que una normal bivariante caiga a distancia de Mahalanobis menor que r."""
    return steady(-math.expm1(-r * r / 2))


def draw() -> str:
    azar = rng()
    noise = [sensor_noise(azar) for _ in range(POINTS)]
    c = Canvas(500, 480)
    ax = Plot(70, 30, SIZE, SIZE, (-EXTENT, EXTENT), (-EXTENT, EXTENT))
    ax.frame(c, TICKS, TICKS, "error del sensor 1 (°C)", "error del sensor 2 (°C)")
    scatter(c, ax, noise, color=MUTE, radius=1.2)
    chol = sensor_cholesky()
    for r in RADII:
        ring = [apply(chol, p) for p in rounded_arc(r, 0.0, math.tau, CIRCLE_STEPS)]
        c.line([ax.px(x, y) for x, y in ring], color=BLUE, width=2)
    for lam, (vx, vy) in principal_axes():
        reach = AXIS_REACH * math.sqrt(lam)
        c.line([ax.px(-reach * vx, -reach * vy), ax.px(reach * vx, reach * vy)], color=YEL, width=2)
    inner, outer = (round(100 * normal_share(r)) for r in RADII)
    ax.label(c, -1.35, 1.25, f"elipse interior (r = {RADII[0]:g}): {inner} % de los puntos",
             color=BLUE)
    ax.label(c, -1.35, 1.1, f"elipse exterior (r = {RADII[1]:g}): {outer} %", color=BLUE)
    return c.render()
