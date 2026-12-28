"""Capítulo 25: el par del FOC indirecto con τr bien y mal estimada."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

W = 2 * math.pi * 50
P = 2
LM = 75.0 / W
LR = LM + 2.2 / W
TR = LR / 1.1
ISD, ISQ = 4.0237, 9.8837
T_STEP, T_SHOW = 1.2, 1.1


def run(k_rr: float) -> list[tuple[float, float]]:
    tr_real = LR / (k_rr * 1.1)
    psd = psq = 0.0
    dt = 1e-3
    out = []
    for n in range(2001):
        t = n * dt
        isq = ISQ if t >= T_STEP else 0.0
        wsl = isq / (TR * ISD)
        if t >= T_SHOW:
            out.append((t, 1.5 * P * LM / LR * (psd * isq - psq * ISD)))
        for _ in range(10):
            h = dt / 10
            d1 = (LM * ISD - psd) / tr_real + wsl * psq
            d2 = (LM * isq - psq) / tr_real - wsl * psd
            psd, psq = psd + h * d1, psq + h * d2
    return out


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 40, 530, 250, (1.1, 2.0), (0, 40))
    ax.frame(c, ticks([1.1, 1.2, 1.4, 1.6, 1.8, 2.0], digits=1, unit=" s"),
             ticks(range(0, 41, 10)), "tiempo", "par (N·m)")
    ax.function(c, lambda _t: 27.67, color=MUTE, dashed=True)
    ax.curve(c, run(1.0), color=INK)
    ax.curve(c, run(1.3), color=YEL)
    ax.curve(c, run(1 / 1.3), color=BLUE)
    ax.label(c, 1.55, 35.5, "rotor un 30 % más resistente: 32,8 N·m", YEL)
    ax.label(c, 1.62, 29.6, "modelo correcto: 27,7 N·m", INK)
    ax.label(c, 1.55, 16.5, "rotor un 30 % menos resistente: 22,5 N·m", BLUE)
    ax.label(c, 1.12, 5, "magnetizado, sin par", MUTE)
    return c.render()
