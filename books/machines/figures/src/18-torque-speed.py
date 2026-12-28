"""Capítulo 18: par máximo del PMSM de referencia frente a la velocidad, a 12 V y 1 A."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

P, RS, LS, LAM = 7, 5.0, 1.5e-3, 0.0045
V_MAX, I_MAX = 12 / math.sqrt(3), 1.0


def fits(we: float, i_d: float, i_q: float) -> bool:
    vd = RS * i_d - we * LS * i_q
    vq = RS * i_q + we * (LS * i_d + LAM)
    return math.hypot(vd, vq) <= V_MAX


def best_iq(we: float, i_d: float) -> float:
    """Mayor iq (con |i| <= I_MAX) que el inversor puede dar a esa velocidad con esa id."""
    top = math.sqrt(max(I_MAX**2 - i_d**2, 0.0))
    if not fits(we, i_d, 0.0):
        return 0.0
    lo, hi = 0.0, top
    if fits(we, i_d, top):
        return top
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fits(we, i_d, mid) else (lo, mid)
    return lo


def torque(rpm: float, weaken: bool) -> float:
    we = rpm * 2 * math.pi / 60 * P
    ids = [-k / 50 for k in range(51)] if weaken else [0.0]
    return max(1.5 * P * LAM * best_iq(we, i_d) for i_d in ids) * 1000


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(70, 40, 500, 240, (0, 2400), (0, 55))
    ax.frame(c, ticks(range(0, 2401, 400)), ticks(range(0, 51, 10)), "velocidad (rpm)",
             "par máximo (mN\N{MIDDLE DOT}m)", x_grid=True)
    rpms = [10 * k for k in range(241)]
    ax.curve(c, [(n, torque(n, weaken=True)) for n in rpms], color=YEL)
    ax.curve(c, [(n, torque(n, weaken=False)) for n in rpms], color=BLUE, dashed=True)
    ax.label(c, 620, 51.5, "límite de 1 A: 47 mN\N{MIDDLE DOT}m hasta 576 rpm", BLUE)
    ax.label(c, 1250, 20, "sin debilitar (id = 0)", BLUE)
    ax.label(c, 1650, 10, "con debilitamiento", YEL)
    ax.note(c, 2100, 3, "2100", color=MUTE, anchor="middle")
    return c.render()
