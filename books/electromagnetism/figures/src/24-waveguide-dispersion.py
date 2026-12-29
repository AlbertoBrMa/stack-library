"""Capítulo 24: constante de fase de los primeros modos de la guía WR-90."""

import math

from figures.em_model_constants import C0
from figures.em_model_waves import WR90_BAND, guide_beta, waveguide_cutoff
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

F_MAX_GHZ = 20.0
BETA_MAX = 450.0
MODES = [((1, 0), "TE10", BLUE), ((2, 0), "TE20", YEL), ((0, 1), "TE01", INK)]
STEPS = 600
GHZ = 1e9


def light_line(f_ghz: float) -> float:
    return 2 * math.pi * f_ghz * GHZ / C0


def draw() -> str:
    c = Canvas(640, 350)
    p = Plot(70, 30, 520, 250, (0, F_MAX_GHZ), (0, BETA_MAX))
    lo, hi = (f / GHZ for f in WR90_BAND)
    c.polygon([(p.x(lo), p.top), (p.x(hi), p.top), (p.x(hi), p.bottom), (p.x(lo), p.bottom)],
              fill=BLUE_BG)
    p.frame(c, ticks(range(0, 21, 4), unit="GHz"), ticks(range(0, 451, 100)), "frecuencia",
            "β (rad/m)", tick_gap=18, y_label_at=(-50, -16))
    p.function(c, light_line, color=MUTE, dashed=True)
    for (m, n), name, color in MODES:
        fc = waveguide_cutoff(m, n) / GHZ
        fs = [fc + (F_MAX_GHZ - fc) * (k / STEPS) ** 2 for k in range(STEPS + 1)]
        p.curve(c, [(f, guide_beta(f * GHZ, fc * GHZ)) for f in fs], color=color)
        p.label(c, fc + 0.15, 22, name, color=color)
    p.label(c, 1.0, light_line(3.0) + 40, "línea de la luz", color=MUTE)
    p.note(c, (lo + hi) / 2, BETA_MAX - 20, "banda recomendada", color=BLUE, anchor="middle")
    return c.render()
