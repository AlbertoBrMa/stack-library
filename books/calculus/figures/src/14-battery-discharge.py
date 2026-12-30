"""Capítulo 14: tensión en bornes de la celda de iones de litio frente a la carga entregada.

El área bajo cada curva (V·Ah) es la energía en Wh. Modelo del capítulo 23 de *Electrónica de
potencia* con la polarización asentada: OCV(SoC) - I·(R0 + R1).
"""

import itertools
from functools import partial

from figures.calc_common import SHADE_OPACITY, shade_under
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.rel_cell import ocv
from figures.style import BLUE, BLUE_BG, INK, YEL
from figures.svg import Canvas

CAPACITY_AH = 3.35
R_INTERNAL = 0.035 + 0.025
CUTOFF = 2.5
RATES = ((0.2, BLUE), (1.0, INK), (2.0, YEL))
STEPS = 400
BISECTIONS = 60
V_FLOOR = 2.4            # V: suelo de la gráfica y del área sombreada
LABEL_TOP = 3.35
LABEL_STEP = 0.2
LOG_STEP_S = 60.0        # s entre medidas de la tabla del capítulo
SECONDS_PER_HOUR = 3600.0


def terminal(rate: float, charge_ah: float) -> float:
    current = rate * CAPACITY_AH
    return ocv("liion", 1 - charge_ah / CAPACITY_AH) - current * R_INTERNAL


def end_of_discharge(rate: float) -> float:
    """Carga entregada (Ah) cuando la tensión cae al corte, por bisección."""
    lo, hi = 0.0, CAPACITY_AH
    for _ in range(BISECTIONS):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if terminal(rate, mid) >= CUTOFF else (lo, mid)
    return lo


def energy_wh(rate: float) -> float:
    """Energía (Wh) como la calcula el capítulo: una medida cada minuto hasta el corte, sumada
    por trapecios. Es el área bajo la curva (V·Ah = Wh), sin el trozo del último minuto."""
    current = rate * CAPACITY_AH
    dq = current * LOG_STEP_S / SECONDS_PER_HOUR
    volts = list(itertools.takewhile(lambda v: v >= CUTOFF,
                                     (terminal(rate, k * dq) for k in itertools.count())))
    return sum((a + b) / 2 for a, b in itertools.pairwise(volts)) * dq


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 240, (0, 3.5), (V_FLOOR, 4.3))
    ax.frame(c, ticks([0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5], unit="Ah"),
             ticks([2.5, 3.0, 3.5, 4.0], digits=1, unit="V"), "carga entregada",
             "tensión en bornes")
    slow = RATES[0][0]
    shade_under(ax, c, partial(terminal, slow), (0, end_of_discharge(slow)), fill=BLUE_BG,
                base=V_FLOOR, opacity=SHADE_OPACITY)
    for k, (rate, color) in enumerate(RATES):
        points = sample(partial(terminal, rate), 0.0, end_of_discharge(rate), STEPS)
        ax.curve(c, points, color=color)
        text = f"{decimal(rate)}C: {decimal(energy_wh(rate), 1)} Wh"
        ax.label(c, 0.15, LABEL_TOP - LABEL_STEP * k, text, color)
    ax.label(c, 0.9, 2.6, "área bajo la curva = energía (V·Ah = Wh)", INK)
    return c.render()
