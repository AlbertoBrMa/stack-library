"""Capítulo 23: el modo TEM del coaxial de referencia en un corte, con E radial y H azimutal."""

import math

from figures.em_fields import current_mark
from figures.em_model_coax import COAX_A, COAX_B
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

PX_PER_MM = 85.0
CX, CY = 190.0, 170.0
BRAID_PX = 7.0                 # grosor dibujado de la malla
BRAID_MARKS = 8
E_DIRECTIONS = 12
E_RADII_MM = (0.62, 1.12)      # centros de las dos coronas de flechas
E_LENGTH_AT_INNER = 30.0       # px en el radio del vivo; cae como 1/rho
H_RADII_MM = (0.78, 1.0, 1.3)
H_ARROW_ANGLES = (45.0, 135.0, 225.0, 315.0)
H_ARROW_SPAN = 0.12            # radianes que abarca cada punta sobre su círculo
H_STEPS = 120
OUT_DOT = 3.0
LEGEND_X = 370.0


def polar(r_px: float, angle: float) -> tuple[float, float]:
    return CX + r_px * math.cos(angle), CY - r_px * math.sin(angle)


def conductors(c: Canvas, a_px: float, b_px: float) -> None:
    c.circle(CX, CY, b_px + BRAID_PX, fill=MUTE, stroke=INK)
    c.circle(CX, CY, b_px, fill=BG, stroke=INK)
    c.circle(CX, CY, a_px, fill=YEL_BG, stroke=INK)
    c.circle(CX, CY, OUT_DOT, fill=INK)
    for k in range(BRAID_MARKS):
        current_mark(c, *polar(b_px + BRAID_PX / 2, 2 * math.pi * (k + 0.5) / BRAID_MARKS),
                     into=True)


def e_arrows(c: Canvas, a_mm: float) -> None:
    for rho_mm in E_RADII_MM:
        half = E_LENGTH_AT_INNER * a_mm / rho_mm / 2
        for k in range(E_DIRECTIONS):
            angle = 2 * math.pi * k / E_DIRECTIONS
            r_px = rho_mm * PX_PER_MM
            c.arrow([polar(r_px - half, angle), polar(r_px + half, angle)], color=BLUE)


def h_circles(c: Canvas) -> None:
    for rho_mm in H_RADII_MM:
        r_px = rho_mm * PX_PER_MM
        ring = [polar(r_px, 2 * math.pi * k / H_STEPS) for k in range(H_STEPS + 1)]
        c.line(ring, color=YEL)
        for deg in H_ARROW_ANGLES:
            start = math.radians(deg)
            c.arrow([polar(r_px, start), polar(r_px, start + H_ARROW_SPAN)], color=YEL)


def legend(c: Canvas) -> None:
    lines = [
        ("E: radial, del vivo a la malla, cae como 1/\u03c1", BLUE),
        ("H: círculos alrededor del vivo", YEL),
        ("vivo: la corriente sale del papel", INK),
        ("malla: la corriente entra", INK),
        ("E \u00d7 H sale del papel: la energía", MUTE),
        ("viaja a lo largo del cable, por el dieléctrico", MUTE),
    ]
    for i, (text, color) in enumerate(lines):
        c.text(LEGEND_X, 90 + 26 * i, text, TextStyle(anchor="start", size=SMALL_SIZE, color=color))


def draw() -> str:
    a_mm, b_mm = COAX_A * 1e3, COAX_B * 1e3
    c = Canvas(660, 340)
    conductors(c, a_mm * PX_PER_MM, b_mm * PX_PER_MM)
    h_circles(c)
    e_arrows(c, a_mm)
    c.text(CX, CY + b_mm * PX_PER_MM + BRAID_PX + 18,
           "vivo de 0,84 mm, polietileno de 2,95 mm", TextStyle(size=SMALL_SIZE, color=MUTE))
    legend(c)
    return c.render()
