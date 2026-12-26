"""Capítulo 24: la potencia en reposo con PI, con derivada sin filtrar y con N = 5."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import Pid, thermal_loop
from figures.sig_realworld import Trace, traces
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

START, END = 2000.0, 2300.0


def window(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(t, u) for t, u in points if START <= t <= END]


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 520, 220, (START, END), (0, 14))
    ax.frame(c, ticks(range(2000, 2301, 50), unit="s"), ticks(range(0, 15, 2), unit="W"),
             "tiempo", "potencia del calefactor")
    pi = thermal_loop(Pid(2, 120, ts=1), lambda _t: 60, END)[2]
    raw = thermal_loop(Pid(2, 120, ts=1, td=15, n=1e9), lambda _t: 60, END)[2]
    filt = thermal_loop(Pid(2, 120, ts=1, td=15, n=5), lambda _t: 60, END)[2]
    traces(c, ax, [
        Trace(window(raw), YEL, "PID sin filtro", (2005, 13)),
        Trace(window(filt), BLUE, "PID, N = 5", (2110, 13)),
        Trace(window(pi), INK, "PI", (2210, 13)),
    ])
    return c.render()
