"""Capítulo 18: la cabecera de 12 bytes de un mensaje DNS (RFC 1035, sección 4.1.1)."""

from figures.bitfields import Field, bitfield
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    return bitfield(
        [
            Field("ID", 16, tone=ACCENT),
            Field("QR", 1, tone=WARM),
            Field("Opcode", 4, tone=WARM),
            Field("AA", 1, tone=WARM),
            Field("TC", 1, tone=WARM),
            Field("RD", 1, tone=WARM),
            Field("RA", 1, tone=WARM),
            Field("Z", 3, tone=MUTED),
            Field("RCODE", 4, tone=WARM),
            Field("QDCOUNT", 16, tone=PLAIN),
            Field("ANCOUNT", 16),
            Field("NSCOUNT", 16),
            Field("ARCOUNT", 16),
        ],
        row_bits=16,
        bit_width=34,
        numbering="offset",
        byte_offsets=True,
    )
