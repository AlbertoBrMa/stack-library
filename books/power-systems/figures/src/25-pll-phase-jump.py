"""Capítulo 25: el SRF-PLL ante un hueco al 50 % con un salto de fase de 30°."""

import math

from figures.grid_model import F_HZ
from figures.grid_model import OMEGA as W0
from figures.grid_renewables import shade
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

TS = 1e-4
STEPS = 4000
JUMP_AT = 0.2       # s: hueco y salto de fase
DIP_END = 0.35      # s: vuelve la tensión
TIME_TICKS = ticks([0.0, 0.1, 0.2, 0.3, 0.4], 1, " s")


def _wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def simulate() -> list[tuple[float, float, float]]:
    """(t, error de ángulo en grados, frecuencia estimada en Hz), como en el capítulo."""
    kp, ki = 2 * 0.7 * 100.0, 100.0**2
    theta, integral = math.radians(-60), 0.0
    out = []
    for k in range(STEPS):
        t = k * TS
        jump = math.radians(30) if t >= JUMP_AT else 0.0
        amp = 0.5 if JUMP_AT <= t < DIP_END else 1.0
        th = W0 * t + jump
        va, vb, vc = (amp * math.cos(th - i * 2 * math.pi / 3) for i in range(3))
        alfa, beta = (2 * va - vb - vc) / 3, (vb - vc) / math.sqrt(3)
        vq = -alfa * math.sin(theta) + beta * math.cos(theta)
        integral += ki * vq * TS
        w = W0 + kp * vq + integral
        theta += w * TS
        error = math.degrees(_wrap(W0 * (t + TS) + jump - theta))
        out.append((t + TS, error, w / (2 * math.pi)))
    return out


def draw() -> str:
    data = simulate()[::8]
    c = Canvas(640, 520)
    top = Plot(90, 40, 500, 170, (0.0, 0.4), (-30.0, 70.0))
    shade(c, top, 0.2, 0.35, "hueco al 50 %")
    top.frame(c, TIME_TICKS, ticks([-30.0, 0.0, 30.0, 60.0], 0, "°"), "",
              "error de ángulo del PLL")
    top.curve(c, [(t, e) for t, e, _ in data], color=BLUE)
    top.label(c, 0.215, -18.0, "salto de fase de 30° a los 0,2 s", INK)
    bottom = Plot(90, 300, 500, 160, (0.0, 0.4), (44.0, 60.0))
    shade(c, bottom, 0.2, 0.35)
    bottom.frame(c, TIME_TICKS, ticks([44.0, 47.0, 50.0, 53.0, 56.0], 0, " Hz"), "tiempo",
                 f"frecuencia estimada por el PLL (la de la red es siempre {F_HZ:g} Hz)")
    bottom.curve(c, [(t, f) for t, _, f in data], color=BLUE)
    bottom.label(c, 0.235, 55.0, "pico de casi 6 Hz", INK)
    bottom.note(c, 0.012, 58.8, "se sale de la gráfica al arrancar", color=MUTE)
    return c.render()
