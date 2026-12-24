"""Capítulo 1: la encapsulación en una trama Ethernet que lleva un trozo de respuesta HTTPS."""

from figures.networks_frames import Cell, Span, frame
from figures.style import ACCENT, PLAIN, WARM


def draw() -> str:
    return frame(
        [
            Cell("Ethernet", 88, "14 B", ["MAC, tipo"], PLAIN),
            Cell("IPv4", 80, "20 B", ["IP, TTL…"], ACCENT),
            Cell("TCP", 96, "32 B", ["puertos,", "seq, ack…"], ACCENT),
            Cell("TLS", 80, "5 B", ["tipo,", "longitud"], WARM),
            Cell("datos de la aplicación", 190, "", ["(HTTP cifrado +", "17 B de TLS)"], WARM),
            Cell("FCS", 64, "4 B", ["CRC32"], PLAIN),
        ],
        [Span(1, 4, "paquete IP: hasta 1500 B (MTU)")],
    )
