"""Capítulo 8: los polos del motor en lazo cerrado al subir la ganancia proporcional."""

import cmath

from figures.plot_axes import Plot, ticks
from figures.sig_laplace import pole, s_axes
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

R, L, K, J, B = 4.33, 2.34e-3, 0.0218, 1.6e-6, 1.4e-6
A2, A1, A0 = L * J, R * J + L * B, R * B + K * K
MARKED = (0.05, 0.1, 0.2, 0.5)


def poles(kp: float) -> tuple[complex, complex]:
    d = cmath.sqrt(A1 * A1 - 4 * A2 * (A0 + kp * K))
    return (-A1 + d) / (2 * A2), (-A1 - d) / (2 * A2)


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(80, 40, 520, 300, (-2000, 100), (-1800, 1800))
    x_ticks = ticks(range(-2000, 1, 500))
    ax.frame(c, x_ticks, ticks(range(-1800, 1801, 600)), "parte real (rad/s)",
             "parte imaginaria (rad/s)", x_grid=True)
    s_axes(c, ax)
    meet = -A1 / (2 * A2)
    top = poles(0.6)[0].imag
    ax.curve(c, [(poles(0)[1].real, 0), (poles(0)[0].real, 0)], color=BLUE)
    ax.curve(c, [(meet, -top), (meet, top)], color=BLUE)
    for p in poles(0):
        pole(c, ax, p, color=INK)
    for g in MARKED:
        for p in poles(g):
            c.circle(*ax.px(p.real, p.imag), 3.5, fill=BLUE)
        high = max(poles(g), key=lambda p: p.imag)
        text = f"Kp = {g:g}".replace(".", ",")
        if high.imag > 0:
            ax.note(c, high.real + 40, high.imag + 110, text, color=MUTE)
        else:
            ax.note(c, high.real, -170, text, color=MUTE, anchor="middle")
    ax.label(c, -1950, 1550, "\N{MULTIPLICATION SIGN}: polos del motor sin lazo", INK)
    return c.render()
