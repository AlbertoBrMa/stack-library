"""Capítulo 22: tres sintonías de la planta térmica ante un escalón y un ventilador."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import Pid, thermal_run
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

STEP_AT = 100.0
SETPOINT = 50.0


def ref(t: float) -> float:
    return 48.0 if t < STEP_AT else SETPOINT


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 3000), (48, 51))
    ax.frame(c, ticks(range(0, 3001, 500), unit="s"),
             ticks((48, 48.5, 49, 49.5, 50, 50.5, 51), unit="°C"), "tiempo", "temperatura medida")
    ax.curve(c, [(0, 48), (100, 48), (100, 50), (3000, 50)], color=MUTE, dashed=True)
    designs = (
        (Pid(0.6 * 6.41, 58.8 / 2, 58.8 / 8, i0=4.6), INK, "Ziegler y Nichols, PID", 50.8),
        (Pid(2.0, 120.0, i0=4.6), BLUE, "SIMC, PI", 50.55),
        (Pid(1.0, 300.0, i0=4.6), YEL, "lambda 3\N{GREEK SMALL LETTER THETA}, PI", 48.35),
    )
    for pid, color, text, y in designs:
        run = thermal_run(pid.controller(ref), t_end=3000.0, dt=0.5, t0=48.0, change=(1500.0, 3.5))
        ax.curve(c, [(s[0], s[2]) for s in run[::4]], color=color)
        ax.label(c, 520 if y > SETPOINT else 1650, y, text, color)
    ax.note(c, 1500, 48.12, "ventilador", color=MUTE, anchor="middle")
    return c.render()
