"""Capítulo 10: diagrama de bloques de un analizador de espectros de barrido."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(640, 180)
    d.box(10, 50, 100, 70, "Entrada", ["atenuador"], tone=PLAIN)
    d.box(135, 50, 110, 70, "Mezclador", ["con el oscilador"], tone=PLAIN)
    d.box(270, 50, 110, 70, "Filtro de FI", ["ancho = RBW"], tone=ACCENT)
    d.box(405, 50, 100, 70, "Detector", ["pico, muestra…"], tone=PLAIN)
    d.box(530, 50, 100, 70, "Pantalla", ["nivel en dBm"], tone=WARM)
    d.box(135, 140, 110, 30, "Barrido (VCO)", [], tone=WARM)
    xs = [(110, 135), (245, 270), (380, 405), (505, 530)]
    for a, b in xs:
        d.arrow((a, 85), (b, 85))
    d.arrow((190, 140), (190, 120))
    d.label(320, 170, "el barrido mueve el oscilador y la pantalla a la vez")
    return d.svg()
