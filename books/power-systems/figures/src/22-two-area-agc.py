"""Capítulo 22: dos áreas tras perder 1000 MW en el área 1, con y sin regulación secundaria."""

import math

from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

F0, S, R, D, H, T12 = 50.0, 40_000.0, 0.05, 1.0, 4.0, 0.05
TG, TCH, TRH, FHP = 0.2, 0.3, 7.0, 0.3   # turbina de vapor con recalentamiento
BETA = 1 / R + D

type Series = list[tuple[float, float]]


def run(ki: float, t_end: float = 300.0, dt: float = 0.05) -> tuple[Series, Series]:
    """(Δf en mHz, intercambio del área 1 al área 2 en MW) frente al tiempo."""
    dp = 1000.0 / S

    def turbine(df: float, pv: float, pch: float, prh: float, pref: float) -> list[float]:
        return [(pref - df / R - pv) / TG, (pv - pch) / TCH, (pch - prh) / TRH]

    def f(x: list[float]) -> list[float]:
        df1, pv1, pch1, prh1, pr1, df2, pv2, pch2, prh2, pr2, pt = x
        pm1, pm2 = FHP * pch1 + (1 - FHP) * prh1, FHP * pch2 + (1 - FHP) * prh2
        ace1, ace2 = pt + BETA * df1, -pt + BETA * df2
        return [(pm1 - dp - pt - D * df1) / (2 * H), *turbine(df1, pv1, pch1, prh1, pr1),
                -ki * ace1, (pm2 + pt - D * df2) / (2 * H), *turbine(df2, pv2, pch2, prh2, pr2),
                -ki * ace2, 2 * math.pi * F0 * T12 * (df1 - df2)]

    x, t = [0.0] * 11, 0.0
    freq, tie = [(0.0, 0.0)], [(0.0, 0.0)]
    for _ in range(round(t_end / dt)):
        k1 = f(x)
        k2 = f([a + dt / 2 * b for a, b in zip(x, k1, strict=True)])
        k3 = f([a + dt / 2 * b for a, b in zip(x, k2, strict=True)])
        k4 = f([a + dt * b for a, b in zip(x, k3, strict=True)])
        x = [a + dt / 6 * (p + 2 * q + 2 * u + v)
             for a, p, q, u, v in zip(x, k1, k2, k3, k4, strict=True)]
        t += dt
        freq.append((t, x[0] * F0 * 1000))
        tie.append((t, x[10] * S))
    return freq, tie


def _minus(v: int) -> str:
    return f"{v}".replace("-", "\N{MINUS SIGN}")


def draw() -> str:
    c = Canvas(640, 560)
    free_f, free_tie = run(0.0)
    agc_f, agc_tie = run(0.05)
    t_ticks = ticks([0, 60, 120, 180, 240, 300], unit="s")
    top = Plot(90, 40, 510, 180, (0, 300), (-100, 20))
    top.frame(c, t_ticks, [(v, _minus(v)) for v in range(-100, 1, 50)], "tiempo",
              "desviación de frecuencia (mHz)")
    traces(c, top, [
        Trace(free_f, MUTE, dashed=True, label="sin secundaria", label_at=(200, -40)),
        Trace(agc_f, BLUE, label="con AGC (B = β)", label_at=(150, 10)),
    ])
    low = Plot(90, 320, 510, 180, (0, 300), (-800, 100))
    low.frame(c, t_ticks, [(v, _minus(v)) for v in range(-800, 1, 200)], "tiempo",
              "intercambio del área 1 al área 2 (MW)")
    traces(c, low, [
        Trace(free_tie, MUTE, dashed=True, label="sin secundaria", label_at=(200, -440)),
        Trace(agc_tie, BLUE, label="con AGC (B = β)", label_at=(150, 60)),
    ])
    return c.render()
