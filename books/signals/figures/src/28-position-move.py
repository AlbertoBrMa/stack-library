"""Capítulo 28: el eje de salida a 90 grados con el perfil trapezoidal, simulado con control.h."""

from figures.plot_axes import Plot, ticks
from figures.sig_realworld import Motor, Trace, traces
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

D_MAX, KP64, KI64, KW, RI = 760, 992, 72, 1169, 156
V_MAX8, A_MAX8, TARGET = 20480, 256, 93850
STEP = 3.14159265358979 / 1000      # rad/s por cuenta/ms

type Series = list[tuple[float, float]]


def clamp(x: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, x))


class Control:
    """Las cuentas enteras de `control_ms` en modo posición, como en el C del capítulo."""

    def __init__(self) -> None:
        self.p8 = self.v8 = self.i64 = self.last = self.u = 0

    def profile(self) -> int:
        rest = TARGET * 256 - self.p8
        sign = 1 if rest >= 0 else -1
        v = self.v8 * sign
        brake = v * v // (2 * A_MAX8) if v > 0 else 0
        v = clamp(v - A_MAX8 if rest * sign <= brake + v else v + A_MAX8, 0, V_MAX8)
        if rest * sign <= v:
            self.p8, self.v8 = TARGET * 256, 0
        else:
            self.p8, self.v8 = self.p8 + v * sign, v * sign
        return self.v8

    def step(self, counts: int) -> int:
        w, self.last = counts - self.last, counts
        ref8 = self.profile() + ((self.p8 - counts * 256) >> 5)
        e8 = ref8 - w * 256
        bemf = (w * KW) >> 8
        lo, hi = clamp(bemf - RI, -D_MAX, D_MAX), clamp(bemf + RI, -D_MAX, D_MAX)
        v64 = 64 * ((ref8 * KW) >> 16) + ((KP64 * e8) >> 8) + self.i64
        u64 = clamp(v64, 64 * lo, 64 * hi)
        di = (KI64 * e8) >> 8
        if v64 == u64 or (v64 > u64) != (di > 0):
            self.i64 = clamp(self.i64 + di, -64 * D_MAX, 64 * D_MAX)
        u = u64 // 64 if u64 >= 0 else -((-u64) // 64)
        if (u > 0 > self.u) or (u < 0 < self.u):
            u = 0
        self.u = u
        return u


def simulate() -> tuple[Series, Series, Series, Series]:
    m, ctl = Motor(), Control()
    ref: Series = []
    real: Series = []
    error: Series = []
    current: Series = []
    for k in range(1400):
        n = m.counts()
        u = ctl.step(n)
        m.advance(u * 12 / 800, 1e-3)
        ref.append((k, ctl.v8 / 256 * STEP * 1000))
        real.append((k, m.w))
        error.append((k, ctl.p8 / 256 - n))
        current.append((k, m.i * 1000))
    return ref, real, error, current


def draw() -> str:
    c = Canvas(640, 640)
    top = Plot(80, 30, 520, 170, (0, 1400), (0, 300))
    mid = Plot(80, 260, 520, 130, (0, 1400), (-40, 120))
    low = Plot(80, 450, 520, 130, (0, 1400), (-600, 600))
    times = ticks(range(0, 1401, 200), unit="ms")
    top.frame(c, times, ticks(range(0, 301, 100), unit="rad/s"), "tiempo", "velocidad del motor")
    mid.frame(c, times, ticks(range(-40, 121, 40)), "tiempo", "error de seguimiento (cuentas)")
    low.frame(c, times, ticks(range(-600, 601, 300), unit="mA"), "tiempo", "corriente")
    ref, real, error, current = simulate()
    traces(c, top, [
        Trace(ref, INK, "perfil", (500, 270), dashed=True),
        Trace(real, BLUE, "real", (1250, 120)),
    ])
    traces(c, mid, [Trace(error, BLUE, "consigna menos encoder", (500, 90))])
    low.curve(c, [(0, 540), (1400, 540)], color=YEL, dashed=True)
    low.curve(c, [(0, -540), (1400, -540)], color=YEL, dashed=True)
    traces(c, low, [Trace(current, BLUE, "corriente del motor", (500, 300))])
    low.note(c, 1395, 480, "límite de la reductora", color=YEL, anchor="end")
    return c.render()
