"""Capítulo 17: la cabecera de 16 bytes del protocolo fiable sobre UDP del proyecto."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    return bitfield(
        [
            Field("Número de secuencia", 32, tone=ACCENT),
            Field("Número de ACK", 32, tone=ACCENT),
            Field("Flags (SYN=1 ACK=2 FIN=4)", 16, tone=WARM),
            Field("Ventana (bytes libres)", 16, tone=PLAIN),
            Field("CRC-32", 32),
            Field("Datos (0 a 1.000 bytes)", 32, tone=MUTED, variable=True),
        ],
        row_bits=32,
        bit_width=19,
        numbering="offset",
        mono=False,
        byte_offsets=True,
    )
