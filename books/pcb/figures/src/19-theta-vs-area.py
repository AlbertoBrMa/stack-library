"""Capítulo 19: RθJA del SOT-223 frente al área de cobre: tabla del LM1117 y modelo de lámina."""

import itertools
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

K_CU, K_FR4, T_FR4 = 390.0, 0.4, 1.6e-3
H = 10.0
R0, R_BOARD, R_JB, RINGS = 2.6e-3, 40e-3, 10.4, 200
IN2 = 645.16e-6
# Tabla 9-2 de la hoja del LM1117 (SNOS412Q): cobre de la cara de arriba (in²) y RθJA (°C/W).
TABLE = [(0.0123, 136.0), (0.066, 123.0), (0.3, 84.0), (0.53, 75.0), (0.76, 69.0), (1.0, 66.0)]


def theta_ja(area_in2: float, t_cu: float) -> float:
    r_cu = max(R0, math.sqrt(area_in2 * IN2 / math.pi))
    radii = [R0 * (R_BOARD / R0) ** (j / RINGS) for j in range(RINGS + 1)]
    g_air: list[float] = []
    for j, r in enumerate(radii):
        inner = (radii[j - 1] + r) / 2 if j else 0.0
        outer = (r + radii[j + 1]) / 2 if j < RINGS else r
        g_air.append(H * 2 * math.pi * (outer**2 - inner**2))
    g_side: list[float] = []
    for a, b in itertools.pairwise(radii):
        kt = K_FR4 * T_FR4 + (K_CU * t_cu if math.sqrt(a * b) < r_cu else 0.0)
        g_side.append(2 * math.pi * kt / math.log(b / a))
    g = g_air[RINGS]
    for j in range(RINGS - 1, -1, -1):
        g = g_air[j] + 1 / (1 / g_side[j] + 1 / g)
    return R_JB + 1 / g


def draw() -> str:
    c = Canvas(640, 360)
    plot = Plot(70, 40, 520, 250, (0.0, 8.0), (0.0, 150.0))
    x_ticks = ticks(range(9))
    y_ticks = ticks(range(0, 151, 25))
    plot.frame(c, x_ticks, y_ticks, "cobre unido a la lengüeta (pulgadas cuadradas)",
              "RθJA del SOT-223 (°C/W)", y_label_at=(0, -14))
    areas = [0.15 * (8 / 0.15) ** (k / 120) for k in range(121)]
    plot.curve(c, [(a, theta_ja(a, 35e-6)) for a in areas], color=BLUE)
    plot.curve(c, [(a, theta_ja(a, 70e-6)) for a in areas], color=BLUE, dashed=True)
    for area, theta in TABLE:
        c.circle(*plot.px(area, theta), 4, fill=YEL)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.text(plot.x(0.25), plot.y(140), "tabla 9-2 de la hoja del LM1117", TextStyle(
        anchor="start", size=SMALL_SIZE, color=YEL))
    c.text(plot.x(5.2), plot.y(57), "modelo, cobre de 1 oz", small)
    c.text(plot.x(5.2), plot.y(22), "modelo, cobre de 2 oz", small)
    c.text(plot.right, plot.top - 14, "h = 10 W/(m²·K) por cara", TextStyle(
        anchor="end", size=SMALL_SIZE, color=MUTE))
    return c.render()
