"""Capítulo 21: batería automática de condensadores en el cuadro general del local."""

from figures import grid_oneline as g
from figures import inst_loads as loads
from figures import inst_symbols as sym
from figures.grid_oneline import NOTE
from figures.style import ACCENT, BLUE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

BUS_Y = 130.0
INCOMER_X = 380.0
LOAD_X = 60.0
BANK_X = 520.0
BANK_BUS_Y = 205.0
STEPS = ((410.0, "2,5 kvar"), (520.0, "2,5 kvar"), (630.0, "5 kvar"))
GAP = 10.0
REG = (240.0, 190.0, 120.0, 44.0)    # x, y, ancho y alto del regulador
REG_TEXT = TextStyle(size=SMALL_SIZE, color=BLUE)
LOAD_NOTES = ("alumbrado, tomas,", "refrigeración,", "climatización, M1")


def _control(c: Canvas, points: list[tuple[float, float]]) -> None:
    c.line(points, color=BLUE, width=THIN, dashed=True)


def draw() -> str:
    c = Canvas(700, 340)
    c.text(INCOMER_X + 10, 18, "derivación individual", NOTE)
    ct = loads.current_transformer(c, INCOMER_X, 30, "TI")
    c.line([ct, (INCOMER_X, BUS_Y)])
    g.bus(c, 30, 670, BUS_Y, "barras del cuadro general, 400 V")
    out = sym.breaker(c, LOAD_X, BUS_Y)
    g.load(c, *out)
    for k, text in enumerate(LOAD_NOTES):
        c.text(LOAD_X - 20, out[1] + 50 + 16 * k, text, NOTE)
    out = sym.breaker(c, BANK_X, BUS_Y, "automático de la batería")
    c.line([out, (BANK_X, BANK_BUS_Y)])
    c.line([(STEPS[0][0], BANK_BUS_Y), (STEPS[-1][0], BANK_BUS_Y)])
    contactor_y = BANK_BUS_Y + GAP + 18
    for x, rating in STEPS:
        c.line([(x, BANK_BUS_Y), (x, BANK_BUS_Y + GAP)])
        point = loads.contactor(c, x, BANK_BUS_Y + GAP, "")
        point = loads.reactor(c, *point, "7 %")
        loads.capacitor(c, *point, rating)
    rx, ry, rw, rh = REG
    c.rect(rx, ry, rw, rh, tone=ACCENT, radius=4)
    c.text(rx + rw / 2, ry + rh / 2 - 8, "regulador", REG_TEXT)
    c.text(rx + rw / 2, ry + rh / 2 + 8, "de reactiva", REG_TEXT)
    ct_y = 30 + 8 + 7
    _control(c, [(INCOMER_X - 7, ct_y), (rx + 20, ct_y), (rx + 20, ry)])
    c.text(rx + 26, 75, "corriente", NOTE)
    _control(c, [(rx + rw - 20, BUS_Y), (rx + rw - 20, ry)])
    c.text(rx + rw - 14, BUS_Y + 30, "tensión", NOTE)
    _control(c, [(rx + rw, contactor_y), (STEPS[-1][0] - 9, contactor_y)])
    c.text(rx, ry + rh + 16, "órdenes a los contactores", NOTE)
    return c.render()
