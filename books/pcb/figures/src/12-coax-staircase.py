"""Capítulo 12: generador de 50 Ω con dos metros de coaxial abierto, visto en los dos extremos."""

import math

from figures.pcb_signal import Line, bounce
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

LONG = Line(vs=2.0, rs=50, z0=50, td=10.1, rl=math.inf, tr=10.0)
SHORT = Line(vs=2.0, rs=50, z0=50, td=1.0, rl=math.inf, tr=10.0)


def draw() -> str:
    c = Canvas(640, 300)
    p = Plot(70, 40, 520, 180, (0, 60), (0, 2.4))
    p.frame(c, ticks(range(0, 61, 10)), ticks([0, 0.5, 1, 1.5, 2], 1), "tiempo (ns)", "V",
            tick_gap=18, y_label_at=(-40, -16))
    p.function(c, lambda t: bounce(SHORT, t, end="near"), color=MUTE, dashed=True)
    p.function(c, lambda t: bounce(LONG, t, end="near"), color=BLUE, steps=600)
    p.function(c, lambda t: bounce(LONG, t, end="far"), color=YEL, steps=600)
    p.note(c, 32, 1.42, "entrada: se queda en 1 V", color=BLUE)
    p.note(c, 32, 1.22, "hasta que vuelve el reflejo", color=BLUE)
    p.note(c, 31, 2.22, "extremo abierto: 2 V tras 10 ns", color=YEL)
    p.note(c, 5.5, 2.22, "cable de 20 cm", color=MUTE, anchor="start")
    return c.render()
