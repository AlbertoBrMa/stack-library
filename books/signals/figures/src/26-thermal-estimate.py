"""Capítulo 26: el observador estima el disipador durante el arranque de 25 a 60 °C."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import T_AMB, Pid, Thermal
from figures.sig_realworld import Trace, traces
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

END = 400
A11, A21, A22 = 0.996672, 0.064384, 0.935507
B1, B2, L1, L2 = 0.0166389, 0.0005428, 0.1452, 0.1322

type Series = list[tuple[float, float]]


def simulate() -> tuple[Series, Series, Series]:
    q, pid = Thermal(), Pid(2, 120, ts=1)
    xd = xs = 0.0
    sink, ntc, est = [(0.0, q.td)], [(0.0, q.ts)], [(0.0, T_AMB)]
    for k in range(1, END + 1):
        y = q.measured()
        p = pid.step(60, y)
        e = (y - T_AMB) - xs
        xd, xs = A11 * xd + B1 * p + L1 * e, A21 * xd + A22 * xs + B2 * p + L2 * e
        q.advance(p, 1)
        sink.append((k, q.td))
        ntc.append((k, q.ts))
        est.append((k, xd + T_AMB))
    return sink, ntc, est


def minus(a: Series, b: Series) -> Series:
    return [(t, x - y) for (t, x), (_, y) in zip(a, b, strict=True)]


def draw() -> str:
    c = Canvas(640, 560)
    top = Plot(80, 40, 520, 230, (0, END), (20, 65))
    low = Plot(80, 360, 520, 130, (0, END), (-3, 1))
    times = ticks(range(0, END + 1, 50), unit="s")
    top.frame(c, times, ticks(range(20, 66, 10), unit="\N{DEGREE SIGN}C"), "tiempo", "temperatura")
    low.frame(c, times, ticks(range(-3, 2), unit="K"), "tiempo", "diferencia con el disipador")
    sink, ntc, est = simulate()
    traces(c, top, [
        Trace(sink, YEL, "disipador real", (150, 56)),
        Trace(ntc, INK, "NTC (medida)", (250, 44)),
        Trace(est, BLUE, "estimación", (40, 50), dashed=True),
    ])
    low.curve(c, [(0, 0), (END, 0)], color=MUTE, dashed=True)
    traces(c, low, [
        Trace(minus(ntc, sink), INK, "NTC", (300, -2.2)),
        Trace(minus(est, sink), BLUE, "estimación", (300, 0.6)),
    ])
    return c.render()
