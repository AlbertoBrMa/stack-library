"""Capítulo 2: la unión PN en equilibrio, con su zona de agotamiento y su campo."""

from figures.style import ACCENT, BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM, YEL
from figures.svg import Canvas, TextStyle

WIDTH = 540
TOP = 44
HEIGHT = 120
ZONE = (230, 310)  # zona de agotamiento
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
ROWS = (TOP + 24, TOP + 60, TOP + 96)


def carriers(c: Canvas, xs: range, *, hole: bool) -> None:
    """Huecos (círculos huecos con +) en P o electrones (círculos llenos) en N."""
    for row, y in enumerate(ROWS):
        for x in xs:
            cx = x + (14 if row % 2 else 0)
            if hole:
                c.circle(cx, y, 7, fill=BG, stroke=YEL)
                c.text(cx, y, "+", TextStyle(size=SMALL_SIZE, color=YEL))
            else:
                c.circle(cx, y, 5, fill=BLUE)


def ions(c: Canvas, x: float, sign: str) -> None:
    for y in ROWS:
        c.rect(x - 8, y - 8, 16, 16, tone=PLAIN, radius=2, width=1)
        c.text(x, y, sign, TextStyle(size=SMALL_SIZE, weight="bold"))


def draw() -> str:
    c = Canvas(WIDTH, 270)
    left, right = 20, WIDTH - 20
    c.rect(left, TOP, ZONE[0] - left, HEIGHT, tone=WARM, radius=0)
    c.rect(ZONE[1], TOP, right - ZONE[1], HEIGHT, tone=ACCENT, radius=0)
    c.rect(ZONE[0], TOP, ZONE[1] - ZONE[0], HEIGHT, tone=PLAIN, radius=0, dashed=True)
    carriers(c, range(44, 200, 34), hole=True)
    carriers(c, range(336, 500, 34), hole=False)
    ions(c, ZONE[0] + 20, "\N{MINUS SIGN}")
    ions(c, ZONE[1] - 20, "+")
    c.text(left, TOP - 16, "P: huecos libres", TextStyle(anchor="start"))
    c.text(sum(ZONE) / 2, TOP - 16, "agotamiento", SMALL)
    c.text(right, TOP - 16, "N: electrones libres", TextStyle(anchor="end"))
    y = TOP + HEIGHT + 24
    c.text(ZONE[0] - 10, y, "iones fijos \N{MINUS SIGN}", TextStyle(size=SMALL_SIZE, anchor="end"))
    c.text(ZONE[1] + 10, y, "iones fijos +", TextStyle(size=SMALL_SIZE, anchor="start"))
    c.arrow([(ZONE[1] - 4, y), (ZONE[0] + 4, y)], color=INK)
    c.text(sum(ZONE) / 2, y + 26, "campo eléctrico, de N a P")
    drift = "empuja a los portadores al revés que la difusión (deriva)"
    c.text(sum(ZONE) / 2, y + 48, drift, SMALL)
    c.text(sum(ZONE) / 2, y + 68, "y deja la tensión de contacto V_bi a través de la zona", SMALL)
    return c.render()
