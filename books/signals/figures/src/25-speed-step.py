"""Capítulo 25: escalón de velocidad con un lazo simple y con la cascada."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_realworld import COUNTS, Cascade, Motor, Series, Trace, traces
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

END_MS = 100
TARGET = 300.0
LIMIT = 0.421
TAU_M = 4.33 * 1.6e-6 / 0.0218**2


def simple() -> tuple[Series, Series]:
    """PI de velocidad a tensión, cada milisegundo, como `simple_ms` de `lazos.h`."""
    m, last, integral = Motor(), 0, 0.0
    kp = 2 * math.pi * 30 * 0.0218 * TAU_M
    speed, current = [(0.0, 0.0)], [(0.0, 0.0)]
    for k in range(END_MS):
        count = m.counts()
        e = TARGET - (count - last) * 2 * math.pi / COUNTS / 1e-3
        last = count
        v = kp * e + integral
        u = min(max(v, -12.0), 12.0)
        if v == u or (v > u) != (e > 0):
            integral += kp * 1e-3 / TAU_M * e
        for j in range(10):
            m.advance(u, 1e-4)
            current.append((k + (j + 1) / 10, m.i))
        speed.append((k + 1.0, m.w))
    return speed, current


def cascade() -> tuple[Series, Series]:
    z = Cascade(Motor())
    speed, current = [(0.0, 0.0)], [(0.0, 0.0)]
    for k in range(END_MS):
        z.millisecond(TARGET)
        speed.append((k + 1.0, z.motor.w))
        current.append((k + 1.0, z.motor.i))
    return speed, current


def draw() -> str:
    c = Canvas(640, 560)
    top = Plot(80, 40, 520, 200, (0, END_MS), (0, 350))
    low = Plot(80, 330, 520, 160, (0, END_MS), (0, 3))
    times = ticks(range(0, END_MS + 1, 20), unit="ms")
    top.frame(c, times, ticks(range(0, 351, 100), unit="rad/s"), "tiempo", "velocidad del motor")
    amps = ticks([0, 0.5, 1, 1.5, 2, 2.5, 3], unit="A")
    low.frame(c, times, amps, "tiempo", "corriente del motor")
    s_speed, s_current = simple()
    c_speed, c_current = cascade()
    top.curve(c, [(0, TARGET), (END_MS, TARGET)], color=MUTE, dashed=True)
    traces(c, top, [
        Trace(s_speed, YEL, "lazo simple", (8, 330)),
        Trace(c_speed, BLUE, "cascada", (70, 250)),
    ])
    low.curve(c, [(0, LIMIT), (END_MS, LIMIT)], color=MUTE, dashed=True)
    traces(c, low, [
        Trace(s_current, YEL, "lazo simple", (8, 2.7)),
        Trace(c_current, BLUE, "cascada: 0,42 A", (40, 0.75)),
    ])
    return c.render()
