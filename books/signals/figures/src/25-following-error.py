"""Capítulo 25: error de seguimiento de un movimiento de 90° con y sin prealimentación."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_realworld import COUNTS, GEAR, Cascade, Motor, Series, Trace, traces, trapezoid
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

DIST = math.pi / 2 * GEAR
J, K, TF = 1.6e-6, 0.0218, 2.5e-3
W_MAX, A_MAX = 400.0, 3000.0
DEG = 360 / (2 * math.pi * GEAR)
END_MS = 1000


def run(ff_speed: bool, ff_current: bool) -> Series:
    z = Cascade(Motor())
    profile = trapezoid(DIST, W_MAX, A_MAX)
    errors = []
    prev_v = 0.0
    for k in range(END_MS):
        x, v = profile(k * 1e-3)
        a = (v - prev_v) / 1e-3
        prev_v = v
        pos = z.motor.counts() * 2 * math.pi / COUNTS
        w_ref = 2 * math.pi * 5 * (x - pos) + (v if ff_speed else 0.0)
        w_ref = min(max(w_ref, -W_MAX), W_MAX)
        i_ff = (J * a + (TF if v > 0 else 0.0)) / K if ff_current else 0.0
        z.millisecond(w_ref, i_ff)
        errors.append((k * 1e-3, (x - pos) * DEG))
    return errors


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 40, 520, 220, (0, 1), (-0.5, 4.5))
    degrees = ticks(range(0, 5), unit="\N{DEGREE SIGN}")
    seconds = ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1, "s")
    ax.frame(c, seconds, degrees, "tiempo", "error de seguimiento (eje de salida)")
    traces(c, ax, [
        Trace(run(False, False), YEL, "sin prealimentación", (0.3, 4.2)),
        Trace(run(True, False), BLUE, "con la velocidad", (0.3, 1.5)),
        Trace(run(True, True), INK, "con velocidad y corriente", (0.3, 0.8)),
    ])
    return c.render()
