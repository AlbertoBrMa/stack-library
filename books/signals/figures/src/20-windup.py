"""Capítulo 20: saturación del integrador en el arranque en frío, con y sin anti-windup."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import AntiWindup, Pid, thermal_run
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(640, 560)
    ax = Plot(70, 40, 530, 260, (0, 2500), (20, 65))
    ax.frame(c, ticks(range(0, 2501, 500), unit="s"), ticks(range(20, 66, 10), unit="°C"),
             "tiempo", "temperatura medida")
    power = Plot(70, 390, 530, 110, (0, 2500), (0, 11))
    power.frame(c, ticks(range(0, 2501, 500), unit="s"), ticks((0, 5, 10), unit="W"),
                "tiempo", "potencia")
    ax.function(c, lambda _t: 50.0, color=MUTE, dashed=True)
    variants: tuple[tuple[AntiWindup, str], ...] = (("ninguno", INK), ("pinza", BLUE))
    for aw, color in variants:
        run = thermal_run(Pid(2.0, 120.0, antiwindup=aw).controller(lambda _t: 50.0),
                          t_end=2500.0, dt=0.5)
        ax.curve(c, [(s[0], s[2]) for s in run[::4]], color=color)
        power.curve(c, [(s[0], s[3]) for s in run[::4]], color=color)
    ax.label(c, 700, 61.5, "PI sin protección: pico de 60,8 °C", INK)
    ax.label(c, 1100, 46, "PI con integración condicional", BLUE)
    ax.label(c, 1550, 52.5, "consigna", MUTE)
    return c.render()
