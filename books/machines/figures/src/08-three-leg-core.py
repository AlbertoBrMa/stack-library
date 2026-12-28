"""Capítulo 8: núcleo trifásico de tres columnas con los devanados de cada fase."""

from figures.mach_transformer import core, winding
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

LEG = 44
TOP, BOTTOM = 70, 290


def draw() -> str:
    c = Canvas(660, 370)
    legs = core(c, 170, TOP, 400, BOTTOM - TOP, 3, LEG)
    for (x, y), phase in zip(legs, "ABC", strict=True):
        c.text(x, TOP - 16, f"Φ{phase}", TextStyle(color=BLUE))
        winding(c, (x, y), 78, 120, "", tone=WARM)
        winding(c, (x, y), 52, 120, "", tone=ACCENT)
        c.text(x, BOTTOM + 18, f"fase {phase}", TextStyle(color=INK))
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(370, BOTTOM + 44, "ΦA + ΦB + ΦC = 0: el flujo de cada columna vuelve por las otras dos",
           note)
    key = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.rect(10, 120, 16, 16, tone=ACCENT, radius=3)
    c.text(32, 128, "baja", key)
    c.rect(10, 150, 16, 16, tone=WARM, radius=3)
    c.text(32, 158, "alta", key)
    return c.render()
