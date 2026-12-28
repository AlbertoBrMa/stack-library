"""Capítulo 20: el ángulo del rotor con el despeje a 280 ms y a 300 ms."""

import cmath
import math

from figures.grid_model import OMEGA as WS
from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

H, XD, XT, XL, P = 4.0, 0.30, 0.15, 0.50, 0.8
LOST = 4.0          # rad: el rotor ya ha perdido el sincronismo
TOP = 200.0         # grados: techo de la gráfica


def _setup() -> tuple[float, float, float]:
    xe = XT + XL / 2
    vt = cmath.rect(1.0, math.asin(P * xe))
    e = vt + 1j * XD * (vt - 1.0) / (1j * xe)
    x1, x2, x3 = XD + XT, XL, XL / 2
    p_fal = abs(e) / ((x1 * x2 + x2 * x3 + x3 * x1) / x3)
    return cmath.phase(e), p_fal, abs(e) / (XD + XT + XL)


def swing(tc: float, t_end: float = 2.0, dt: float = 1e-3) -> list[tuple[float, float]]:
    d0, p_fal, p_pos = _setup()

    def f(t: float, d: float, w: float) -> tuple[float, float]:
        pe = (p_fal if t < tc else p_pos) * math.sin(d)
        return w, WS / (2 * H) * (P - pe)

    t, d, w = 0.0, d0, 0.0
    out = [(t, math.degrees(d))]
    while t < t_end and d < LOST:
        k1 = f(t, d, w)
        k2 = f(t + dt / 2, d + dt / 2 * k1[0], w + dt / 2 * k1[1])
        k3 = f(t + dt / 2, d + dt / 2 * k2[0], w + dt / 2 * k2[1])
        k4 = f(t + dt, d + dt * k3[0], w + dt * k3[1])
        d += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        w += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        t += dt
        out.append((t, math.degrees(d)))
    return out


def draw() -> str:
    _, _, p_pos = _setup()
    dmax = 180 - math.degrees(math.asin(P / p_pos))
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 2.0), (-10, TOP))
    ax.frame(c, ticks([0, 0.5, 1.0, 1.5, 2.0], 1, "s"), [(v, f"{v}°") for v in range(0, 201, 50)],
             "tiempo", "ángulo de carga δ")
    ax.curve(c, [(0, dmax), (2.0, dmax)], color=MUTE, dashed=True)
    ax.label(c, 1.55, dmax + 9, "δmax = 134,6°", MUTE)
    traces(c, ax, [
        Trace(swing(0.280), BLUE, label="despeje a 280 ms: vuelve", label_at=(0.62, 14)),
        Trace([p for p in swing(0.300) if p[1] <= TOP], YEL,
              label="despeje a 300 ms: se dispara", label_at=(0.86, 185)),
    ])
    return c.render()
