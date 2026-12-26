"""Capítulo 21: dos maneras de panelizar seis placas de led-demo (corte en V y pestañas)."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

K = 4.6               # px por mm
BW, BH = 30 * K, 20 * K
RAIL = 6 * K
GAP = 2.4 * K         # hueco fresado entre placas en el panel con pestañas
NOTE = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
TITLE = TextStyle(anchor="start", weight="600")
BOARD = Tone(YEL_BG, YEL)


def rails(c: Canvas, x: float, y: float, w: float, h: float) -> None:
    c.rect(x, y, w, h, tone=Tone(BG, INK), radius=2, width=THIN)
    for top in (y, y + h - RAIL):
        for k, fx in enumerate((0.08, 0.5, 0.92)):
            cx, cy = x + w * fx, top + RAIL / 2
            if k == 1:
                c.circle(cx, cy, 4, fill=YEL)            # fiducial
            else:
                c.circle(cx, cy, 6, fill="none", stroke=INK)  # agujero de sujeción


def board(c: Canvas, x: float, y: float) -> None:
    c.rect(x, y, BW, BH, tone=BOARD, radius=1, width=THIN)
    c.text(x + BW / 2, y + BH / 2, "led-demo", TextStyle(size=SMALL_SIZE, color=MUTE))


def tabs(c: Canvas, bx: float, by: float) -> None:
    """Pestañas perforadas de una placa: dos arriba, dos abajo y una a cada lado."""
    for tx in (bx + BW * 0.3, bx + BW * 0.7):   # arriba y abajo
        for ty in (by - GAP, by + BH):
            c.rect(tx - 9, ty, 18, GAP, tone=Tone(BG, BG), radius=0, width=0)
            edge = by if ty < by else by + BH
            for k in range(-2, 3):
                c.circle(tx + k * 3.6, edge, 1.2, fill=INK)
    ty = by + BH * 0.5                          # a los lados
    for tx in (bx - GAP, bx + BW):
        c.rect(tx, ty - 9, GAP, 18, tone=Tone(BG, BG), radius=0, width=0)
        edge = bx if tx < bx else bx + BW
        for k in range(-2, 3):
            c.circle(edge, ty + k * 3.6, 1.2, fill=INK)


def vscore_panel(c: Canvas) -> None:
    # Panel con corte en V: placas pegadas, líneas rectas de lado a lado.
    x0, y0 = 20, 40
    w, h = 3 * BW, 2 * BH + 2 * RAIL
    c.text(x0, 20, "Corte en V", TITLE)
    rails(c, x0, y0, w, h)
    for i in range(3):
        for j in range(2):
            board(c, x0 + i * BW, y0 + RAIL + j * BH)
    for i in (1, 2):
        c.line([(x0 + i * BW, y0 - 8), (x0 + i * BW, y0 + h + 8)], color=BLUE, dashed=True)
    for yy in (y0 + RAIL, y0 + RAIL + BH, y0 + RAIL + 2 * BH):
        c.line([(x0 - 8, yy), (x0 + w + 8, yy)], color=BLUE, dashed=True)
    c.text(x0 + w + 18, y0 + 40, "ranuras en V", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                          anchor="start"))
    c.text(x0 + w + 18, y0 + 58, "de lado a lado", NOTE)
    c.text(x0 + w + 18, y0 + 76, "(solo rectas)", NOTE)
    c.text(x0 + w + 18, y0 + 130, "fiducial", TextStyle(size=SMALL_SIZE, color=YEL,
                                                      anchor="start"))
    c.text(x0 + w + 18, y0 + 148, "agujero de sujeción", NOTE)
    c.text(x0 + w + 18, y0 + 166, "(en los rieles)", NOTE)


def tab_panel(c: Canvas) -> None:
    # Panel con pestañas: placas separadas por el fresado y unidas por pestañas perforadas.
    x1, y1 = 20, 350
    w2, h2 = 3 * BW + 4 * GAP, 2 * BH + 3 * GAP + 2 * RAIL
    c.text(x1, 330, "Pestañas con mordiscos de ratón", TITLE)
    rails(c, x1, y1, w2, h2)
    inner_top = y1 + RAIL
    c.rect(x1 + 0.5, inner_top, w2 - 1, h2 - 2 * RAIL, tone=Tone(MUTE, MUTE), radius=0, width=0)
    for i in range(3):
        for j in range(2):
            bx, by = x1 + GAP + i * (BW + GAP), inner_top + GAP + j * (BH + GAP)
            board(c, bx, by)
            tabs(c, bx, by)
    c.text(x1 + w2 + 12, y1 + 40, "hueco fresado", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                            anchor="start"))
    c.text(x1 + w2 + 12, y1 + 58, "pestaña con una", NOTE)
    c.text(x1 + w2 + 12, y1 + 76, "fila de agujeros", NOTE)
    c.text(x1 + w2 + 12, y1 + 94, "(cualquier contorno)", NOTE)


def draw() -> str:
    c = Canvas(640, 640)
    vscore_panel(c)
    tab_panel(c)
    return c.render()
