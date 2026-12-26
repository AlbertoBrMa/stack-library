"""Capítulo 16: los formatos Q15 (arriba) y Q2.14 (abajo) en un entero de 16 bits."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, WARM

MINUS = "\N{MINUS SIGN}"


def draw() -> str:
    return bitfield(
        [
            Field("s", 1, f"{MINUS}1", WARM),
            Field("Q15: fracción", 15, "pesos 2⁻¹ … 2⁻¹⁵", ACCENT),
            Field("s", 1, f"{MINUS}2", WARM),
            Field("e", 1, "1", WARM),
            Field("Q2.14: fracción", 14, "pesos 2⁻¹ … 2⁻¹⁴", ACCENT),
        ],
        row_bits=16,
        bit_width=36,
    )
