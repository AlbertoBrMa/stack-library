"""Capítulo 1: corte de una placa de dos capas con un THT, una vía y un SMD."""

from figures.pcb_copper import COPPER, DIELECTRIC
from figures.style import BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

LEFT, RIGHT = 30.0, 630.0
SUB_TOP, SUB_BOT = 170.0, 240.0
CU = 8.0
MASK = 5.0
WALL = 4.0
MASK_TONE = Tone(BLUE, BLUE)
SOLDER = Tone(MUTE, MUTE)
HOLE = Tone(BG, BG)
SMALL = TextStyle(size=SMALL_SIZE)
NOTE_R = TextStyle(size=SMALL_SIZE, anchor="end")


def copper(c: Canvas, x0: float, x1: float, top: bool) -> None:
    y = SUB_TOP - CU if top else SUB_BOT
    c.rect(x0, y, x1 - x0, CU, tone=COPPER, radius=0, width=0)


def mask(c: Canvas, x0: float, x1: float, top: bool, over_copper: bool) -> None:
    lift = CU if over_copper else 0.0
    y = SUB_TOP - lift - MASK if top else SUB_BOT + lift
    c.rect(x0, y, x1 - x0, MASK, tone=MASK_TONE, radius=0, width=0)


def plated_hole(c: Canvas, x: float, drill: float, ring: float) -> None:
    """Taladro metalizado: barril de cobre y una corona en cada cara."""
    copper(c, x - ring / 2, x + ring / 2, top=True)
    copper(c, x - ring / 2, x + ring / 2, top=False)
    c.rect(x - drill / 2 - WALL, SUB_TOP, drill + 2 * WALL, SUB_BOT - SUB_TOP,
           tone=COPPER, radius=0, width=0)
    c.rect(x - drill / 2, SUB_TOP - CU, drill, SUB_BOT - SUB_TOP + 2 * CU,
           tone=HOLE, radius=0, width=0)


def leader(c: Canvas, x0: float, y0: float, x1: float, y1: float) -> None:
    c.line([(x0, y0), (x1, y1)], color=MUTE, width=THIN)


THT = 110.0
VIA = 330.0
PADS = (470.0, 560.0)


def fillets(c: Canvas, x: float, y: float, down: float) -> None:
    """Meniscos de soldadura a los dos lados de la patilla, hacia arriba (-1) o abajo (+1)."""
    for side in (-1, 1):
        c.polygon([(x + side * 22, y), (x + side * 2, y + down * 12), (x + side * 2, y)], fill=MUTE)


def draw_tht(c: Canvas) -> None:
    tht = THT
    plated_hole(c, tht, 14, 44)
    copper(c, tht + 22, 210, top=False)
    c.rect(tht - 2, 95, 4, SUB_BOT + CU + 10 - 95, tone=Tone(INK, INK), radius=0, width=0)
    c.rect(tht - 48, 55, 96, 40, tone=PLAIN)
    c.text(tht, 75, "componente", SMALL)
    fillets(c, tht, SUB_TOP - CU, -1)
    fillets(c, tht, SUB_BOT + CU, 1)
    c.rect(tht - 7, SUB_TOP - CU, 5, SUB_BOT - SUB_TOP + 2 * CU, tone=SOLDER, radius=0, width=0)
    c.rect(tht + 2, SUB_TOP - CU, 5, SUB_BOT - SUB_TOP + 2 * CU, tone=SOLDER, radius=0, width=0)


def draw_via_and_smd(c: Canvas) -> None:
    """Vía tapada (pista arriba a la izquierda, abajo a la derecha) y un componente SMD."""
    copper(c, 250, VIA, top=True)
    plated_hole(c, VIA, 8, 24)
    copper(c, VIA, 410, top=False)
    pads = PADS
    for x in pads:
        copper(c, x - 14, x + 14, top=True)
    c.rect(470, SUB_TOP - CU - 18, 90, 18, tone=PLAIN, radius=2)
    for x, sign in ((pads[0], -1), (pads[1], 1)):
        edge = x - 14 if sign < 0 else x + 14
        body = x
        c.polygon([(edge, SUB_TOP - CU), (body, SUB_TOP - CU), (body, SUB_TOP - CU - 16)],
                  fill=MUTE)


def draw_mask(c: Canvas) -> None:
    """La máscara cubre el sustrato y las pistas, salvo las almohadillas; encima, la serigrafía."""
    tht, pads = THT, PADS
    mask(c, LEFT, tht - 22, True, False)
    mask(c, tht + 22, 250, True, False)
    mask(c, 250, VIA + 12, True, True)
    mask(c, VIA + 12, pads[0] - 14, True, False)
    mask(c, pads[0] + 14, pads[1] - 14, True, False)
    mask(c, pads[1] + 14, RIGHT, True, False)
    mask(c, LEFT, tht - 22, False, False)
    mask(c, tht + 22, 210, False, True)
    mask(c, 210, VIA - 12, False, False)
    mask(c, VIA - 12, 410, False, True)
    mask(c, 410, RIGHT, False, False)

    c.rect(392, SUB_TOP - MASK - 13, 30, 13, tone=Tone(BG, INK), radius=2, width=THIN)
    c.text(407, SUB_TOP - MASK - 6.5, "R1", TextStyle(size=SMALL_SIZE, weight="600"))


def draw_labels(c: Canvas) -> None:
    tht, pads = THT, PADS
    c.text(480, 205, "FR-4, 1,6 mm (sin escala)", SMALL)
    leader(c, 250, SUB_TOP - CU / 2, 225, 125)
    c.text(225, 118, "cobre, 35 \N{MICRO SIGN}m", SMALL)
    leader(c, 300, SUB_TOP - CU - MASK / 2, 300, 100)
    c.text(300, 92, "máscara (verde en la placa)", SMALL)
    leader(c, 407, SUB_TOP - MASK - 13, 440, 70)
    c.text(440, 62, "serigrafía", SMALL)
    leader(c, 330, SUB_BOT + CU, 330, 285)
    c.text(330, 295, "vía tapada por la máscara", SMALL)
    leader(c, tht + WALL + 7, 205, 165, 290)
    c.text(165, 300, "barril de cobre y soldadura", SMALL)
    c.text(tht, 335, "agujero pasante (THT)", TextStyle(weight="600"))
    c.text(515, 335, "montaje superficial (SMD)", TextStyle(weight="600"))
    c.text(500, 110, "componente", SMALL)
    leader(c, 500, 118, 500, SUB_TOP - CU - 18)
    leader(c, pads[1] + 10, SUB_TOP - CU / 2, 600, 134)
    c.text(625, 112, "almohadilla", NOTE_R)
    c.text(625, 126, "con acabado", NOTE_R)


def draw() -> str:
    c = Canvas(660, 360)
    c.rect(LEFT, SUB_TOP, RIGHT - LEFT, SUB_BOT - SUB_TOP, tone=DIELECTRIC, radius=0, width=THIN)
    draw_tht(c)
    draw_via_and_smd(c)
    draw_mask(c)
    draw_labels(c)
    return c.render()
