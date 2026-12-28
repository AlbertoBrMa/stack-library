"""Capítulo 19: inductancia, corriente y par de la fase A del SRM de ejemplo a 1000 rpm."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

L_MIN, L_MAX, R, V_BUS = 2e-3, 12e-3, 1.0, 24.0
RPM, I_REF, ON, OFF = 1000.0, 5.0, 26.0, 54.0


def inductance(g: float) -> float:
    g %= 90
    if g < 28:  # noqa: PLR2004
        return L_MIN
    if g < 58:  # noqa: PLR2004
        return L_MIN + (L_MAX - L_MIN) * (g - 28) / 30
    if g < 60:  # noqa: PLR2004
        return L_MAX
    return L_MAX - (L_MAX - L_MIN) * (g - 60) / 30


def slope(g: float) -> float:
    h = 1e-3
    return (inductance(g + h) - inductance(g - h)) / (2 * h) * 180 / math.pi


def simulate() -> list[tuple[float, float, float]]:
    """(ángulo, corriente, par) de una fase durante un periodo de 90°, tras otro de arranque."""
    dt, w = 1e-7, RPM * 2 * math.pi / 60
    i, up, out = 0.0, False, []
    steps = int(2 * 90 / (RPM * 6) / dt)
    for n in range(steps):
        g = (RPM * 6 * n * dt) % 90
        if ON <= g < OFF:
            up = up if abs(i - I_REF) < 0.25 else i < I_REF  # noqa: PLR2004
            v = V_BUS if up else 0.0
        else:
            v = -V_BUS if i > 0 else 0.0
        dl = slope(g)
        i = max(i + (v - R * i - i * dl * w) / inductance(g) * dt, 0.0)
        if n >= steps // 2 and n % 50 == 0:
            out.append((g, i, 0.5 * i * i * dl))
    return sorted(out)


def draw() -> str:
    c = Canvas(620, 620)
    data = simulate()
    x_ticks = ticks(range(0, 91, 15), unit="\N{DEGREE SIGN}")
    top = Plot(70, 40, 500, 120, (0, 90), (0, 14))
    top.frame(c, x_ticks, ticks([0, 6, 12]), "ángulo del rotor", "inductancia (mH)", x_grid=True)
    top.function(c, lambda g: inductance(g) * 1000, steps=360, color=INK)
    mid = Plot(70, 240, 500, 120, (0, 90), (0, 6))
    mid.frame(c, x_ticks, ticks([0, 2, 4, 6]), "ángulo del rotor", "corriente (A)", x_grid=True)
    mid.curve(c, [(g, i) for g, i, _ in data], color=BLUE)
    mid.label(c, 4, 4.6, "enciende en 26\N{DEGREE SIGN}, apaga en 54\N{DEGREE SIGN}", BLUE)
    low = Plot(70, 440, 500, 120, (0, 90), (-0.1, 0.3))
    low.frame(c, x_ticks, ticks([-0.1, 0, 0.1, 0.2, 0.3], 1), "ángulo del rotor",
              "par de la fase (N\N{MIDDLE DOT}m)", x_grid=True)
    low.curve(c, [(g, t) for g, _, t in data], color=YEL)
    low.label(c, 62, 0.08, "par negativo tras 60\N{DEGREE SIGN}", YEL)
    return c.render()
