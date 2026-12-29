"""Capítulo 8: dieléctrico entre placas: dipolos orientados y cargas ligadas en las caras."""

from typing import Final

from figures.em_electro import MINUS, SIGMA
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 330.0
PLATE_X: Final = 40.0
PLATE_W: Final = 340.0
PLATE_H: Final = 14.0
TOP_PLATE: Final = 40.0
BOTTOM_PLATE: Final = 270.0
SLAB_TOP: Final = 85.0
SLAB_BOTTOM: Final = 235.0
SLAB_X: Final = PLATE_X + 10
SLAB_W: Final = PLATE_W - 20
COLS: Final = 8
ROWS: Final = 3
INSET: Final = 14.0                 # px entre la cara de la lámina y la primera fila de dipolos
DIPOLE_RX: Final = 9.0
DIPOLE_RY: Final = 14.0
SIGN: Final = TextStyle(size=SMALL_SIZE)
ARROWS_X: Final = 450.0
ARROW_GAP: Final = 46.0


def plate_signs(c: Canvas, y: float, sign: str) -> None:
    for k in range(COLS * 2):
        x = PLATE_X + PLATE_W * (k + 0.5) / (COLS * 2)
        c.text(x, y + PLATE_H / 2, sign, SIGN)


def dipoles(c: Canvas) -> None:
    for i in range(COLS):
        for j in range(ROWS):
            x = SLAB_X + SLAB_W * (i + 0.5) / COLS
            y = SLAB_TOP + INSET + (SLAB_BOTTOM - SLAB_TOP - 2 * INSET) * (j + 0.5) / ROWS
            c.ellipse(x, y, DIPOLE_RX, DIPOLE_RY, fill="none", stroke=MUTE)
            c.text(x, y - DIPOLE_RY / 2, MINUS, SIGN)
            c.text(x, y + DIPOLE_RY / 2, "+", SIGN)


def bound_charges(c: Canvas) -> None:
    for i in range(COLS * 2):
        x = SLAB_X + SLAB_W * (i + 0.5) / (COLS * 2)
        c.text(x, SLAB_TOP + 8, MINUS, TextStyle(size=SMALL_SIZE, color=YEL, weight="bold"))
        c.text(x, SLAB_BOTTOM - 8, "+", TextStyle(size=SMALL_SIZE, color=YEL, weight="bold"))


def field_arrows(c: Canvas) -> None:
    mid = (SLAB_TOP + SLAB_BOTTOM) / 2
    cases = [("de las placas", 140.0, True, INK), ("de las ligadas", 70.0, False, YEL),
             ("neto", 70.0, True, BLUE)]
    for k, (name, length, down, color) in enumerate(cases):
        x = ARROWS_X + k * ARROW_GAP
        top, bottom = mid - length / 2, mid + length / 2
        c.arrow([(x, top), (x, bottom)] if down else [(x, bottom), (x, top)], color=color)
        c.text(x, SLAB_BOTTOM + 24 + (k % 2) * 16, name,
               TextStyle(size=SMALL_SIZE, color=color))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    c.rect(SLAB_X, SLAB_TOP, SLAB_W, SLAB_BOTTOM - SLAB_TOP, tone=ACCENT, radius=0)
    c.rect(PLATE_X, TOP_PLATE, PLATE_W, PLATE_H, tone=PLAIN, radius=0)
    c.rect(PLATE_X, BOTTOM_PLATE, PLATE_W, PLATE_H, tone=PLAIN, radius=0)
    plate_signs(c, TOP_PLATE, "+")
    plate_signs(c, BOTTOM_PLATE, MINUS)
    dipoles(c)
    bound_charges(c)
    field_arrows(c)
    c.text(PLATE_X + PLATE_W / 2, TOP_PLATE - 14, f"carga libre +{SIGMA}",
           TextStyle(size=SMALL_SIZE))
    c.text(PLATE_X + PLATE_W / 2, BOTTOM_PLATE + PLATE_H + 14, f"carga libre {MINUS}{SIGMA}",
           TextStyle(size=SMALL_SIZE))
    c.text(ARROWS_X + ARROW_GAP, TOP_PLATE, "campo en el dieléctrico",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    c.line([(SLAB_X + SLAB_W + 6, SLAB_TOP), (SLAB_X + SLAB_W + 6, SLAB_BOTTOM)],
           color=MUTE, width=THIN)
    c.text(SLAB_X + SLAB_W + 12, SLAB_TOP + 8, f"{MINUS}{SIGMA}b",
           TextStyle(size=SMALL_SIZE, anchor="start", color=YEL))
    c.text(SLAB_X + SLAB_W + 12, SLAB_BOTTOM - 8, f"+{SIGMA}b",
           TextStyle(size=SMALL_SIZE, anchor="start", color=YEL))
    return c.render()
