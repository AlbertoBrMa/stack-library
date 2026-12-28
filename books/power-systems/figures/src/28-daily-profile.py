"""Capítulo 28: un día del alimentador, con y sin 4 MW de fotovoltaica en B6."""

import math

from figures.grid_model_feeder import feeder_flow
from figures.grid_renewables import shade
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

PEAK = 4.0
SUNRISE, SUNSET = 7.0, 20.0
HOURS = [k / 4 for k in range(97)]


def load(h: float) -> float:
    """Perfil sintético de la carga (fracción de la máxima), el del proyecto."""
    noon = 0.2 * math.exp(-(((h - 13) / 3) ** 2))
    evening = 0.45 * math.exp(-(((h - 20.5) / 2) ** 2))
    return min(1.0, 0.5 + noon + evening)


def sun(h: float) -> float:
    """Perfil sintético de la fotovoltaica (fracción del pico), el del proyecto."""
    if not SUNRISE < h < SUNSET:
        return 0.0
    return float(max(0.0, math.sin(math.pi * (h - SUNRISE) / (SUNSET - SUNRISE))) ** 1.5)


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(80, 40, 520, 300, (0.0, 24.0), (0.96, 1.04))
    shade(c, ax, SUNRISE, SUNSET, "horas de sol", warm=True)
    ax.frame(c, ticks([0, 4, 8, 12, 16, 20, 24], 0),
             ticks([0.96, 0.98, 1.0, 1.02, 1.04], 2),
             "hora del día", "tensión en B6 (p.u.)")
    ax.function(c, lambda h: feeder_flow(0.0, load(h)).voltages[-1], HOURS, color=INK)
    ax.function(c, lambda h: feeder_flow(PEAK * sun(h), load(h)).voltages[-1], HOURS, color=BLUE)
    ax.label(c, 0.4, 0.9705, "sin fotovoltaica: mínimo 0,978 a las 20:30", INK)
    ax.label(c, 8.6, 1.032, "con 4 MW: máximo 1,025 a mediodía", BLUE)
    ax.label(c, 0.4, 1.005, "carga: 50 % de noche, punta a las 20:30", MUTE)
    return c.render()
