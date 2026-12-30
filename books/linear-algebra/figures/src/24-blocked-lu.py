"""Capítulo 24: las cuatro zonas de un paso de la LU por bloques."""

from typing import Final

from figures.style import ACCENT, FONT_SIZE, INK, MUTED, SMALL_SIZE, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

SIDE: Final = 280.0      # la matriz entera
DONE: Final = 80.0       # columnas y filas ya factorizadas
BLOCK: Final = 40.0      # ancho del panel, b
X0: Final = 30.0
Y0: Final = 30.0
LEGEND_X: Final = X0 + SIDE + 30
SWATCH: Final = 16.0
LEGEND: Final = (
    (MUTED, "ya factorizado"),
    (WARM, "panel: LU de nivel 2"),
    (ACCENT, "U₁₂ = L₁₁⁻¹·A₁₂: trsm, nivel 3"),
    (SOLID, "A₂₂ ← A₂₂ \N{MINUS SIGN} L₂₁·U₁₂: gemm, nivel 3"),
)
LEGEND_TEXT: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)


def _zone(c: Canvas, x: float, y: float, w: float, h: float, tone: Tone, name: str = "") -> None:
    c.rect(X0 + x, Y0 + y, w, h, tone=tone, radius=0)
    if name:
        c.text(X0 + x + w / 2, Y0 + y + h / 2, name, TextStyle(size=FONT_SIZE, color=tone.text))


def draw() -> str:
    c = Canvas(LEGEND_X + 290, Y0 + SIDE + 30)
    rest = SIDE - DONE - BLOCK
    _zone(c, 0, 0, SIDE, DONE, MUTED)
    _zone(c, 0, DONE, DONE, SIDE - DONE, MUTED)
    _zone(c, DONE, DONE, BLOCK, SIDE - DONE, WARM)
    _zone(c, DONE + BLOCK, DONE, rest, BLOCK, ACCENT, "U₁₂")
    _zone(c, DONE + BLOCK, DONE + BLOCK, rest, rest, SOLID, "A₂₂")
    for k, (tone, text) in enumerate(LEGEND):
        y = Y0 + 40 + k * 34
        c.rect(LEGEND_X, y - SWATCH / 2, SWATCH, SWATCH, tone=tone, radius=2)
        c.text(LEGEND_X + SWATCH + 8, y, text, LEGEND_TEXT)
    return c.render()
