"""Comprobar que un texto cabe en su caja y medir cajas de título más líneas de detalle.

Lo usan los módulos que colocan cajas de `blocks.BlockDiagram` en columnas de ancho fijo
(`rel_families`, `rel_repair`): mejor fallar al generar la figura que dejar un texto desbordado.
"""

from collections.abc import Iterable

from figures.blocks import LINE_GAP
from figures.style import FONT_SIZE, SMALL_SIZE, text_width

PAD_X = 12


class TextTooWideError(ValueError):
    def __init__(self, text: str, width: float) -> None:
        super().__init__(f"«{text}» no cabe en {width:g} px")


def check_fits(texts: Iterable[str], width: float, size: float = FONT_SIZE) -> None:
    """Lanza `TextTooWideError` con el primer texto que, a ese tamaño, mida más que `width`."""
    for text in texts:
        if text_width(text, size) > width:
            raise TextTooWideError(text, width)


def box_height(lines: int, pad_y: float) -> float:
    """Alto de una caja con un título y `lines` líneas de detalle, con `pad_y` arriba y abajo."""
    return 2 * pad_y + FONT_SIZE + lines * (SMALL_SIZE + LINE_GAP)


__all__ = ["PAD_X", "TextTooWideError", "box_height", "check_fits"]
