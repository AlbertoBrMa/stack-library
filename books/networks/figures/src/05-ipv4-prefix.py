"""Capítulo 5: una dirección IPv4 /24 partida en 24 bits de red y 8 de máquina."""

from figures.networks_frames import Cell, Span, frame
from figures.style import ACCENT, WARM


def draw() -> str:
    octets = [("11000000", "192"), ("10101000", "168"), ("00000000", "0")]
    cells = [Cell(bits, 104, value, tone=ACCENT, mono=True) for bits, value in octets]
    cells.append(Cell("11001110", 104, "206", tone=WARM, mono=True))
    return frame(
        cells,
        [Span(0, 2, "24 bits de red (prefijo)"), Span(3, 3, "8 bits de máquina")],
        title="192.168.0.206/24",
    )
