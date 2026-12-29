"""Capítulo 26: líneas de campo eléctrico de un dipolo elemental en un instante.

En el plano que contiene al hilo, las líneas de **E** son las isolíneas de la función de corriente
Ψ = sen²θ·[cos(ωt - kr) + sen(ωt - kr)/(kr)], que sale de r·sen θ por la integral de Hφ.
"""

import math

from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

HALF = 1.5                       # semilado del cuadrado, en longitudes de onda
SAMPLES = 241
CORE = 0.06                      # sin dibujar dentro de este radio, donde Ψ se dispara
PHASE = math.pi / 2              # ωt del instante dibujado: cargas máximas en las puntas
LEVELS = (0.15, 0.4, 0.7, 1.0, 1.5)
SIZE, MARGIN = 480, 40
K = 2 * math.pi                  # número de onda con las distancias en longitudes de onda


def stream(x: float, z: float) -> float:
    r = math.hypot(x, z)
    if r < CORE:
        return math.nan
    phase = PHASE - K * r
    return (x / r) ** 2 * (math.cos(phase) + math.sin(phase) / (K * r))


def draw() -> str:
    c = Canvas(SIZE + 2 * MARGIN, SIZE + 2 * MARGIN + 20)
    p = Plot(MARGIN, MARGIN, SIZE, SIZE, (-HALF, HALF), (-HALF, HALF))
    c.rect(MARGIN, MARGIN, SIZE, SIZE, radius=0, width=1)
    grid = Grid(-HALF, HALF, -HALF, HALF, SAMPLES, SAMPLES)
    for level in LEVELS:
        draw_contour(c, p, contour(stream, grid, level), color=BLUE)
        draw_contour(c, p, contour(stream, grid, -level), color=YEL)
    boundary = [p.px(math.cos(a) / K, math.sin(a) / K)
                for a in (2 * math.pi * n / 90 for n in range(91))]
    c.line(boundary, color=MUTE, dashed=True)
    c.line([p.px(0, -CORE), p.px(0, CORE)], color=INK, width=3)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(MARGIN, MARGIN + SIZE + 20, "cuadrado de 3λ de lado; círculo: r = λ/2π", note)
    return c.render()
