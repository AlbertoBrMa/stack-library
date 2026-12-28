"""Capítulo 22: arranque directo frente a rampa de 2 s, con el ventilador de 0,1 kg·m²."""

import math

from figures.mach_drives import REFERENCE, torque
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

V_RATED = 400 / math.sqrt(3)
J = 0.112
MIN_SLIP = 1e-6
W_FAN = 1450 * 2 * math.pi / 60


def current(v: float, f: float, s: float) -> float:
    stator, _ = REFERENCE.at_frequency(f, v).currents(s)
    return abs(stator)


def run(t_ramp: float) -> list[tuple[float, float, float]]:
    """(tiempo, rpm, corriente) cada 10 ms; t_ramp = 0 es el arranque directo."""
    w = t = 0.0
    dt = 1e-4
    out = []
    for n in range(30001):
        f = max(0.5, 50 * min(1.0, t / t_ramp)) if t_ramp else 50.0
        v = min(V_RATED, 10 + (V_RATED - 10) * f / 50) if t_ramp else V_RATED
        s = 1 - w / (2 * math.pi * f / 2)
        s = s if abs(s) > MIN_SLIP else MIN_SLIP
        if n % 100 == 0:
            out.append((t, w * 60 / (2 * math.pi), current(v, f, s)))
        w += (torque(v, f, s) - 25 * (w / W_FAN) ** 2) / J * dt
        t += dt
    return out


def draw() -> str:
    c = Canvas(640, 520)
    x_ticks = ticks((0, 0.5, 1, 1.5, 2, 2.5, 3), unit="s")
    speed = Plot(70, 40, 530, 170, (0, 3), (0, 1600))
    speed.frame(c, x_ticks, ticks(range(0, 1601, 400)), "", "velocidad (rpm)", tick_gap=14)
    amps = Plot(70, 290, 530, 170, (0, 3), (0, 50))
    amps.frame(c, x_ticks, ticks(range(0, 51, 10)), "tiempo", "corriente de fase (A eficaces)")
    amps.function(c, lambda _t: 7.55, color=MUTE, dashed=True)
    for t_ramp, color in ((0.0, INK), (2.0, BLUE)):
        data = run(t_ramp)
        speed.curve(c, [(t, n) for t, n, _ in data], color=color)
        amps.curve(c, [(t, i) for t, _, i in data], color=color)
    speed.label(c, 0.35, 1250, "directo", INK)
    speed.label(c, 1.2, 700, "rampa de 2 s", BLUE)
    amps.label(c, 0.45, 44, "directo: 46 A", INK)
    amps.label(c, 1.0, 16, "rampa: no pasa de 8,8 A", BLUE)
    amps.label(c, 2.3, 11, "nominal", MUTE)
    return c.render()
