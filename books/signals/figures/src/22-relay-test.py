"""Capítulo 22: la prueba del relé sobre el FOPDT de la planta térmica."""

from collections import deque

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

T0, T1 = 1500.0, 1800.0
SETPOINT = 50.0


def relay(t_end: float = T1, dt: float = 0.1) -> list[tuple[float, float, float]]:
    y = 50.0
    queue = deque([5.0] * round(15.0 / dt))
    out = []
    for n in range(round(t_end / dt)):
        p = 7.0 if y < SETPOINT else 3.0
        queue.append(p)
        y += dt * (25.0 + 5.0 * queue.popleft() - y) / 300.0
        out.append(((n + 1) * dt, y, p))
    return out


def draw() -> str:
    c = Canvas(640, 520)
    run = [s for s in relay() if s[0] >= T0][::5]
    temp = Plot(70, 40, 530, 220, (T0, T1), (49.25, 50.75))
    temp.frame(c, ticks(range(1500, 1801, 50), unit="s"), ticks((49.5, 50, 50.5), 1, "°C"),
               "tiempo", "temperatura (modelo)")
    temp.function(c, lambda _t: 50.0, color=MUTE, dashed=True)
    temp.curve(c, [(s[0], s[1]) for s in run], color=BLUE)
    power = Plot(70, 340, 530, 110, (T0, T1), (0, 10))
    power.frame(c, ticks(range(1500, 1801, 50), unit="s"), ticks((3, 5, 7), unit="W"),
                "tiempo", "potencia del relé")
    power.curve(c, [(s[0], s[2]) for s in run], color=INK)
    temp.label(c, 1505, 50.62, "periodo: 58,8 s; amplitud: \N{PLUS-MINUS SIGN}0,49 K", BLUE)
    return c.render()
