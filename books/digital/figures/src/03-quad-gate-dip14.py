"""Capítulo 3: patillaje DIP-14 común a los 74HC00, 08, 32 y 86 (cuatro puertas de 2 entradas)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
# Nombres de las patillas 1 a 14, en el sentido contrario a las agujas del reloj desde la muesca.
NAMES = (
    "1A", "1B", "1Y", "2A", "2B", "2Y", "GND",
    "3Y", "3A", "3B", "4Y", "4A", "4B", "VCC",
)
CHIPS = ("74HC00: NAND", "74HC08: AND", "74HC32: OR", "74HC86: XOR")


def draw() -> str:
    with schem.drawing() as d:
        chip = elm.IcDIP(
            pins=14, names=NAMES, width=3.2, pinw=0.7, spacing=0.3, fontsize=14, pfontsize=SMALL,
        )
        chip.label("vista desde arriba", loc="top", fontsize=SMALL, color=schem.GRAY)
        top = chip.p14[1]
        elm.Label().at((chip.p14[0] + 1, top + 0.8)).label(
            "mismo patillaje:", halign="left", fontsize=SMALL, color=schem.GRAY,
        )
        for i, text in enumerate(CHIPS):
            elm.Label().at((chip.p14[0] + 1, top - i * 0.75)).label(text, halign="left")
    return schem.to_svg(d)
