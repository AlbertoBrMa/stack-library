"""Capítulo 5: la torre de 220 kV de ejemplo, con las imágenes de los conductores."""

from figures.style import BG, INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, Point, TextStyle

SCALE = 9.0                 # px por metro
GROUND = 250.0              # y del suelo en px
CX = 250.0
H = 18.0                    # m, altura media de los conductores
ARM = 20.0                  # m, altura de la cruceta
EARTH_WIRE = 25.0           # m, altura del cable de tierra
PHASES = [(-6.0, "a"), (0.0, "b"), (6.0, "c")]
LABEL = TextStyle(size=SMALL_SIZE, color=INK)
FAINT = TextStyle(size=SMALL_SIZE, color=MUTE)
FAINT_START = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def px(x: float, h: float) -> Point:
    return CX + x * SCALE, GROUND - h * SCALE


def dimension(c: Canvas, p: Point, q: Point) -> None:
    c.arrow([p, q], color=MUTE, width=THIN, start=True)


def draw() -> str:
    c = Canvas(560, 450)
    c.line([px(-3, 0), px(-1.2, ARM), px(1.2, ARM), px(3, 0)], color=MUTE, width=STROKE)
    c.line([px(-8, ARM), px(8, ARM)], color=MUTE, width=STROKE)
    c.line([px(-1.2, ARM), px(0, EARTH_WIRE), px(1.2, ARM)], color=MUTE, width=STROKE)
    c.line([(30, GROUND), (530, GROUND)], color=INK, width=STROKE)
    c.text(500, GROUND - 12, "suelo", FAINT)
    for x, name in PHASES:
        cx, cy = px(x, H)
        c.line([px(x, ARM), (cx, cy - 6)], color=MUTE, width=THIN)
        c.circle(cx, cy, 6, fill=INK)
        c.text(cx, cy + 20, name, LABEL)
        ix, iy = px(x, -H)
        c.circle(ix, iy, 6, fill=BG, stroke=MUTE)
        c.text(ix + (16 if x > 0 else -16), iy, f"{name}'", FAINT)
    ex, ey = px(0, EARTH_WIRE)
    c.circle(ex, ey, 4, fill=MUTE)
    c.text(ex + 12, ey - 4, "cable de tierra", FAINT_START)
    c.text(px(6, -H)[0] + 34, px(0, -H)[1], "imágenes", FAINT_START)
    y_dim = px(0, H)[1] + 48
    dimension(c, (px(-6, 0)[0], y_dim), (px(0, 0)[0], y_dim))
    dimension(c, (px(0, 0)[0], y_dim), (px(6, 0)[0], y_dim))
    c.text(px(-3.8, 0)[0], y_dim - 12, "6 m", FAINT)
    c.text(px(3.8, 0)[0], y_dim - 12, "6 m", FAINT)
    xa = px(-6, 0)[0] - 50
    dimension(c, (xa, GROUND), (xa, px(0, H)[1]))
    c.text(xa - 8, px(0, H / 2)[1], "18 m", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    xb = px(6, 0)[0] + 50
    dimension(c, (xb, px(0, H)[1]), (xb, px(0, -H)[1]))
    c.text(xb + 8, px(0, H / 2)[1], "36 m", FAINT_START)
    return c.render()
