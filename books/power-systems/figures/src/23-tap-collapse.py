"""Capítulo 23: un cambiador de tomas tras perder una línea hunde la tensión de transporte."""

import math

from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

E_NET, P0 = 1.1, 1.0
Q0 = P0 * math.tan(math.acos(0.95))
BAND, TAP_STEP, TAP_MAX = 0.98, 0.0125, 1.2
DELAY, EVERY, T_FAULT = 30, 10, 10


def voltages(x: float, r: float) -> tuple[float, float]:
    y = complex(P0, -Q0) * r * r
    v_high = abs(E_NET / (1 + 1j * x * y))
    return v_high, r * v_high


def series(t_end: int = 200) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    r, waiting = 1.05, 0
    high: list[tuple[float, float]] = []
    medium: list[tuple[float, float]] = []
    for t in range(t_end + 1):
        x = 0.3 if t < T_FAULT else 0.75
        vh, vm = voltages(x, r)
        if t == T_FAULT:          # escalón vertical en el instante de la contingencia
            high.append((t, voltages(0.3, r)[0]))
            medium.append((t, voltages(0.3, r)[1]))
        high.append((t, vh))
        medium.append((t, vm))
        waiting = waiting + 1 if vm < BAND else 0
        if waiting >= DELAY and r < TAP_MAX - 1e-9 and (waiting - DELAY) % EVERY == 0:
            r += TAP_STEP
            high.append((t, voltages(x, r)[0]))
            medium.append((t, voltages(x, r)[1]))
    return high, medium


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (0, 200), (0.6, 1.05))
    ax.frame(c, ticks([0, 40, 80, 120, 160, 200], unit="s"),
             ticks([0.6, 0.7, 0.8, 0.9, 1.0], 1), "tiempo", "tensión (p.u.)")
    c.line([ax.px(0, BAND), ax.px(200, BAND)], color=MUTE, dashed=True)
    ax.note(c, 198, BAND - 0.02, "0,98: banda del regulador", color=MUTE, anchor="end")
    high, medium = series()
    traces(c, ax, [
        Trace(medium, BLUE, label="media tensión (la que mira la toma)", label_at=(60, 0.80)),
        Trace(high, YEL, label="alta tensión (transporte)", label_at=(110, 0.70)),
    ])
    ax.note(c, 12, 0.88, "se pierde una línea", color=MUTE)
    return c.render()
