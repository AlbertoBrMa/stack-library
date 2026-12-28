"""Capítulo 14: par y corriente frente a velocidad del motor de referencia, con un ventilador."""

from figures.mach_induction import InductionMotor
from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

M = InductionMotor()
RPMS = [k * 1499.0 / 300 for k in range(301)]
RIGHT = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def fan(n: float) -> float:
    return 26.0 * (n / 1450) ** 2


def draw() -> str:
    c = Canvas(660, 380)
    ax = Plot(80, 40, 500, 260, (0, 1500), (0, 90))
    amps = Plot(80, 40, 500, 260, (0, 1500), (0, 50))
    ax.frame(c, ticks(range(0, 1501, 300)), ticks(range(0, 91, 15)), "velocidad (rpm)",
             "par (N·m)")
    for value in range(0, 51, 10):
        c.text(amps.right + 8, amps.y(value), f"{value} A", RIGHT)
    ax.curve(c, [(n, M.torque(M.slip_at_rpm(n))) for n in RPMS], color=BLUE)
    amps.curve(c, [(n, abs(M.currents(M.slip_at_rpm(n))[0])) for n in RPMS], color=MUTE)
    ax.function(c, fan, color=YEL)
    ax.curve(c, [(0, 27.7), (1500, 27.7)], color=MUTE, dashed=True)
    x, y = ax.px(1451, 26.0)
    c.circle(x, y, 4, fill=BG, stroke=INK)
    ax.label(c, 1030, 87, "par máximo 81,8 N·m", BLUE)
    ax.label(c, 20, 47, "arranque 42,5 N·m", BLUE)
    ax.label(c, 240, 77, "corriente (eje derecho)", MUTE)
    ax.label(c, 760, 12, "ventilador", YEL)
    ax.label(c, 1150, 33, "nominal", MUTE)
    return c.render()
