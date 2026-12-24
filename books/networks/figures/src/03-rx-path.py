"""Capítulo 3: el camino de un paquete recibido, de la tarjeta de red al proceso."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM, Tone

X, W, H, GAP = 84, 270, 44, 20
STAGES: list[tuple[str, list[str], Tone, str]] = [
    ("Tarjeta de red", [], WARM, "DMA"),
    ("Anillo de RX en RAM", [], PLAIN, "IRQ"),
    ("NAPI (softirq)", ["crea el sk_buff"], PLAIN, ""),
    ("Ethernet", ["mira el EtherType"], PLAIN, ""),
    ("IP", ["rutas, netfilter"], PLAIN, ""),
    ("TCP", ["busca el socket por la tupla"], PLAIN, ""),
    ("Cola de recepción del socket", [], PLAIN, ""),
    ("Proceso", ["despierta en recv/epoll"], ACCENT, ""),
]


def draw() -> str:
    d = BlockDiagram(X + W + 16, len(STAGES) * (H + GAP) - GAP + 20)
    y = 10.0
    for i, (title, lines, tone, via) in enumerate(STAGES):
        box = d.box(X, y, W, H, title, lines, tone=tone)
        if i < len(STAGES) - 1:
            d.arrow(box.bottom(), (box.bottom()[0], y + H + GAP))
            if via:
                d.label(box.bottom()[0] + 8, y + H + GAP / 2, via, anchor="start", mono=True)
        y += H + GAP
    for first, last, name in ((0, 0, "hardware"), (1, 6, "kernel"), (7, 7, "usuario")):
        top, bottom = 10 + first * (H + GAP), 10 + last * (H + GAP) + H
        bx = X - 10
        d.line((bx + 4, top), (bx, top), (bx, bottom), (bx + 4, bottom), color=MUTE)
        d.label(bx - 6, (top + bottom) / 2, name, anchor="end")
    return d.svg()
