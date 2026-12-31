"""Capítulo 14: superheterodino (arriba) frente a conversión directa (abajo)."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, PLAIN, Tone

WIDTH: Final = 640.0
BOX_W: Final = 104.0
BOX_H: Final = 62.0
GAP: Final = 18.0


def chain(d: BlockDiagram, y: float, names: list[tuple[str, list[str]]], tone: Tone) -> None:
    x = 10.0
    previous = None
    for title, lines in names:
        box = d.box(x, y, BOX_W, BOX_H, title, lines, tone=tone)
        if previous is not None:
            d.arrow(previous.right(), box.left())
        previous = box
        x += BOX_W + GAP


def draw() -> str:
    d = BlockDiagram(WIDTH, 300)
    d.label(
        WIDTH / 2,
        18,
        "Superheterodino: la señal pasa por una frecuencia intermedia fija",
        color=INK,
        size=14,
    )
    super_row = [
        ("Filtro RF", ["deja la banda"]),
        ("LNA", ["amplifica", "y añade ruido"]),
        ("Mezclador", ["RF - OL = FI"]),
        ("Filtro FI", ["estrecho, fijo"]),
        ("Detector", ["demodula"]),
    ]
    chain(d, 40, super_row, PLAIN)
    d.label(
        WIDTH / 2, 136, "el oscilador local (OL) se sintoniza; la FI no cambia", color=INK, size=12
    )
    d.label(
        WIDTH / 2,
        166,
        "Conversión directa: la señal baja a banda base en un paso",
        color=INK,
        size=14,
    )
    direct_row = [
        ("Filtro RF", ["deja la banda"]),
        ("LNA", ["amplifica"]),
        ("Mezcla I/Q", ["OL a 0° y 90°"]),
        ("Filtros I/Q", ["paso bajo"]),
        ("ADC", ["muestras I y Q"]),
    ]
    chain(d, 196, direct_row, ACCENT)
    d.label(
        WIDTH / 2,
        288,
        "I y Q: dos señales en cuadratura que juntas dan el signo de la frecuencia",
        color=INK,
        size=12,
    )
    return d.svg()
