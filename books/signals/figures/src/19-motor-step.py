"""Capítulo 19: el escalón de velocidad del motor de referencia (de 6 a 9 V) y su ajuste."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

R, L, KM, J, TF, BV = 4.33, 2.34e-3, 0.0218, 1.6e-6, 2.5e-3, 1.4e-6
KG, TAU, THETA = 45.3, 13.8e-3, 0.565e-3


def steady(v: float) -> float:
    return (v - R * TF / KM) / (KM + R * BV / KM)


def simulate() -> list[tuple[float, float]]:
    w = w0 = steady(6.0)
    i = (TF + BV * w) / KM
    dt = 2e-6
    out = [(0.0, 0.0)]
    for n in range(1, 40001):
        di = (9.0 - R * i - KM * w) / L
        dw = (KM * i - TF * math.tanh(w / 2) - BV * w) / J
        i, w = i + di * dt, w + dw * dt
        if n % 100 == 0:
            out.append((n * dt * 1e3, w - w0))
    return out


def fopdt(t_ms: float) -> float:
    t = t_ms * 1e-3
    return 3 * KG * (1 - math.exp(-(t - THETA) / TAU)) if t > THETA else 0.0


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 80), (0, 150))
    ax.frame(c, ticks(range(0, 81, 10), unit="ms"), ticks(range(0, 151, 25)),
             "tiempo desde el escalón", "incremento de velocidad (rad/s)")
    ax.function(c, lambda _t: 3 * KG, color=MUTE, dashed=True)
    ax.curve(c, simulate(), color=INK)
    ax.function(c, fopdt, color=BLUE, dashed=True)
    for frac, t in ((0.283, 5.2), (0.632, 14.4)):
        c.circle(*ax.px(t, frac * 3 * KG), 4, fill=YEL)
    ax.label(c, 7, 34, "28,3 % a los 5,2 ms", YEL)
    ax.label(c, 16, 82, "63,2 % a los 14,4 ms", YEL)
    ax.label(c, 40, 120, "simulado (modelo del capítulo 9 de Potencia)", INK)
    ax.label(c, 40, 100, "ajuste: 45,3 rad/s/V, 13,8 ms, 0,57 ms", BLUE)
    return c.render()
