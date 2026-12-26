"""Capítulo 25: el marcado CE bien dibujado y uno con las proporciones mal (esquema)."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)
R = 46.0
THICK = 13.0


def arco(c: Canvas, cx: float, cy: float, r: float, color: str) -> None:
    """Arco de 45° a 315°, abierto a la derecha, como el de la C y el de la E."""
    a0, a1 = math.radians(45), math.radians(315)
    x0, y0 = cx + r * math.cos(a0), cy - r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy - r * math.sin(a1)
    c.path(f"M {x0:.1f} {y0:.1f} A {r} {r} 0 1 0 {x1:.1f} {y1:.1f}", stroke=color, width=THICK)


def letras(c: Canvas, x: float, cy: float, sep: float, barra: float, color: str) -> None:
    r = R - THICK / 2
    arco(c, x, cy, r, color)
    arco(c, x + sep, cy, r, color)
    c.line([(x + sep - r, cy), (x + sep - r + barra, cy)], color=color, width=THICK)


def draw() -> str:
    c = Canvas(680, 270)
    cy = 120.0
    # Correcto: dos circunferencias iguales, una junto a otra; trazo central más corto.
    x = 150.0
    for cx in (x, x + 2 * R):
        c.circle(cx, cy, R, fill="none", stroke=MUTE)
    letras(c, x, cy, 2 * R, R * 0.8, BLUE)
    c.line([(x - R - 18, cy - R), (x - R - 18, cy + R)], color=INK)
    c.text(x - R - 24, cy, "≥ 5 mm", TextStyle(size=SMALL_SIZE, anchor="end"))
    c.text(x + R, 30, "Bien: proporciones del anexo II", TextStyle(weight="600"))
    c.text(x + R, cy + R + 22, "dos circunferencias iguales, sin solaparse", NOTE)
    c.text(x + R, cy + R + 40, "el trazo central de la E, más corto", NOTE)
    # Mal dibujado: letras solapadas y trazo central tan largo como los otros.
    x2 = 470.0
    letras(c, x2, cy, 1.3 * R, R * 1.25, YEL)
    c.text(x2 + 30, 30, "Mal: proporciones alteradas", TextStyle(weight="600"))
    c.text(x2 + 30, cy + R + 22, "letras tan juntas que se tocan", NOTE)
    c.text(x2 + 30, cy + R + 40, "trazo central tan largo como los otros", NOTE)
    c.text(340, 250, "Esquema aproximado: el dibujo exacto, con su cuadrícula, está en el"
           " anexo II del Reglamento (CE) n.º 765/2008", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
