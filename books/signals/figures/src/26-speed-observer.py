"""Capítulo 26: velocidad del motor a pocas vueltas, por diferencias y con el observador."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_realworld import COUNTS, D_M, J_M, K_M, TF_M, Motor, Trace, traces
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

T = 1e-3
START, END = 1000, 1100
Q = 0.1                          # polos del error en p = 0,9
L1, L3 = 3 * Q, Q**3 * J_M / T**2
C = T * T / (2 * J_M)
L2 = (3 * Q * Q - C * L3) / T
STEP = 2 * math.pi / COUNTS

type Series = list[tuple[float, float]]


def simulate() -> tuple[Series, Series, Series, float]:
    m, seed = Motor(), 1
    th = w = d = 0.0
    before = 0
    real: Series = []
    diff: Series = []
    est: Series = []
    for k in range(END):
        m.advance(1.5, T, load=0.2)
        n = m.counts()
        w_diff, before = (n - before) * STEP / T, n
        seed = (seed * 1103515245 + 12345) % 2**32      # el mismo ruido que en C
        noise = ((seed >> 16) % 2001 - 1000) / 1000
        torque = K_M * (m.i + 0.01 * noise) - 0.7 * TF_M * math.tanh(w / 2) - D_M * w
        e = (n + 0.5) * STEP - th
        total = torque + d
        th, w, d = th + T * w + C * total + L1 * e, w + T / J_M * total + L2 * e, d + L3 * e
        if k >= START:
            real.append((k, m.w))
            diff += [(max(k - 1, START), w_diff), (k, w_diff)]
            est.append((k, w))
    return real, diff, est, real[-1][1]


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 520, 220, (START, END), (28, 38))
    ax.frame(c, ticks(range(START, END + 1, 20), unit="ms"), ticks(range(28, 39, 2), unit="rad/s"),
             "tiempo", "velocidad del motor")
    real, diff, est, w = simulate()
    traces(c, ax, [
        Trace(diff, YEL, "diferencias del encoder", (1002, 37)),
        Trace(real, INK, "real", (1070, 30.5)),
        Trace(est, BLUE, "observador de tres estados", (1002, 29.5), dashed=True),
    ])
    ax.note(c, 1098, 37.3, f"dos estados: {w + 26.8:.0f} rad/s \N{UPWARDS ARROW}", anchor="end")
    return c.render()
