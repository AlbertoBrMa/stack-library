"""Capítulo 2: los campos de una trama Ethernet II, con sus tamaños."""

from figures.networks_frames import Cell, Span, frame
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    return frame(
        [
            Cell("preámbulo+SFD", 120, "8 B", ["solo en el cable"], MUTED),
            Cell("destino", 80, "6 B", ["MAC"], ACCENT),
            Cell("origen", 80, "6 B", ["MAC"], ACCENT),
            Cell("tipo", 76, "2 B", ["EtherType"], PLAIN),
            Cell("datos", 132, "46 a 1500 B", ["la carga"], WARM),
            Cell("FCS", 72, "4 B", ["CRC-32"], PLAIN),
        ],
        [Span(1, 5, "64 a 1518 B")],
    )
