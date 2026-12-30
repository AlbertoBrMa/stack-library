"""Capítulo 25: campo de pendientes del RC, dv/dt = (5 - v)/τ, con cuatro soluciones."""

import math
from typing import Final

from figures.calc_model_rc import V_SOURCE, rc_charge_from, rc_charging_rate
from figures.plot_axes import Plot, sample, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 380.0
T_SPAN: Final = (0.0, 5.0)
V_SPAN: Final = (0.0, 8.0)
PLOT: Final = Plot(60.0, 30.0, 500.0, 280.0, T_SPAN, V_SPAN)
T_SAMPLES: Final = 16
V_SAMPLES: Final = 13
SEGMENT_PX: Final = 18.0        # longitud de cada segmento del campo, en píxeles
STARTS: Final = ((0.0, BLUE), (2.0, MUTE), (8.0, YEL))
CURVE_STEPS: Final = 200
CURVE_W: Final = 2.5


def segments(c: Canvas) -> None:
    sx = PLOT.width / (T_SPAN[1] - T_SPAN[0])      # píxeles por segundo
    sy = PLOT.height / (V_SPAN[1] - V_SPAN[0])     # píxeles por voltio
    for i in range(T_SAMPLES):
        t = T_SPAN[0] + (i + 0.5) * (T_SPAN[1] - T_SPAN[0]) / T_SAMPLES
        for j in range(V_SAMPLES):
            v = V_SPAN[0] + (j + 0.5) * (V_SPAN[1] - V_SPAN[0]) / V_SAMPLES
            dx, dy = sx, -rc_charging_rate(t, v) * sy          # en pantalla, y crece hacia abajo
            scale = SEGMENT_PX / 2 / math.hypot(dx, dy)
            cx, cy = PLOT.px(t, v)
            c.line([(cx - dx * scale, cy - dy * scale), (cx + dx * scale, cy + dy * scale)],
                   color=MUTE, width=THIN)


def solution(v0: float) -> list[tuple[float, float]]:
    return sample(lambda t: rc_charge_from(t, v0), 0.0, T_SPAN[1], CURVE_STEPS)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(6), unit="s"), ticks(range(0, 9, 2), unit="V"),
               "tiempo t (τ = 1 s)", "tensión v")
    segments(c)
    PLOT.curve(c, [(T_SPAN[0], V_SOURCE), (T_SPAN[1], V_SOURCE)], color=INK, dashed=True)
    for v0, color in STARTS:
        PLOT.curve(c, solution(v0), color=color, width=CURVE_W)
    PLOT.label(c, 0.2, 5.3, "equilibrio: 5 V", INK)
    return c.render()
