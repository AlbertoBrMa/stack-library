"""Capítulo 28: cuánto de cada límite consume la fotovoltaica en B6, según su potencia."""

from figures.grid_model_feeder import feeder_flow
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

LIGHT_LOAD = 0.2
V_LIMIT = 1.07
HEAD_LIMIT = 0.7 * 0.3
SPAN_LIMIT = 0.3
STEP_LIMIT = 0.03
P_MAX = 12.0
POWERS = [P_MAX * k / 120 for k in range(121)]


def voltage_use(p: float) -> float:
    return (max(feeder_flow(p, LIGHT_LOAD).voltages) - 1) / (V_LIMIT - 1)


def step_use(p: float) -> float:
    worst = 0.0
    for scale in (LIGHT_LOAD, 1.0):
        on, off = feeder_flow(p, scale).voltages[-1], feeder_flow(0.0, scale).voltages[-1]
        worst = max(worst, abs(on - off) / off)
    return worst / STEP_LIMIT


def head_use(p: float) -> float:
    return feeder_flow(p, LIGHT_LOAD).currents_ka[0] / HEAD_LIMIT


def span_use(p: float) -> float:
    return max(feeder_flow(p, LIGHT_LOAD).currents_ka) / SPAN_LIMIT


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(80, 40, 520, 300, (0.0, P_MAX), (0.0, 2.0))
    ax.frame(c, ticks([0, 2, 4, 6, 8, 10, 12], 0), ticks([0, 0.5, 1, 1.5, 2], 1),
             "potencia de la fotovoltaica en B6 (MW)", "fracción del límite que consume")
    ax.curve(c, [(0.0, 1.0), (P_MAX, 1.0)], color=INK, dashed=True)
    ax.function(c, step_use, POWERS, color=BLUE)
    ax.function(c, voltage_use, POWERS, color=YEL)
    ax.function(c, head_use, POWERS, color=INK)
    ax.function(c, span_use, POWERS, color=MUTE)
    ax.label(c, 0.3, 1.85, "variación brusca (3 %): 2,76 MW", BLUE)
    ax.label(c, 6.0, 0.38, "tensión (1,07 p.u.): 8,06 MW", YEL)
    ax.label(c, 6.0, 0.25, "cabecera (70 %): 8,28 MW", INK)
    ax.label(c, 6.0, 0.12, "tramo B5\N{EN DASH}B6 (0,3 kA): 11,47 MW", MUTE)
    return c.render()
