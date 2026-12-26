"""Capítulo 21: el margen de retardo del PI de referencia sobre el FOPDT."""

from collections import deque

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas


def simulate(extra: float, t_end: float = 1500.0, dt: float = 0.5) -> list[tuple[float, float]]:
    queue = deque([0.0] * round((15.0 + extra) / dt))
    y = integral = 0.0
    out = []
    for k in range(round(t_end / dt)):
        e = 1.0 - y
        queue.append(2.0 * e + integral)
        integral += 2.0 * dt / 120.0 * e
        y += dt * (5.0 * queue.popleft() - y) / 300.0
        out.append((k * dt, y))
    return out


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 1500), (0, 3))
    ax.frame(c, ticks(range(0, 1501, 250), unit="s"), ticks((0, 0.5, 1, 1.5, 2, 2.5, 3), 1),
             "tiempo", "salida (escalón unitario)")
    for extra, color in ((0.0, BLUE), (20.0, YEL), (27.0, INK)):
        ax.curve(c, simulate(extra)[::2], color=color)
    ax.function(c, lambda _t: 1.0, color=MUTE, dashed=True)
    ax.label(c, 1050, 0.75, "sin retardo extra", BLUE)
    ax.label(c, 1050, 0.45, "20 s de retardo extra", YEL)
    ax.label(c, 1050, 0.15, "27 s: la oscilación crece", INK)
    return c.render()
