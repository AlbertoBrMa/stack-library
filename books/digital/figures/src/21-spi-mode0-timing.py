"""Capítulo 21: cronograma del SPI en modo 0 enviando 0xA5 (1010 0101), el bit 7 primero."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem

BITS = ["1", "0", "1", "0", "0", "1", "0", "1"]
HSCALE = 0.7

# Cada carácter es medio periodo de SCK: SS baja, ocho pulsos y SS sube.
WAVES = {
    "signal": [
        {"name": "SS", "wave": "10" + "." * 16 + "1"},
        {"name": "SCK", "wave": "0." + "10" * 8 + "."},
        {"name": "MOSI", "wave": "x" + "=." * 8 + "x.", "data": BITS},
    ],
    "config": {"hscale": HSCALE},
}
# Medios periodos en los que SCK sube: ahí lee el esclavo.
RISING = range(2, 18, 2)


def draw() -> str:
    with schem.drawing() as d:
        timing = logic.TimingDiagram(
            WAVES, ygap=0.6, risetime=0.1, grid=False, fontsize=14, datafontsize=14,
            namecolor=schem.INK, datacolor=schem.INK,
        )
        step = 2 * timing.yheight * HSCALE
        top = timing.yheight + 0.2
        mosi_top = -2 * (timing.yheight + timing.ygap) + timing.yheight
        bottom = mosi_top - timing.yheight - 0.2
        for slot in RISING:
            x = slot * step
            elm.Line().at((x, top)).to((x, mosi_top)).color(schem.BLUE_LINE).linestyle(":")
        middle = 9 * step
        elm.Label().at((middle, bottom - 0.45)).label(
            "el esclavo lee en cada flanco de subida (líneas de puntos);", fontsize=12,
        )
        elm.Label().at((middle, bottom - 0.95)).label("el dato cambia en el de bajada", fontsize=12)
    return schem.to_svg(d)
