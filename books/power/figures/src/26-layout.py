"""Capítulo 26: la misma placa del buck dos veces, con un layout malo y uno bueno."""

from figures.style import BLUE, BLUE_BG, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 230
COPPER = 5.0
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")


def part(c: Canvas, x: float, y: float, w: float, h: float, name: str) -> None:
    c.rect(x, y, w, h, tone=PART, radius=3)
    c.text(x + w / 2, y + h / 2, name, TextStyle(size=SMALL_SIZE, weight="600"))


def board(c: Canvas, top: float, title: str) -> None:
    c.text(20, top + 14, title, TextStyle(anchor="start", weight="600"))
    c.rect(20, top + 30, W - 40, 176, tone=Tone("none", MUTE), radius=8, width=THIN)


def bad(c: Canvas, top: float) -> None:
    board(c, top, "Mal: el lazo caliente es grande")
    c.polygon([(80, top + 56), (275, top + 56), (275, top + 180), (80, top + 180)], fill=BLUE_BG)
    c.line(
        [(80, top + 56), (275, top + 56), (275, top + 180), (80, top + 180), (80, top + 56)],
        color=BLUE,
        width=THIN,
        dashed=True,
    )
    c.text(178, top + 118, "lazo caliente", TextStyle(size=SMALL_SIZE, color=BLUE))
    part(c, 60, top + 90, 40, 56, "Cin")
    part(c, 240, top + 60, 56, 40, "M1")
    part(c, 240, top + 136, 56, 36, "D1")
    part(c, 380, top + 92, 90, 46, "L")
    part(c, 520, top + 88, 44, 56, "Cout")
    for pts in (
        [(80, top + 90), (80, top + 70), (240, top + 70)],
        [(296, top + 80), (330, top + 80), (330, top + 115), (380, top + 115)],
        [(330, top + 115), (330, top + 154), (296, top + 154)],
        [(470, top + 115), (520, top + 115)],
        [(240, top + 160), (80, top + 160), (80, top + 146)],
    ):
        c.line(pts, color=YEL, width=COPPER)
    c.line(
        [(542, top + 144), (542, top + 166), (342, top + 166), (342, top + 140)],
        color=MUTE,
        width=THIN,
    )
    c.circle(342, top + 140, 3, fill=MUTE)
    c.text(372, top + 192, "la realimentación pasa junto a sw", SMALL)
    c.line([(160, top + 168), (160, top + 200)], color=MUTE, dashed=True)
    c.text(
        166, top + 196, "ranura en el plano", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    )
    c.text(330, top + 52, "sw", TextStyle(size=SMALL_SIZE, color=YEL))


def good(c: Canvas, top: float) -> None:
    board(c, top, "Bien: Cin, M1 y D1 en un triángulo apretado")
    c.polygon([(150, top + 72), (232, top + 72), (232, top + 150), (150, top + 150)], fill=BLUE_BG)
    c.text(191, top + 172, "lazo caliente mínimo", TextStyle(size=SMALL_SIZE, color=BLUE))
    part(c, 140, top + 88, 30, 48, "Cin")
    part(c, 186, top + 62, 50, 36, "M1")
    part(c, 186, top + 126, 50, 34, "D1")
    c.polygon([(240, top + 96), (290, top + 96), (290, top + 128), (240, top + 128)], fill=YEL)
    c.text(265, top + 82, "sw", TextStyle(size=SMALL_SIZE, color=YEL))
    part(c, 300, top + 89, 90, 46, "L")
    part(c, 440, top + 84, 44, 56, "Cout")
    for pts in (
        [(155, top + 88), (155, top + 80), (186, top + 80)],
        [(155, top + 136), (155, top + 143), (186, top + 143)],
        [(236, top + 80), (252, top + 80), (252, top + 96)],
        [(236, top + 143), (252, top + 143), (252, top + 128)],
        [(290, top + 112), (300, top + 112)],
        [(390, top + 112), (440, top + 112)],
    ):
        c.line(pts, color=YEL, width=COPPER)
    c.line([(462, top + 84), (462, top + 50), (590, top + 50)], color=MUTE, width=THIN)
    c.text(
        586,
        top + 64,
        "realimentación desde Cout,",
        TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE),
    )
    c.text(586, top + 80, "lejos de sw", TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    c.text(400, top + 186, "plano de masa continuo; la vuelta del lazo, justo debajo", SMALL)


def draw() -> str:
    c = Canvas(W, 2 * VIEW)
    bad(c, 0)
    good(c, VIEW)
    return c.render()
