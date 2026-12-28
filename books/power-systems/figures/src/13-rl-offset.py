"""Capítulo 13: corriente de una falta trifásica en N1 que llega en el cero de tensión."""

import cmath
import math

from figures.grid_model import OMEGA as W
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

R, X = 1.316, 22.239                     # Ω: Thévenin de N1
U = 220e3 / math.sqrt(3)
STEPS = 1000
T_END = 0.1                              # s


def _parts(t: float) -> tuple[float, float]:
    """Componente alterna y continua (en kA) de la corriente con alfa = 0."""
    z = complex(R, X)
    fi, tau = cmath.phase(z), X / (W * R)
    amp = math.sqrt(2) * U / abs(z) / 1000
    return amp * math.sin(W * t - fi), -amp * math.sin(-fi) * math.exp(-t / tau)


def draw() -> str:
    c = Canvas(640, 330)
    p = Plot(70, 30, 540, 230, (0, T_END * 1000), (-10, 16))
    p.frame(c, ticks([0, 20, 40, 60, 80, 100]), ticks([-8, -4, 0, 4, 8, 12, 16]),
            "tiempo (ms)", "corriente (kA)")
    times = [T_END * k / STEPS for k in range(STEPS + 1)]
    amp = math.sqrt(2) * U / abs(complex(R, X)) / 1000
    for sign in (1, -1):
        p.curve(c, [(0, sign * amp), (T_END * 1000, sign * amp)], color=MUTE, dashed=True)
    p.curve(c, [(t * 1000, _parts(t)[1]) for t in times], color=YEL, dashed=True)
    p.curve(c, [(t * 1000, sum(_parts(t))) for t in times], color=BLUE)
    p.label(c, 12, 14.8, "pico de 14,8 kA", BLUE)
    p.label(c, 66, 5.2, "componente continua (τ = 54 ms)", YEL)
    p.label(c, 66, -9.0, "±8,06 kA: la alterna sola", MUTE)
    return c.render()
