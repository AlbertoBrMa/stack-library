"""Capítulo 15: par del campo directo, del inverso y total del motor de referencia sin una fase."""

import math

from figures.mach_induction import InductionMotor
from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, INK, MUTE, YEL
from figures.svg import Canvas

M = InductionMotor()
V_AB = 400.0
RPMS = [-1495.0 + k * 2990.0 / 400 for k in range(401)]


def parts(n: float) -> tuple[float, float]:
    """Pares (N·m) de las secuencias directa e inversa con la fase c abierta."""
    s = 1 - n / M.n_sync
    z_d, z_i = M.impedance(s), M.impedance(2 - s)
    i_seq = V_AB / abs(z_d + z_i) / math.sqrt(3)
    scale = i_seq / (M.v_phase / abs(z_d))
    forward = M.torque(s) * scale**2
    scale_i = i_seq / (M.v_phase / abs(z_i))
    backward = M.torque(2 - s) * scale_i**2
    return forward, -backward


def draw() -> str:
    c = Canvas(660, 400)
    ax = Plot(80, 40, 520, 290, (-1500, 1500), (-45, 45))
    ax.frame(c, ticks(range(-1500, 1501, 500)), ticks(range(-45, 46, 15)), "velocidad (rpm)",
             "par (N·m)")
    ax.curve(c, [(-1500, 0), (1500, 0)], color=MUTE, width=0.8)
    ax.curve(c, [(n, parts(n)[0]) for n in RPMS], color=BLUE, dashed=True)
    ax.curve(c, [(n, parts(n)[1]) for n in RPMS], color=YEL, dashed=True)
    ax.curve(c, [(n, sum(parts(n))) for n in RPMS], color=BLUE, width=2.2)
    ax.label(c, -1150, 12, "campo directo", BLUE)
    ax.label(c, -1400, -38, "campo inverso", YEL)
    ax.label(c, 820, 4, "total", BLUE)
    x, y = ax.px(0, 0)
    c.circle(x, y, 4, fill=BG, stroke=INK)
    ax.note(c, 60, -5, "parado: par cero", color=INK)
    return c.render()
