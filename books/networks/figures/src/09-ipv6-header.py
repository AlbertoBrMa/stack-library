"""Capítulo 9: la cabecera IPv6 (RFC 8200): 40 bytes fijos, casi todos de direcciones."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT


def draw() -> str:
    return bitfield(
        [
            Field("Versión", 4),
            Field("Clase de tráfico", 8),
            Field("Etiqueta de flujo", 20),
            Field("Longitud de la carga", 16),
            Field("Sig. cabecera", 8),
            Field("Límite de saltos", 8),
            Field("Dirección de origen (128 bits)", 128, tone=ACCENT),
            Field("Dirección de destino (128 bits)", 128, tone=ACCENT),
        ],
        row_bits=32,
        bit_width=19,
        numbering="offset",
        mono=False,
        byte_offsets=True,
    )
