"""Capítulo 18: lazo abierto frente a lazo cerrado, con un ventilador a los 1500 s."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import P_HEATER, RTH, thermal_run
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

FAN = (1500.0, 3.5)
D_OPEN = 25 / (RTH * P_HEATER)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 3000), (20, 55))
    ax.frame(c, ticks(range(0, 3001, 500), unit="s"), ticks(range(20, 56, 5), unit="°C"),
             "tiempo", "temperatura del disipador")
    ax.function(c, lambda _t: 50.0, color=MUTE, dashed=True)
    opened = thermal_run(lambda _m, _mem: D_OPEN * P_HEATER, t_end=3000, dt=1.0, change=FAN)
    closed = thermal_run(lambda m, _mem: 20 * (50 - m), t_end=3000, dt=1.0, change=FAN)
    ax.curve(c, [(s[0], s[1]) for s in opened], color=INK)
    ax.curve(c, [(s[0], s[1]) for s in closed], color=BLUE)
    ax.label(c, 2100, 52.5, "consigna 50 °C", MUTE)
    ax.label(c, 1650, 45, "lazo abierto, 34,7 %", INK)
    ax.label(c, 380, 39, "lazo cerrado, Kp = 20 W/K", BLUE)
    ax.note(c, 1500, 24, "se enciende el ventilador", color=MUTE, anchor="middle")
    c.line([ax.px(1500, 26), ax.px(1500, 54)], color=MUTE, width=1.0, dashed=True)
    return c.render()
