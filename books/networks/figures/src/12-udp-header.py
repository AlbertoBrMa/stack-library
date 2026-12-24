"""Capítulo 12: la cabecera UDP (RFC 768): cuatro campos de 16 bits y los datos."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, MUTED


def draw() -> str:
    return bitfield(
        [
            Field("Puerto de origen", 16, tone=ACCENT),
            Field("Puerto de destino", 16, tone=ACCENT),
            Field("Longitud", 16),
            Field("Checksum", 16),
            Field("datos (carga útil) …", 32, tone=MUTED, variable=True),
        ],
        row_bits=32,
        bit_width=19,
        numbering="offset",
        mono=False,
        byte_offsets=True,
    )
