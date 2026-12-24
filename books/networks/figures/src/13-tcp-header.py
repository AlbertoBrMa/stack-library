"""Capítulo 13: la cabecera TCP (RFC 9293, sección 3.1), con sus ocho flags de un bit."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    flags = [Field(name, 1, tone=WARM) for name in "CEUAPRSF"]
    return bitfield(
        [
            Field("Puerto de origen", 16, tone=ACCENT),
            Field("Puerto de destino", 16, tone=ACCENT),
            Field("Número de secuencia", 32),
            Field("Número de confirmación (ACK)", 32),
            Field("Desplaz.", 4),
            Field("Res.", 4, tone=MUTED),
            *flags,
            Field("Ventana", 16),
            Field("Checksum", 16, tone=PLAIN),
            Field("Puntero de urgencia", 16, tone=MUTED),
            Field("Opciones (de 0 a 40 bytes)", 32, tone=MUTED, variable=True),
        ],
        row_bits=32,
        bit_width=19,
        numbering="offset",
        mono=False,
        byte_offsets=True,
    )
