"""Capítulo 27: dos averías con el horno a 60 °C y cómo las ve la innovación del observador."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import P_HEATER, T_AMB, Pid, Thermal
from figures.sig_realworld import Trace, traces
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

START, FAULT, END = 1400, 1500, 1700
A11, A21, A22 = 0.996672, 0.064384, 0.935507
B1, B2, L1, L2 = 0.0166389, 0.0005428, 0.1452, 0.1322
LIMIT, WAIT = 0.5, 60

type Series = list[tuple[float, float]]


def run(fault: str) -> tuple[Series, Series, float]:
    """Disipador e innovación desde START; devuelve también el instante de la alarma."""
    q, pid = Thermal(), Pid(2, 120, ts=1)
    xd = xs = 0.0
    p, bad, alarm = 0.0, 0, -1.0
    sink: Series = []
    innov: Series = []
    for k in range(END + 1):
        y = q.measured()
        e = (y - T_AMB) - xs
        xd, xs = A11 * xd + B1 * p + L1 * e, A21 * xd + A22 * xs + B2 * p + L2 * e
        bad = bad + 1 if abs(e) > LIMIT else 0
        if bad >= WAIT and alarm < 0:
            alarm = k
        p = 0.0 if alarm >= 0 else pid.step(60, y)
        real = p
        if k >= FAULT:
            real = P_HEATER if fault == "corto" else 0.0
        q.advance(real, 1)
        if k >= START:
            sink.append((k, q.td))
            innov.append((k, e))
    return sink, innov, alarm


def draw() -> str:
    c = Canvas(640, 560)
    top = Plot(80, 40, 520, 210, (START, END), (40, 80))
    low = Plot(80, 340, 520, 150, (START, END), (-1.5, 3))
    times = ticks(range(START, END + 1, 50), unit="s")
    top.frame(c, times, ticks(range(40, 81, 10), unit="\N{DEGREE SIGN}C"), "tiempo", "disipador")
    low.frame(c, times, ticks([-1, -0.5, 0, 0.5, 1, 2, 3], unit="K"), "tiempo", "innovación")
    open_sink, open_innov, open_alarm = run("abierto")
    short_sink, short_innov, short_alarm = run("corto")
    traces(c, top, [
        Trace(short_sink, YEL, "MOSFET en corto", (1410, 67)),
        Trace(open_sink, BLUE, "calefactor abierto", (1410, 53)),
    ])
    for band in (LIMIT, -LIMIT):
        low.curve(c, [(START, band), (END, band)], color=MUTE, dashed=True)
    traces(c, low, [
        Trace(short_innov, YEL, "en corto", (1410, 2.2)),
        Trace(open_innov, BLUE, "abierto", (1410, -1.1)),
    ])
    for alarm, color in ((open_alarm, BLUE), (short_alarm, YEL)):
        top.curve(c, [(alarm, 40), (alarm, 80)], color=color, dashed=True)
        low.curve(c, [(alarm, -1.5), (alarm, 3)], color=color, dashed=True)
    top.note(c, FAULT + 2, 78, "avería", color=MUTE)
    top.curve(c, [(FAULT, 40), (FAULT, 80)], color=MUTE)
    top.note(c, max(open_alarm, short_alarm) + 3, 42, "alarmas", color=MUTE)
    return c.render()
