"""Capítulo 5: calentamiento adiabático de 2,5 mm² de cobre con PVC para tres corrientes."""

import math

from figures.inst_model_cables import K_SHORT, MAX_TEMP, SHORT_TEMP
from figures.plot_axes import Plot, decimal, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SECTION = 2.5                       # mm²
BETA = 234.5                        # °C, cobre
K = K_SHORT[("Cu", "PVC")]
START, LIMIT = MAX_TEMP["PVC"], SHORT_TEMP["PVC"]
CURRENTS = ((250.0, YEL), (500.0, INK), (1000.0, BLUE))
TIMES = [(1e-3, "1 ms"), (1e-2, "10 ms"), (0.1, "0,1 s"), (1.0, "1 s"), (10.0, "10 s")]


def temperature(current: float, t: float) -> float:
    """θ(t) adiabática: ln((β + θ)/(β + θi)) crece con I²t, a ritmo fijado por k y la sección."""
    span = math.log((BETA + LIMIT) / (BETA + START))
    return (BETA + START) * math.exp(span * current**2 * t / (K * SECTION) ** 2) - BETA


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (1e-3, 10.0), (60.0, 220.0), x_log=True)
    ax.frame(c, TIMES, ticks(range(60, 221, 40), unit="°C"), "tiempo de cortocircuito",
             "temperatura del conductor", x_grid=True)
    ax.curve(c, [(1e-3, LIMIT), (10.0, LIMIT)], color=MUTE, dashed=True)
    ax.label(c, 1.2e-3, LIMIT - 10, "límite del PVC: 160 °C", MUTE)
    top = ax.y_range[1]
    for k, (current, color) in enumerate(reversed(CURRENTS)):
        points = [(t, temperature(current, t)) for t in logspace(1e-3, 10.0, 400)]
        ax.curve(c, [(t, theta) for t, theta in points if theta <= top], color=color)
        t_limit = (K * SECTION / current) ** 2
        c.circle(*ax.px(t_limit, LIMIT), 3.5, fill=color)
        text = f"{current:.0f} A: llega a 160 °C en {decimal(t_limit, 3)} s"
        ax.label(c, 1.2e-3, 207 - 14 * k, text, color)
    return c.render()
