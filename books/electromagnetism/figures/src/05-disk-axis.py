"""Capítulo 5: campo en el eje de un disco cargado frente al plano infinito y a la carga puntual."""

import math
from typing import Final

from figures.em_electro import SIGMA
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

Z_MAX: Final = 3.0                  # z/R
E_MAX: Final = 1.2                  # E dividido por el del plano infinito
RINGS: Final = 200                  # anillos de la suma numérica, como en el capítulo
SAMPLES: Final = [0.25 * k for k in range(1, 13)]
DOT_R: Final = 3.0
POINT_FROM: Final = math.sqrt(0.5 / E_MAX)   # donde la carga puntual entra en la gráfica


def disk_exact(u: float) -> float:
    """Campo en el eje de un disco, dividido por el del plano infinito, a la altura u = z/R."""
    return 1 - u / math.hypot(u, 1.0)


def disk_rings(u: float) -> float:
    """Lo mismo, sumando anillos de radio r y ancho dr (con R = 1), como en el capítulo."""
    dr = 1.0 / RINGS
    radii = [(i + 0.5) * dr for i in range(RINGS)]
    return math.fsum(r * dr * u / (u * u + r * r) ** 1.5 for r in radii)


def point_charge(u: float) -> float:
    """Carga puntual con toda la carga del disco, en las mismas unidades: 1/(2u²)."""
    return 0.5 / (u * u)


def draw() -> str:
    c = Canvas(600, 360)
    ax = Plot(70, 40, 480, 250, (0.0, Z_MAX), (0.0, E_MAX))
    ax.frame(c, ticks([0, 0.5, 1, 1.5, 2, 2.5, 3]), ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2]),
             "distancia en el eje, z/R", f"campo, E/({SIGMA}/2ε0)")
    ax.function(c, lambda u: 1.0, color=MUTE, dashed=True)
    steps = 300
    xs = [POINT_FROM + (Z_MAX - POINT_FROM) * k / steps for k in range(steps + 1)]
    ax.function(c, point_charge, xs, color=YEL)
    ax.function(c, disk_exact, color=BLUE)
    for u in SAMPLES:
        c.circle(*ax.px(u, disk_rings(u)), DOT_R, fill=BLUE)
    ax.label(c, 1.9, 1.04, "plano infinito", color=MUTE)
    ax.label(c, 0.8, 1.12, "carga puntual kQ/z²", color=YEL)
    ax.label(c, 0.75, 0.45, "disco: fórmula y suma de anillos (puntos)", color=BLUE)
    return c.render()
