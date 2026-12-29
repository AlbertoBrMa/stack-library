"""Capítulo 2: coordenadas cilíndricas y esféricas de un punto P, con sus vectores unitarios."""

import math
from typing import Final

from figures.em_vectors import Oblique, Vec3, arc_arrow, arrow3, axes3, circle_points, label3, path3
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 520.0
RHO_SYM: Final = "\N{GREEK SMALL LETTER RHO}"
PANEL_H: Final = 320.0
SCALE: Final = 70.0
AXIS: Final = 2.9
PHI: Final = math.radians(60)      # azimut de P: entre x (hacia el lector) e y (a la derecha)
RHO: Final = 2.0
HEIGHT_Z: Final = 1.6
R: Final = 2.4
THETA: Final = math.radians(50)
UNIT: Final = 0.9                  # longitud de los vectores unitarios dibujados
X_AXIS: Final = (1.0, 0.0, 0.0)
Y_AXIS: Final = (0.0, 1.0, 0.0)
Z_AXIS: Final = (0.0, 0.0, 1.0)
ORIGIN: Final = (0.0, 0.0, 0.0)


def along(p: Vec3, u: Vec3, k: float) -> Vec3:
    return (p[0] + k * u[0], p[1] + k * u[1], p[2] + k * u[2])


def title(c: Canvas, top: float, text: str) -> None:
    c.text(12, top + 16, text, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))


def cylindrical(c: Canvas, top: float) -> None:
    title(c, top, f"cilíndricas ({RHO_SYM}, φ, z)")
    proj = Oblique((170.0, top + 230.0), SCALE)
    axes3(c, proj, AXIS)
    cp, sp = math.cos(PHI), math.sin(PHI)
    rho_u, phi_u = (cp, sp, 0.0), (-sp, cp, 0.0)
    foot = (RHO * cp, RHO * sp, 0.0)
    p = (foot[0], foot[1], HEIGHT_Z)
    for z in (0.0, HEIGHT_Z):
        path3(c, proj, circle_points((0.0, 0.0, z), X_AXIS, Y_AXIS, RHO, 0, 2 * math.pi),
              color=MUTE, width=1.0, dashed=True)
    path3(c, proj, [ORIGIN, foot], color=YEL)
    path3(c, proj, [foot, p], color=MUTE, dashed=True)
    arc_arrow(c, proj, circle_points(ORIGIN, X_AXIS, Y_AXIS, 0.8, 0.0, PHI), color=YEL)
    label3(c, proj, along(foot, rho_u, -RHO * 0.6), RHO_SYM, offset=(0, 14), color=YEL)
    label3(c, proj, (1.0, 0.75, 0.0), "φ", offset=(0, 12), color=YEL)
    label3(c, proj, along(foot, Z_AXIS, HEIGHT_Z / 2), "z", offset=(10, 0), color=MUTE)
    for u, name in ((rho_u, f"{RHO_SYM}̂"), (phi_u, "φ̂"), (Z_AXIS, "ẑ")):
        arrow3(c, proj, p, along(p, u, UNIT), color=BLUE)
        label3(c, proj, along(p, u, UNIT * 1.3), name, color=BLUE)
    label3(c, proj, p, "P", offset=(-12, -6))


def spherical(c: Canvas, top: float) -> None:
    title(c, top, "esféricas (r, θ, φ)")
    proj = Oblique((170.0, top + 240.0), SCALE)
    axes3(c, proj, AXIS)
    st, ct, cp, sp = math.sin(THETA), math.cos(THETA), math.cos(PHI), math.sin(PHI)
    r_u = (st * cp, st * sp, ct)
    theta_u = (ct * cp, ct * sp, -st)
    phi_u = (-sp, cp, 0.0)
    p = along(ORIGIN, r_u, R)
    foot = (p[0], p[1], 0.0)
    path3(c, proj, [ORIGIN, p], color=YEL)
    path3(c, proj, [ORIGIN, foot, p], color=MUTE, dashed=True)
    meridian = (cp, sp, 0.0)
    arc_arrow(c, proj, circle_points(ORIGIN, Z_AXIS, meridian, 1.0, 0.0, THETA), color=YEL)
    arc_arrow(c, proj, circle_points(ORIGIN, X_AXIS, Y_AXIS, 0.8, 0.0, PHI), color=YEL)
    label3(c, proj, along(ORIGIN, r_u, R / 2), "r", offset=(12, 8), color=YEL)
    label3(c, proj, (0.4, 0.6, 1.25), "θ", offset=(8, -4), color=YEL)
    label3(c, proj, (1.0, 0.75, 0.0), "φ", offset=(0, 12), color=YEL)
    for u, name in ((r_u, "r̂"), (theta_u, "θ̂"), (phi_u, "φ̂")):
        arrow3(c, proj, p, along(p, u, UNIT), color=BLUE)
        label3(c, proj, along(p, u, UNIT * 1.3), name, color=BLUE)
    label3(c, proj, p, "P", offset=(-12, -6), color=INK)


def draw() -> str:
    c = Canvas(WIDTH, 2 * PANEL_H)
    cylindrical(c, 0.0)
    spherical(c, PANEL_H)
    return c.render()
