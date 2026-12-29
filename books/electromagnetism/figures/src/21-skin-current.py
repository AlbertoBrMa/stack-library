"""Capítulo 21: densidad de corriente dentro de un hilo redondo según a/δ (función de Bessel)."""

import math
from functools import partial

from figures.em_model_constants import MU0
from figures.em_model_waves import SIGMA_CU, wire_current
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIRE_RADIUS = 0.5e-3          # m, el hilo de 1 mm de diámetro del capítulo
CASES = [(1.0, INK), (2.0, BLUE), (5.0, YEL), (10.0, MUTE)]
LABEL_AT = {1.0: 0.15, 2.0: 0.15, 5.0: 0.55, 10.0: 0.66}
KHZ_PER_MHZ = 1e3


def frequency_khz(a_over_delta: float) -> float:
    delta = WIRE_RADIUS / a_over_delta
    return 1 / (math.pi * MU0 * SIGMA_CU * delta**2) / 1e3


def label(a_over_delta: float) -> str:
    f = frequency_khz(a_over_delta)
    when = f"{decimal(f / KHZ_PER_MHZ, 2)} MHz" if f >= KHZ_PER_MHZ else f"{f:.0f} kHz"
    return f"a/δ = {a_over_delta:g} ({when})"


def current_at(a_over_delta: float, r_over_a: float) -> float:
    return wire_current(r_over_a, a_over_delta)


def draw() -> str:
    c = Canvas(640, 340)
    p = Plot(70, 30, 520, 240, (0, 1), (0, 1))
    p.frame(c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1), ticks([0, 0.25, 0.5, 0.75, 1.0], 2),
            "distancia al centro, \u03c1/a", "|J(\u03c1)| / |J(a)|", tick_gap=18,
            y_label_at=(-50, -16))
    for ratio, color in CASES:
        p.function(c, partial(current_at, ratio), color=color, steps=200)
        x = LABEL_AT[ratio]
        p.label(c, x, wire_current(x, ratio) + 0.05, label(ratio), color=color)
    p.note(c, 0.04, 0.3, "hilo de cobre de 1 mm de diámetro", color=MUTE)
    return c.render()
