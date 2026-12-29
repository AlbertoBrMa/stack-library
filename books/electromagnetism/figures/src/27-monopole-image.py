"""Capítulo 27: el monopolo sobre un plano de masa y su dipolo equivalente con la imagen."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, Point, TextStyle

WIDTH, HEIGHT = 640, 360
LEFT_X, RIGHT_X = 170, 470          # eje de cada dibujo
GROUND_Y, H = 200, 120              # plano (o punto de alimentación) y altura del monopolo
SOURCE_R = 9
HATCH_DEPTH, HATCH_STEP, PLANE_HALF = 12, 10, 120
ARROW_DX, ARROW_LEN = 14, 50
DIM_DX = 105                        # cota de la altura, a la izquierda de las líneas de campo
FIELD = ((110, 45), (140, 80))      # (altura del arranque en el hilo, distancia al pie)
TITLE_Y = 28
LABEL = TextStyle(size=SMALL_SIZE, color=MUTE)


def source(c: Canvas, x: float, y: float) -> None:
    c.circle(x, y, SOURCE_R, fill="none", stroke=INK)
    c.path(f"M {x - 5} {y} q 2.5 -5 5 0 t 5 0", stroke=INK, width=THIN)


def plane(c: Canvas) -> None:
    left, right = LEFT_X - PLANE_HALF, LEFT_X + PLANE_HALF
    c.line([(left, GROUND_Y), (right, GROUND_Y)], color=INK)
    for x in range(left, right, HATCH_STEP):
        c.line([(x + HATCH_DEPTH, GROUND_Y), (x, GROUND_Y + HATCH_DEPTH)], color=MUTE, width=THIN)
    c.text(LEFT_X, GROUND_Y + HATCH_DEPTH + 18, "plano de masa", LABEL)


def current(c: Canvas, x: float, y_low: float, *, dashed: bool = False) -> None:
    start: Point = (x + ARROW_DX, y_low)
    c.arrow([start, (x + ARROW_DX, y_low - ARROW_LEN)], color=YEL, dashed=dashed)


def height(c: Canvas, x: float, y0: float, y1: float) -> None:
    c.arrow([(x, (y0 + y1) / 2), (x, y0)], color=MUTE, width=THIN)
    c.arrow([(x, (y0 + y1) / 2), (x, y1)], color=MUTE, width=THIN)
    c.backdrop(x - 9, (y0 + y1) / 2 - 9, 18, 18, radius=3)
    c.text(x, (y0 + y1) / 2, "h", TextStyle(italic=True, color=MUTE))


def field_lines(c: Canvas, x: float) -> None:
    for start_y, reach in FIELD:
        y = GROUND_Y - start_y
        for side in (-1, 1):
            end = x + side * reach
            c.path(f"M {x} {y} Q {end} {y} {end} {GROUND_Y}", stroke=BLUE, width=THIN)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    top = GROUND_Y - H
    plane(c)
    for x in (LEFT_X, RIGHT_X):
        field_lines(c, x)
        c.line([(x, GROUND_Y - SOURCE_R), (x, top)], color=INK, width=2.5)
        source(c, x, GROUND_Y)
        current(c, x, GROUND_Y - 35)
        height(c, x - DIM_DX, top, GROUND_Y)
    c.line([(RIGHT_X, GROUND_Y + SOURCE_R), (RIGHT_X, GROUND_Y + H)], color=INK, width=2.5,
           dashed=True)
    current(c, RIGHT_X, GROUND_Y + H - 35, dashed=True)
    height(c, RIGHT_X - DIM_DX, GROUND_Y, GROUND_Y + H)
    c.line([(RIGHT_X - PLANE_HALF, GROUND_Y), (RIGHT_X + PLANE_HALF, GROUND_Y)], color=MUTE,
           width=THIN, dashed=True)
    c.text(RIGHT_X + 22, GROUND_Y + 16, "aquí estaba el plano",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    c.text(RIGHT_X + 30, GROUND_Y + H / 2 + 20, "imagen", TextStyle(anchor="start", color=MUTE))
    c.text(LEFT_X, TITLE_Y, "monopolo sobre un plano de masa", TextStyle(weight="bold"))
    c.text(RIGHT_X, TITLE_Y, "dipolo equivalente (sin plano)", TextStyle(weight="bold"))
    return c.render()
