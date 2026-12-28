"""Capítulo 6: corriente de conexión del transformador de referencia en el peor caso."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

F = 50
W = 2 * math.pi * F
VM = math.sqrt(2) * 230
LAM_MAX = VM / W
L0, R1 = 55.0, 612.0
STEPS = 2000


def i_mag(lam: float) -> float:
    return lam / L0 * (1 + (lam / LAM_MAX) ** 8)


def simulate(cycles: int) -> list[tuple[float, float]]:
    """RK4 del primario en vacío desde la conexión en el cero de tensión, con 80 % de remanente."""
    dt = 1 / (F * STEPS)
    lam, t = 0.8 * LAM_MAX, 0.0
    out = [(0.0, 1000 * i_mag(lam))]

    def d(flux: float, tt: float) -> float:
        return VM * math.sin(W * tt) - R1 * i_mag(flux)

    for n in range(cycles * STEPS):
        k1 = d(lam, t)
        k2 = d(lam + dt / 2 * k1, t + dt / 2)
        k3 = d(lam + dt / 2 * k2, t + dt / 2)
        k4 = d(lam + dt * k3, t + dt)
        lam += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += dt
        if n % 10 == 0:
            out.append((1000 * t, 1000 * i_mag(lam)))
    return out


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 500, 250, (0, 200), (-100, 600))
    ax.frame(c, ticks([0, 40, 80, 120, 160, 200], unit="ms"),
             ticks([-100, 0, 100, 200, 300, 400, 500, 600]), "tiempo",
             "corriente del primario (mA)")
    for level in (37.3, -37.3):
        ax.curve(c, [(0, level), (200, level)], color=MUTE, dashed=True)
    ax.curve(c, simulate(10), color=BLUE)
    ax.label(c, 12, 509, "primer pico: 509 mA", BLUE)
    ax.label(c, 120, 90, "régimen: ±37 mA de pico", MUTE)
    return c.render()
