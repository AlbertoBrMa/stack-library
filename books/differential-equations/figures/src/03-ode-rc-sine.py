"""Capítulo 3: el RC de referencia con una senoide: total = régimen permanente + transitorio."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.ode_model_ref import TAU_S, V_SOURCE
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 400.0
OMEGA: Final = 2.0                           # rad/s
T_END: Final = 10.0
PLOT: Final = Plot(60.0, 30.0, 500.0, 300.0, (0.0, T_END), (-5.5, 8.5))
STEPS: Final = 400
TOTAL_W: Final = 2.5
LEGEND_LEFT: Final = (90.0, 45.0)
LEGEND_RIGHT: Final = (330.0, 45.0)

AMPLITUDE: Final = V_SOURCE / math.sqrt(1 + (OMEGA * TAU_S) ** 2)
PHASE: Final = -math.atan(OMEGA * TAU_S)
TRANSIENT_START: Final = -AMPLITUDE * math.sin(PHASE)


def source(t: float) -> float:
    return steady(V_SOURCE * math.sin(OMEGA * t))


def permanent(t: float) -> float:
    return steady(AMPLITUDE * math.sin(OMEGA * t + PHASE))


def transient(t: float) -> float:
    return steady(TRANSIENT_START * math.exp(-t / TAU_S))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 11, 2), unit="s"), ticks(range(-4, 5, 2), unit="V"),
               f"tiempo t (τ = {decimal(TAU_S)} s, ω = {decimal(OMEGA)} rad/s)", "tensión")
    PLOT.curve(c, sample(source, 0.0, T_END, STEPS), color=MUTE, width=THIN)
    PLOT.curve(c, sample(permanent, 0.0, T_END, STEPS), color=INK, dashed=True)
    PLOT.curve(c, sample(transient, 0.0, T_END, STEPS), color=YEL)
    PLOT.curve(c, sample(lambda t: permanent(t) + transient(t), 0.0, T_END, STEPS), color=BLUE,
               width=TOTAL_W)
    legend(c, *LEGEND_LEFT, [("fuente, 5 V de pico", MUTE), ("respuesta total", BLUE)],
           backdrop=True)
    legend(c, *LEGEND_RIGHT, [("régimen permanente", INK), ("transitorio", YEL)], backdrop=True)
    return c.render()
