"""Capítulo 20: una onda plana en un instante, con E según x y B según y, en perspectiva."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, Point, TextStyle

ORIGIN = (105.0, 140.0)       # px del origen de coordenadas
PX_PER_LAMBDA = 220.0        # px de una longitud de onda a lo largo de z
WAVELENGTHS = 2.0
AMP_E = 70.0                 # px de la amplitud de E (vertical)
AMP_B = 70.0                 # px de la amplitud de B, en la dirección de fondo
DEPTH = (-0.62, 0.42)        # dirección en pantalla del eje y (perspectiva caballera)
SAMPLES = 160
ARROWS_PER_LAMBDA = 12
MIN_ARROW_FRACTION = 0.2       # flechas más cortas se reducen a la punta


def project(z: float, ex: float, ey: float) -> Point:
    """Punto de la onda: z en longitudes de onda, ex y ey en fracciones de la amplitud."""
    x0, y0 = ORIGIN
    return (x0 + z * PX_PER_LAMBDA + ey * AMP_B * DEPTH[0],
            y0 - ex * AMP_E + ey * AMP_B * DEPTH[1])


def wave(c: Canvas, along_x: bool, color: str) -> None:
    zs = [WAVELENGTHS * k / SAMPLES for k in range(SAMPLES + 1)]

    def tip(z: float) -> Point:
        v = math.cos(2 * math.pi * z)
        return project(z, v, 0.0) if along_x else project(z, 0.0, v)

    c.line([tip(z) for z in zs], color=color)
    for k in range(int(WAVELENGTHS * ARROWS_PER_LAMBDA) + 1):
        z = k / ARROWS_PER_LAMBDA
        if abs(math.cos(2 * math.pi * z)) > MIN_ARROW_FRACTION:
            c.arrow([project(z, 0, 0), tip(z)], color=color, width=THIN)


def axes(c: Canvas) -> None:
    end_z = project(WAVELENGTHS + 0.25, 0, 0)
    c.arrow([project(-0.05, 0, 0), end_z], color=INK)
    c.text(end_z[0] + 12, end_z[1], "z", TextStyle(anchor="start"))
    top = project(0, 1.35, 0)
    c.arrow([project(0, 0, 0), top], color=MUTE, width=THIN)
    c.text(top[0], top[1] - 10, "x", TextStyle(color=MUTE))
    side = project(0, 0, 1.35)
    c.arrow([project(0, 0, 0), side], color=MUTE, width=THIN)
    c.text(side[0] - 10, side[1] + 6, "y", TextStyle(color=MUTE))


def wavelength_brace(c: Canvas) -> None:
    (xa, ya), (xb, _) = project(0.0, 1.0, 0.0), project(1.0, 1.0, 0.0)
    y = ya - 16
    c.arrow([(xa + 10, y), (xb, y)], color=MUTE, width=THIN, start=True)
    c.text((xa + xb) / 2, y - 12, "λ", TextStyle(color=MUTE))


def draw() -> str:
    c = Canvas(680, 270)
    axes(c)
    wave(c, along_x=False, color=YEL)
    wave(c, along_x=True, color=BLUE)
    wavelength_brace(c)
    e_label, b_label = project(0.5, -1.0, 0.0), project(0.5, 0.0, -1.0)
    c.text(e_label[0] + 16, e_label[1] + 4, "E", TextStyle(color=BLUE, weight="bold"))
    c.text(b_label[0] + 20, b_label[1] - 6, "B", TextStyle(color=YEL, weight="bold"))
    x, y = project(WAVELENGTHS + 0.25, 0.0, 0.0)
    c.text(x, y + 26, "propagación", TextStyle(size=SMALL_SIZE, anchor="end", color=INK))
    c.text(x, y + 42, "según E \u00d7 B", TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    return c.render()
