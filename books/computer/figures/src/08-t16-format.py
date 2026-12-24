"""Capítulo 8: formato de las instrucciones de 16 bits de la T16 (opcode | ra | rb | inm)."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, PLAIN, WARM


def draw() -> str:
    return bitfield(
        [
            Field("opcode", 4, "4 bits", ACCENT),
            Field("ra", 2, "2 bits", PLAIN),
            Field("rb", 2, "2 bits", PLAIN),
            Field("inm (o dir)", 8, "8 bits", WARM),
        ],
        row_bits=16,
        bit_width=26,
    )
