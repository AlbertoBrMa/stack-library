"""Capítulo 20: las formas de la SVD reducida y la misma matriz como suma de piezas de rango 1."""

from typing import Final

from figures.style import ACCENT, BLUE, FONT_SIZE, INK, MUTED, PLAIN, WARM, Tone
from figures.svg import Canvas, TextStyle

M_H: Final = 120.0      # alto de una matriz de m filas
N_W: Final = 60.0       # ancho de n columnas
THIN_W: Final = 20.0    # una sola columna o una sola fila
GAP: Final = 16.0
ROW1_Y: Final = 30.0
ROW2_Y: Final = 200.0
LABEL: Final = TextStyle(color=INK)
SIZE_STYLE: Final = TextStyle(size=12, color=INK)
DIAGONAL_DOTS: Final = 5
M_BY_N: Final = "m \N{MULTIPLICATION SIGN} n"
N_BY_N: Final = "n \N{MULTIPLICATION SIGN} n"


def _box(c: Canvas, x: float, y: float, w: float, h: float, name: str, tone: Tone,
         size: str | None = None) -> float:
    c.rect(x, y, w, h, tone=tone, radius=2)
    c.text(x + w / 2, y + h / 2, name, TextStyle(color=tone.text))
    if size is not None:
        c.text(x + w / 2, y + h + 14, size, SIZE_STYLE)
    return x + w


def _symbol(c: Canvas, x: float, y: float, text: str) -> float:
    c.text(x + GAP / 2 + 2, y, text, LABEL)
    return x + GAP + 4


def _sigma(c: Canvas, x: float, y: float) -> float:
    right = _box(c, x, y, N_W, N_W, "", MUTED, N_BY_N)
    step = N_W / DIAGONAL_DOTS
    for k in range(DIAGONAL_DOTS):
        c.circle(x + (k + 0.5) * step, y + (k + 0.5) * step, 3, fill=BLUE)
    c.text(x + N_W * 0.72, y + N_W * 0.28, "Σ", LABEL)
    return right


def _factorization(c: Canvas) -> None:
    x = _box(c, 20, ROW1_Y, N_W, M_H, "A", PLAIN, M_BY_N)
    x = _symbol(c, x, ROW1_Y + M_H / 2, "=")
    x = _box(c, x, ROW1_Y, N_W, M_H, "U", ACCENT, M_BY_N)
    x = _sigma(c, x + GAP / 2, ROW1_Y)
    _box(c, x + GAP / 2, ROW1_Y, N_W, N_W, "Vᵀ", WARM, N_BY_N)


def _rank_one(c: Canvas, x: float, k: int) -> float:
    mid = ROW2_Y + M_H / 2
    c.text(x + 12, mid, f"\N{GREEK SMALL LETTER SIGMA}{chr(0x2080 + k)}", LABEL)
    x = _box(c, x + 26, ROW2_Y, THIN_W, M_H, "", ACCENT)
    c.text(x - THIN_W / 2, ROW2_Y + M_H + 14, f"u{chr(0x2080 + k)}", SIZE_STYLE)
    return _box(c, x + 6, ROW2_Y, N_W, THIN_W, f"v{chr(0x2080 + k)}ᵀ", WARM) + 4


def _sum(c: Canvas) -> None:
    x = _box(c, 20, ROW2_Y, N_W, M_H, "A", PLAIN, M_BY_N)
    x = _symbol(c, x, ROW2_Y + M_H / 2, "=")
    x = _rank_one(c, x, 1)
    x = _symbol(c, x, ROW2_Y + M_H / 2, "+")
    x = _rank_one(c, x, 2)
    x = _symbol(c, x, ROW2_Y + M_H / 2, "+")
    c.text(x + 14, ROW2_Y + M_H / 2, "…", TextStyle(size=FONT_SIZE, color=INK))


def draw() -> str:
    c = Canvas(400, ROW2_Y + M_H + 30)
    _factorization(c)
    _sum(c)
    return c.render()
