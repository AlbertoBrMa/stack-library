"""Capítulo 7: el mezclador como caja con tres puertos (RF, LO y FI)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH = 440


def draw() -> str:
    d = BlockDiagram(WIDTH, 230)
    mixer = d.box(160, 80, 120, 80, "Mezclador", ["multiplica", "dos señales"], tone=ACCENT)
    d.box(10, 90, 110, 60, "Antena o filtro", ["RF: 433 MHz"], tone=PLAIN)
    d.box(160, 10, 120, 50, "Oscilador local", ["LO: 423 MHz"], tone=WARM)
    d.box(320, 90, 110, 60, "Filtro de FI", ["FI: 10 MHz"], tone=PLAIN)
    d.arrow((120, 120), (mixer.left(0.5)))
    d.arrow((220, 60), (220, mixer.top()[1]))
    d.arrow(mixer.right(), (320, 120))
    d.label(WIDTH / 2, 200, "la salida tiene RF \N{MINUS SIGN} LO, RF + LO y restos de ambas")
    return d.svg()
