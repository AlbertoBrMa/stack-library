"""Capítulo 5: las capas de una huella (SOT-223-3_TabPin2 de KiCad 10, a escala)."""

from figures.pcb_copper import COPPER
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

S = 34  # píxeles por milímetro
OX, OY = 200, 190  # dónde cae el origen de la huella
PADS = [  # (número, x, y, largo, alto) en mm, leídos del .kicad_mod
    ("1", -3.15, -2.3, 2.0, 1.5),
    ("2", -3.15, 0.0, 2.0, 1.5),
    ("3", -3.15, 2.3, 2.0, 1.5),
    ("2", 3.15, 0.0, 2.0, 3.8),
]
SMALL = TextStyle(size=SMALL_SIZE, anchor="start")
NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)


def px(x: float, y: float) -> tuple[float, float]:
    return OX + x * S, OY + y * S


def footprint(c: Canvas) -> None:
    x0, y0 = px(-4.4, -3.6)
    c.rect(x0, y0, 8.8 * S, 7.2 * S, tone=Tone("none", MUTE), radius=0, dashed=True, width=THIN)
    body = [
        (-1.85, -2.35),
        (-0.85, -3.35),
        (1.85, -3.35),
        (1.85, 3.35),
        (-1.85, 3.35),
        (-1.85, -2.35),
    ]
    c.line([px(x, y) for x, y in body], color=BLUE, width=THIN)
    for number, x, y, w, h in PADS:
        left, top = px(x - w / 2, y - h / 2)
        c.rect(left, top, w * S, h * S, tone=COPPER, radius=0.25 * min(w, h) * S, width=THIN)
        c.text(*px(x, y), number, TextStyle(weight="600", color="var(--bg, #faf8f4)"))
    silk = [
        [(-1.85, -3.41), (1.91, -3.41), (1.91, -2.15)],
        [(-1.85, 3.41), (1.91, 3.41), (1.91, 2.15)],
    ]
    for segment in silk:
        c.line([px(x, y) for x, y in segment], color=INK, width=2.2)
    triangle = [(-3.13, -3.31), (-3.37, -3.64), (-2.89, -3.64)]
    c.polygon([px(x, y) for x, y in triangle], fill=INK)
    c.circle(*px(0, 0), 3, fill=MUTE)


def callouts(c: Canvas) -> None:
    x = 380
    rows = [
        (
            40,
            "F.CrtYd: courtyard, 8,8 \N{MULTIPLICATION SIGN} 7,2 mm",
            "nada más puede entrar aquí",
            MUTE,
            True,
        ),
        (
            100,
            "F.Cu + F.Mask + F.Paste: pads",
            "1,5 \N{MULTIPLICATION SIGN} 2 mm; el de la lengüeta, 3,8 \N{MULTIPLICATION SIGN} 2",
            "var(--yel, #b8890b)",
            False,
        ),
        (
            160,
            "F.Fab: el cuerpo, 3,7 \N{MULTIPLICATION SIGN} 6,7 mm",
            "con el chaflán del pin 1",
            BLUE,
            False,
        ),
        (220, "F.SilkS: serigrafía", "y el triángulo que señala el pin 1", INK, False),
    ]
    for y, title, detail, color, dashed in rows:
        c.line([(x, y), (x + 24, y)], color=color, width=2.2, dashed=dashed)
        c.text(x + 32, y - 8, title, SMALL)
        c.text(x + 32, y + 9, detail, NOTE)
    c.circle(x + 12, 280, 3, fill=MUTE)
    c.text(x + 32, 272, "origen de la huella", SMALL)
    c.text(x + 32, 289, "en el centro del cuerpo", NOTE)


def draw() -> str:
    c = Canvas(660, 345)
    footprint(c)
    callouts(c)
    c.text(
        OX,
        334,
        "escala: 1 mm = 34 px; ejes como en KiCad (y hacia abajo)",
        TextStyle(size=SMALL_SIZE, color=MUTE),
    )
    return c.render()
