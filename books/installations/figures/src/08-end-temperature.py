"""Capítulo 8: temperatura final del conductor del C6 según lo que dure el cortocircuito mínimo."""

import math

from figures.grid_renewables import shade
from figures.inst_model_cables import MAX_TEMP, SHORT_TEMP
from figures.inst_model_cables import short_circuit_temperature as end_temperature
from figures.inst_model_faults import circuit_end
from figures.inst_model_house import DESIGNED_CIRCUITS
from figures.plot_axes import Plot, decades, decimal, logspace, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

CIRCUIT = DESIGNED_CIRCUITS["C6"]
SECTION = CIRCUIT.section
MAGNETIC = (0.005, 0.020)        # s, franja típica de un disparo magnético
GUIDE_TEMP = 145.0               # °C, la de las normas de cálculo en cortocircuito (GUÍA-BT-22)
LIMITS = ((GUIDE_TEMP, f"{GUIDE_TEMP:.0f} °C: la guía"),
          (SHORT_TEMP["PVC"], f"{SHORT_TEMP['PVC']:.0f} °C: límite del PVC"))


def _time_to(current: float, theta: float) -> float:
    """Duración con la que el conductor llega a theta °C (bisección en escala logarítmica)."""
    lo, hi = math.log(1e-4), math.log(100.0)
    for _ in range(60):
        mid = (lo + hi) / 2
        if end_temperature(current, math.exp(mid), SECTION) > theta:
            hi = mid
        else:
            lo = mid
    return math.exp(lo)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 500, 260, (0.001, 3.0), (60.0, 260.0), x_log=True)
    shade(c, ax, *MAGNETIC)
    ax.frame(c, decades(0.001, 3.0, " s"), ticks(range(60, 261, 50), unit=" °C"),
             "duración del cortocircuito (escala logarítmica)", "temperatura del conductor")
    current = circuit_end(CIRCUIT.name, "min")
    ax.function(c, lambda t: end_temperature(current, t, SECTION), logspace(0.001, 3.0, 200),
                color=BLUE)
    for value, text in LIMITS:
        c.line([ax.px(0.001, value), ax.px(3.0, value)], color=MUTE, width=THIN, dashed=True)
        ax.note(c, 0.0012, value + 6, text, color=MUTE)
    ax.note(c, 0.0055, 230, "disparo magnético", color=BLUE)
    ax.label(c, 0.0011, 92, f"{CIRCUIT.name}: {round(current)} A, {decimal(SECTION)} mm², "
             f"desde {MAX_TEMP['PVC']:.0f} °C", BLUE)
    for value, _ in LIMITS:
        t = _time_to(current, value)
        c.circle(*ax.px(t, value), 4, fill=YEL)
        ax.note(c, t * 1.15, value - 10, f"{decimal(round(t, 2), 2)} s", color=YEL)
    return c.render()
