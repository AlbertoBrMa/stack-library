"""Capítulo 23: carta de Smith con la carga 2 + j1 y su giro hacia el generador hasta g = 1."""

import cmath
import math

from figures.em_model_waves_coax import reflection, toward_generator, vswr
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, text_width
from figures.svg import Canvas, TextStyle

CX, CY, R = 220.0, 210.0, 170.0
R_VALUES = (0.0, 0.2, 0.5, 1.0, 2.0, 5.0)
X_VALUES = (0.2, 0.5, 1.0, 2.0, 5.0)
STEPS = 240
EDGE = math.pi / 2 - 1e-3      # tan(EDGE) hace de infinito al barrer una recta del plano z
LOAD = complex(2, 1)
STUB_POINT = 0.1988            # longitudes de onda hasta la admitancia 1 + j1 (capítulo 23)
ARC_STEPS = 60
ARC_STOP = 0.96                # la punta del arco acaba antes del punto, que la taparía
DOT_R = 4.5
X_LABEL_OUT = 14.0
R_LABEL_LIFT = 9.0
BACKDROP_H = 16.0
NOTES_X, NOTES_TOP, NOTES_GAP = 425.0, 40.0, 22.0
MINUS = "\u2212"


def px(gamma: complex) -> tuple[float, float]:
    return CX + R * gamma.real, CY - R * gamma.imag


def sweep(n: int) -> list[float]:
    return [math.tan(-EDGE + 2 * EDGE * k / n) for k in range(n + 1)]


def boxed(c: Canvas, x: float, y: float, text: str, style: TextStyle) -> None:
    """Texto con un fondo que tapa la rejilla; `style.anchor` es start, middle o end."""
    w = text_width(text, style.size) + 4
    left = {"start": x - 2, "middle": x - w / 2, "end": x - w + 2}[style.anchor]
    c.backdrop(left, y - BACKDROP_H / 2, w, BACKDROP_H, radius=3)
    c.text(x, y, text, style)


def grid(c: Canvas) -> None:
    resistances = [math.tan(EDGE * k / STEPS) for k in range(STEPS + 1)]
    for x in X_VALUES:
        for sign in (1, -1):
            c.line([px(reflection(complex(r, sign * x))) for r in resistances],
                   color=MUTE, width=THIN)
            lx, ly = px(reflection(complex(0, sign * x)) * (1 + X_LABEL_OUT / R))
            label = f"{'+' if sign > 0 else MINUS}j{decimal(x)}"
            c.text(lx, ly, label, TextStyle(size=SMALL_SIZE, color=MUTE))
    for r in R_VALUES:
        c.line([px(reflection(complex(r, x))) for x in sweep(STEPS)], color=MUTE, width=THIN)
    c.line([px(complex(-1, 0)), px(complex(1, 0))], color=MUTE, width=THIN)
    for r in R_VALUES[1:]:
        lx, ly = px(reflection(complex(r, 0)))
        boxed(c, lx - 2, ly - R_LABEL_LIFT, decimal(r),
              TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))


def circle_points(center: complex, radius: float) -> list[tuple[float, float]]:
    return [px(center + radius * cmath.exp(2j * math.pi * k / STEPS)) for k in range(STEPS + 1)]


def rotation(c: Canvas, gamma: complex) -> complex:
    c.line(circle_points(0, abs(gamma)), color=INK, dashed=True)
    c.line(circle_points(-0.5, 0.5), color=MUTE, dashed=True)
    arc = [px(toward_generator(gamma, STUB_POINT * ARC_STOP * k / ARC_STEPS))
           for k in range(ARC_STEPS + 1)]
    c.arrow(arc, color=BLUE)
    end = toward_generator(gamma, STUB_POINT)
    c.circle(*px(end), DOT_R, fill=BLUE, stroke=INK)
    return end


def notes(c: Canvas, gamma: complex) -> None:
    lines = [
        (f"\u2014 \u2014 ROE constante: {decimal(round(vswr(gamma), 2))}", INK),
        ("\u2014 \u2014 conductancia 1", MUTE),
        ("\u2192 hacia el generador, 0,199 \u03bb", BLUE),
        ("arriba, cargas inductivas;", MUTE),
        ("abajo, capacitivas", MUTE),
    ]
    for i, (text, color) in enumerate(lines):
        c.text(NOTES_X, NOTES_TOP + NOTES_GAP * i, text,
               TextStyle(anchor="start", size=SMALL_SIZE, color=color))


def draw() -> str:
    c = Canvas(640, 420)
    grid(c)
    gamma = reflection(LOAD)
    end = rotation(c, gamma)
    c.circle(*px(gamma), DOT_R, fill=YEL, stroke=INK)
    lx, ly = px(gamma)
    boxed(c, lx + 8, ly - 14, "carga z = 2 + j1", TextStyle(anchor="start", size=SMALL_SIZE))
    ex, ey = px(end)
    boxed(c, ex - 10, ey + 2, f"z = 0,5 {MINUS} j0,5",
          TextStyle(anchor="end", size=SMALL_SIZE, color=BLUE))
    c.text(*px(complex(-1, 0)), "corto  ", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(*px(complex(1, 0)), "  abierto", TextStyle(anchor="start", size=SMALL_SIZE))
    notes(c, gamma)
    return c.render()
