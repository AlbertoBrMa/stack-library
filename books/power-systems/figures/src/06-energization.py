"""Capítulo 6: ondas viajeras al conectar 200 km de línea en vacío (método de Bergeron)."""

import math

from figures.grid_model import LINE_GAMMA, LOSSLESS_ZC, OMEGA, U_HV_KV, z_base
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

LENGTH_KM = 200.0
SHORT_CIRCUIT_MVA = 5000.0
ZC = LOSSLESS_ZC
TAU = LINE_GAMMA.imag * LENGTH_KM / OMEGA                    # s: el retardo del elemento T
L_SRC = z_base(U_HV_KV, SHORT_CIRCUIT_MVA) / OMEGA           # H: la red de 5000 MVA
STEPS_PER_TAU = 200
T_END = 10e-3


def simulate() -> list[tuple[float, float]]:
    """Tensión del extremo abierto, en por unidad del pico, con la fuente conectada en su pico."""
    dt = TAU / STEPS_PER_TAU
    n = int(T_END / dt)
    v_a, i_a, v_r = [0.0] * (n + 1), [0.0] * (n + 1), [0.0] * (n + 1)
    current = 0.0
    for k in range(1, n + 1):
        back = k - STEPS_PER_TAU
        h_a = -v_r[back] / ZC if back >= 0 else 0.0           # historia del origen
        h_r = -(v_a[back] / ZC + i_a[back]) if back >= 0 else 0.0
        source, before = math.cos(OMEGA * k * dt), math.cos(OMEGA * (k - 1) * dt)
        # L di/dt = vs - va, con va = Zc (i - h_a); regla del trapecio
        drive = before - v_a[k - 1] + source + ZC * h_a
        current = (current + dt / (2 * L_SRC) * drive) / (1 + dt * ZC / (2 * L_SRC))
        i_a[k] = current
        v_a[k] = ZC * (current - h_a)
        v_r[k] = -ZC * h_r
    return [(k * dt * 1000, v_r[k]) for k in range(0, n + 1, 2)]


def draw() -> str:
    c = Canvas(620, 340)
    ax = Plot(80, 40, 470, 220, (0, 10), (-3, 3))
    ax.frame(c, ticks(range(0, 11, 2), unit="ms"), ticks([-3, -2, -1, 0, 1, 2, 3]),
             "tiempo desde la conexión", "tensión en el extremo abierto (por unidad del pico)",
             x_grid=True)
    ax.curve(c, [(0, 1), (10, 1)], color=MUTE, dashed=True)
    ax.curve(c, simulate(), color=BLUE)
    return c.render()
