"""Capítulo 3: carta de Smith de 50 Ω con la antena 35 + j20 Ω marcada."""

from math import cos, pi, sin

from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas, TextStyle

WIDTH = 560
HEIGHT = 560
CX = 280.0
CY = 280.0
RADIUS = 240.0
R_VALUES = (0.5, 1.0, 2.0)
X_VALUES = (0.5, 1.0, 2.0, -0.5, -1.0, -2.0)
Z_LOAD = complex(0.7, 0.4)  # 35 + j20 Ω normalizada a 50 Ω


def to_px(u: float, v: float) -> tuple[float, float]:
    return CX + RADIUS * u, CY - RADIUS * v


def reflection(z: complex) -> complex:
    return (z - 1) / (z + 1)


def reactance_arc(x: float) -> list[list[tuple[float, float]]]:
    """Trozos de la circunferencia de reactancia x dentro del círculo unidad."""
    cu, cv, r = 1.0, 1 / x, 1 / abs(x)
    runs: list[list[tuple[float, float]]] = []
    run: list[tuple[float, float]] = []
    for k in range(721):
        t = 2 * pi * k / 720
        u, v = cu + r * cos(t), cv + r * sin(t)
        if u * u + v * v <= 1 + 1e-9:
            run.append(to_px(u, v))
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return runs


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    c.ellipse(CX, CY, RADIUS, RADIUS, fill="none", stroke=INK)
    for r in R_VALUES:
        centre = to_px(r / (r + 1), 0)
        c.ellipse(
            centre[0], centre[1], RADIUS / (r + 1), RADIUS / (r + 1), fill="none", stroke=MUTE
        )
    for x in X_VALUES:
        for run in reactance_arc(x):
            c.line(run, color=MUTE, width=THIN)
    c.line([to_px(-1, 0), to_px(1, 0)], color=MUTE, width=THIN)
    for r in R_VALUES:
        u = (r - 1) / (r + 1)
        px, py = to_px(u, 0)
        c.text(px, py - 12, f"r = {r:g}".replace(".", ","), TextStyle(size=12, color=MUTE))
    c.text(CX, CY + 16, "50 Ω", TextStyle(size=12, color=MUTE))
    gamma = reflection(Z_LOAD)
    px, py = to_px(gamma.real, gamma.imag)
    c.circle(px, py, 5, fill=BLUE)
    c.text(px + 10, py - 14, "35 + j20 Ω", TextStyle(anchor="start", size=12, color=BLUE))
    c.text(
        CX, 24, "reactancias inductivas arriba, capacitivas abajo", TextStyle(size=12, color=MUTE)
    )
    return c.render()
