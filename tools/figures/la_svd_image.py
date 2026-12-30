"""Imágenes en escala de grises dibujadas con rectángulos, sin `<image>` (la web no lo admite).

Cada píxel se reduce a uno de `levels` grises y se pinta con la tinta de la página (`INK`) sobre su
fondo (`BG`), con una opacidad que crece cuanto más oscuro es: en modo claro sale la imagen tal cual
y en modo oscuro, en negativo, sin ningún color fijo. Los píxeles seguidos del mismo gris de una
fila se juntan en un solo rectángulo y todos los de un mismo gris van en un solo `<path>`, para que
el SVG no pase de unas decenas de kB.
"""

from collections.abc import Sequence
from typing import Final

from figures.style import BG, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle, num

WHITE: Final = 255
DEFAULT_LEVELS: Final = 8
CAPTION_GAP: Final = 14


class LevelsError(ValueError):
    def __init__(self, levels: int) -> None:
        super().__init__(f"hacen falta al menos dos grises, no {levels}")


def quantize(gray: float, levels: int) -> int:
    """Índice del gris (0 = negro, levels - 1 = blanco) más cercano a `gray`, de 0 a 255."""
    if levels < 2:  # noqa: PLR2004 - con un solo gris no hay imagen
        raise LevelsError(levels)
    clamped = min(WHITE, max(0.0, gray))
    return round(clamped * (levels - 1) / WHITE)


def _runs(row: Sequence[int]) -> list[tuple[int, int, int]]:
    """Tramos (columna inicial, longitud, gris) de píxeles seguidos del mismo gris."""
    runs: list[tuple[int, int, int]] = []
    start = 0
    for j in range(1, len(row) + 1):
        if j == len(row) or row[j] != row[start]:
            runs.append((start, j - start, row[start]))
            start = j
    return runs


def level_paths(
    pixels: Sequence[Sequence[float]], x: float, y: float, pixel: float, levels: int,
) -> dict[int, list[str]]:
    """Trozos de `d` de cada gris (sin el blanco, que es el fondo), rectángulo a rectángulo."""
    paths: dict[int, list[str]] = {}
    for i, row in enumerate(pixels):
        grays = [quantize(g, levels) for g in row]
        for start, length, level in _runs(grays):
            if level == levels - 1:
                continue
            paths.setdefault(level, []).append(
                f"M{num(x + start * pixel)} {num(y + i * pixel)}h{num(length * pixel)}"
                f"v{num(pixel)}h{num(-length * pixel)}z"
            )
    return paths


def draw_pixels(
    c: Canvas, x: float, y: float, pixels: Sequence[Sequence[float]], *, pixel: float,
    levels: int = DEFAULT_LEVELS, caption: str | None = None,
) -> None:
    """La imagen con su esquina en (x, y), `pixel` px por píxel, un marco fino y un pie debajo."""
    width, height = len(pixels[0]) * pixel, len(pixels) * pixel
    c.parts.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}"'
                   f' height="{num(height)}" fill="{BG}"/>')
    for level, pieces in sorted(level_paths(pixels, x, y, pixel, levels).items()):
        darkness = 1 - level / (levels - 1)
        c.parts.append(f'<path d="{"".join(pieces)}" fill="{INK}"'
                       f' fill-opacity="{num(round(darkness, 3))}"/>')
    c.parts.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}"'
                   f' height="{num(height)}" fill="none" stroke="{MUTE}"'
                   f' stroke-width="{num(THIN)}"/>')
    if caption is not None:
        c.text(x + width / 2, y + height + CAPTION_GAP, caption,
               TextStyle(size=SMALL_SIZE, color=INK))


__all__ = ["LevelsError", "draw_pixels", "level_paths", "quantize"]
