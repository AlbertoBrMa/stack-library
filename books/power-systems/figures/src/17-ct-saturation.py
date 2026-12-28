"""Capítulo 17: un TI de 400/5 A satura con la componente continua de la falta en B0."""

import math

from figures.grid_model import OMEGA as W
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

I_RMS = 9650.0
TAU = 0.0782
N = 80
R2 = 1.0
LAMBDA_S = math.sqrt(2) * 150 / W
LM, LS = LAMBDA_S / 1.0, 0.002
DT = 2e-5
T_END = 0.1


def magnetizing(lam: float) -> float:
    a = abs(lam)
    i = a / LM if a <= LAMBDA_S else LAMBDA_S / LM + (a - LAMBDA_S) / LS
    return math.copysign(i, lam)


def simulate() -> list[tuple[float, float, float]]:
    lam, out = 0.0, []
    for k in range(round(T_END / DT)):
        t = k * DT
        i1 = math.sqrt(2) * I_RMS * (math.exp(-t / TAU) - math.cos(W * t)) / N
        i2 = i1 - magnetizing(lam)
        lam += R2 * i2 * DT
        out.append((t * 1000, i1, i2))
    return out


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(70, 40, 540, 230, (0, 100), (-150, 350))
    ax.frame(c, ticks(range(0, 101, 20)), ticks(range(-100, 301, 100)), "tiempo (ms)",
             "corriente secundaria (A)")
    data = simulate()
    ax.curve(c, [(t, a) for t, a, _ in data], color=MUTE, dashed=True)
    ax.curve(c, [(t, b) for t, _, b in data], color=BLUE)
    ax.label(c, 52, 300, "ideal: i1/N", MUTE)
    ax.label(c, 52, 260, "real: i2 con el núcleo saturado", BLUE)
    return c.render()
