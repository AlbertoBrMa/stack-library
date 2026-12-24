"""Capítulo 5: la cabecera IPv4 (RFC 791), en filas de 32 bits."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    return bitfield(
        [
            Field("Versión", 4),
            Field("IHL", 4),
            Field("DSCP", 6),
            Field("ECN", 2),
            Field("Longitud total", 16),
            Field("Identificación", 16, tone=WARM),
            Field("Flags", 3, tone=WARM),
            Field("Desplazamiento de frag.", 13, tone=WARM),
            Field("TTL", 8),
            Field("Protocolo", 8),
            Field("Checksum de cabecera", 16, tone=PLAIN),
            Field("Dirección de origen", 32, tone=ACCENT),
            Field("Dirección de destino", 32, tone=ACCENT),
            Field("Opciones (si IHL > 5)", 32, tone=MUTED, variable=True),
        ],
        row_bits=32,
        bit_width=19,
        numbering="offset",
        mono=False,
        byte_offsets=True,
    )
