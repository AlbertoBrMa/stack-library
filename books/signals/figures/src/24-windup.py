"""Capítulo 24: arranque de 25 a 60 °C con el actuador saturado, sin anti-windup y con pinza."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import Pid, thermal_loop
from figures.sig_realworld import Trace, decimate, traces
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

END = 1500.0


def draw() -> str:
    c = Canvas(640, 560)
    top = Plot(80, 40, 520, 210, (0, END), (20, 75))
    low = Plot(80, 340, 520, 150, (0, END), (0, 12))
    times = ticks(range(0, 1501, 300), unit="s")
    degrees = ticks(range(20, 76, 10), unit="\N{DEGREE SIGN}C")
    top.frame(c, times, degrees, "tiempo", "temperatura del NTC")
    low.frame(c, times, ticks(range(0, 13, 4), unit="W"), "tiempo", "potencia del calefactor")
    free = thermal_loop(Pid(2, 120, ts=1, antiwindup="ninguno"), lambda _t: 60, END)
    clamp = thermal_loop(Pid(2, 120, ts=1, antiwindup="pinza"), lambda _t: 60, END)
    top.curve(c, [(0, 60), (END, 60)], color=MUTE, dashed=True)
    traces(c, top, [
        Trace(decimate(free[0], 5), YEL, "sin anti-windup", (420, 71)),
        Trace(decimate(clamp[0], 5), BLUE, "pinza", (1100, 57)),
    ])
    top.label(c, 20, 63, "consigna", MUTE)
    traces(c, low, [
        Trace(decimate(free[2], 10), YEL, "sin anti-windup", (700, 11)),
        Trace(decimate(clamp[2], 10), BLUE, "pinza", (1100, 5.5)),
    ])
    return c.render()
