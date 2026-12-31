"""Capítulo 17: bucle de enganche de fase de división entera, con su divisor en la
realimentación."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, PLAIN, WARM

WIDTH: Final = 640.0
HEIGHT: Final = 240.0
BOX_H: Final = 64.0
ROW_Y: Final = 70.0


def draw() -> str:
    d = BlockDiagram(WIDTH, HEIGHT)
    ref = d.box(12, ROW_Y, 100, BOX_H, "Referencia", ["f_ref", "p. ej. 25 kHz"], tone=WARM)
    pfd = d.box(132, ROW_Y, 124, BOX_H, "Detector", ["de fase y", "frecuencia"], tone=PLAIN)
    lf = d.box(276, ROW_Y, 110, BOX_H, "Filtro", ["de lazo", "promedia"], tone=PLAIN)
    vco = d.box(406, ROW_Y, 110, BOX_H, "VCO", ["oscilador", "por tensión"], tone=ACCENT)
    out = d.box(536, ROW_Y, 96, BOX_H, "Salida", ["N · f_ref"], tone=WARM)
    div = d.box(406, 176, 110, 44, "Divisor ÷N", ["N entero"], tone=PLAIN)
    d.arrow(ref.right(), pfd.left())
    d.arrow(pfd.right(), lf.left())
    d.arrow(lf.right(), vco.left())
    d.arrow(vco.right(), out.left())
    d.arrow(vco.bottom(), div.top())
    d.arrow(div.left(), (192, 198), color=ACCENT.stroke)
    d.arrow((192, 198), pfd.bottom(), color=ACCENT.stroke)
    d.label(
        WIDTH / 2,
        28,
        "el bucle fuerza que la salida dividida por N sea igual a la referencia",
        color=INK,
    )
    return d.svg()
