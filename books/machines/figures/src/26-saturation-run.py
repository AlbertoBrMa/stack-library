"""Capítulo 26: el ensayo de saturación del simulador (consigna de 300 y luego de 100 rad/s)."""

import math

from figures.mach_foc import Pmsm, PmsmState, pmsm_step
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, Tone
from figures.svg import Canvas

TS, SUB, VDC = 1e-4, 10, 12.0
T_DOWN = 0.2


class Pi:
    def __init__(self, kp: float, ki: float, limit: float) -> None:
        self.kp, self.ki, self.limit, self.integral = kp, ki, limit, 0.0

    def step(self, error: float, dt: float) -> float:
        candidate = self.integral + self.ki * error * dt
        u = self.kp * error + candidate
        if abs(u) <= self.limit:
            self.integral = candidate
            return u
        return max(-self.limit, min(self.limit, self.kp * error + self.integral))


def limit_hexagon(va: float, vb: float) -> tuple[float, float, bool]:
    phases = (va, -va / 2 + math.sqrt(3) / 2 * vb, -va / 2 - math.sqrt(3) / 2 * vb)
    spread = max(phases) - min(phases)
    if spread <= VDC:
        return va, vb, False
    return va * VDC / spread, vb * VDC / spread, True


def run() -> list[tuple[float, float, float, bool]]:
    m, s = Pmsm(), PmsmState()
    vmax = VDC / math.sqrt(3)
    pid, piq = Pi(m.ls * 2000, m.rs * 2000, vmax), Pi(m.ls * 2000, m.rs * 2000, vmax)
    kpw = m.j * 200 / m.kt
    piw = Pi(kpw, kpw * 50, 1.0)
    iq_ref = 0.0
    out = []
    for n in range(4000):
        t = n * TS
        if n % 10 == 0:
            iq_ref = piw.step((300.0 if t < T_DOWN else 100.0) - s.w, 10 * TS)
        we = m.pairs * s.w
        vd = pid.step(-s.id, TS) - we * m.ls * s.iq
        vq = piq.step(iq_ref - s.iq, TS) + we * (m.ls * s.id + m.lam)
        # El hexágono no depende del ángulo en esta forma: se aplica en ejes fijos girados.
        th = m.pairs * s.theta
        va, vb = vd * math.cos(th) - vq * math.sin(th), vd * math.sin(th) + vq * math.cos(th)
        va, vb, sat = limit_hexagon(va, vb)
        vd, vq = va * math.cos(th) + vb * math.sin(th), -va * math.sin(th) + vb * math.cos(th)
        out.append((t, s.w, s.iq, sat))
        for _ in range(SUB):
            s = pmsm_step(m, s, vd, vq, 0.0, TS / SUB)
    return out


def draw() -> str:
    data = run()
    c = Canvas(640, 560)
    top = Plot(70, 40, 530, 200, (0, 0.4), (0, 320))
    bottom = Plot(70, 320, 530, 170, (0, 0.4), (-1.2, 1.2))
    sat = [t for t, _, _, s in data if s]
    for ax in (top, bottom):
        c.rect(ax.x(sat[0]), ax.top, ax.x(sat[-1]) - ax.x(sat[0]), ax.height,
               tone=Tone(BLUE_BG, BLUE_BG), radius=0, width=0)
    xt = ticks([0, 0.1, 0.2, 0.3, 0.4], digits=1, unit=" s")
    top.frame(c, xt, ticks(range(0, 301, 100)), "tiempo", "velocidad (rad/s)")
    top.function(c, lambda t: 300.0 if t < T_DOWN else 100.0, color=MUTE, dashed=True)
    top.curve(c, [(t, w) for t, w, _, _ in data], color=INK)
    top.label(c, 0.03, 260, "consigna 300 rad/s", MUTE)
    top.label(c, 0.06, 200, "223 rad/s: se acaba la tensión", INK)
    top.label(c, 0.25, 140, "baja a 100 con un bajón a 89", INK)
    bottom.frame(c, xt, ticks([-1, -0.5, 0, 0.5, 1], digits=1), "tiempo",
                 "iq (A), media de cada milisegundo")
    averaged = [(data[k][0], sum(x[2] for x in data[k:k + 10]) / 10)
                for k in range(0, len(data), 10)]
    bottom.curve(c, averaged, color=BLUE)
    bottom.label(c, 0.05, 0.55, "inversor saturado", BLUE)
    bottom.label(c, 0.23, -0.95, "frena con \N{MINUS SIGN}1 A", BLUE)
    return c.render()
