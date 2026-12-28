"""Capítulo 24: unifilar del centro de transformación de cliente colgado del nudo B3."""

from figures import grid_oneline as g
from figures import inst_symbols as sym
from figures.inst_model_common import U_LINE
from figures.inst_model_supply import CT_KVA, LV_NO_LOAD_KV, MV_KV
from figures.plot_axes import decimal
from figures.style import MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

MT_BUS_Y = 110.0
LINE_CELLS = ((90.0, "desde B2"), (230.0, "hacia B4"))
CLIENT_X = 370.0
BOUNDARY_Y = 225.0
BT_BUS_GAP = 16.0
OUTGOING = (300.0, 440.0)
EARTH_Y = 525.0
NOTE = g.NOTE
RIGHT_NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
BOX = (40.0, 30.0, 470.0, 185.0)     # centro de seccionamiento: x, y, ancho, alto
MASS_X = 120.0


def _switching_centre(c: Canvas) -> None:
    """Las celdas de línea de la distribuidora y la barra de MT."""
    bx, by, bw, bh = BOX
    c.rect(bx, by, bw, bh, radius=6, dashed=True, width=THIN)
    c.text(bx + 8, by - 12, "centro de seccionamiento (lo maniobra la distribuidora)", NOTE)
    for x, label in LINE_CELLS:
        c.text(x, by + 14, label, g.MUTED_CENTERED)
        out = sym.switch(c, x, by + 30, "")
        c.line([out, (x, MT_BUS_Y)])
    c.text(LINE_CELLS[0][0] + 20, by + 56, "celdas de línea", NOTE)
    g.bus(c, 60, CLIENT_X + 30, MT_BUS_Y)
    c.text(LINE_CELLS[1][0] + 30, MT_BUS_Y + 14, f"{decimal(MV_KV)} kV", NOTE)


def _client_cells(c: Canvas) -> float:
    """Celda de cliente, cable y celda de protección; devuelve la y de la salida de los fusibles."""
    out = sym.switch(c, CLIENT_X, MT_BUS_Y, "celda de cliente")
    out = sym.fuse(c, CLIENT_X, out[1], "fusibles")
    g.feeder(c, out, (CLIENT_X, BOUNDARY_Y + 40), f"cable de {decimal(MV_KV)} kV (del cliente)")
    c.text(CLIENT_X - 12, BOUNDARY_Y + 30, "centro del cliente", RIGHT_NOTE)
    out = sym.switch(c, CLIENT_X, BOUNDARY_Y + 40, "interruptor-seccionador")
    out = sym.fuse(c, CLIENT_X, out[1], "fusibles limitadores 40 A")
    c.text(CLIENT_X + 20, out[1] + 4, "celda de protección", NOTE)
    return out[1]


def _low_voltage(c: Canvas, trafo_bottom: float) -> None:
    bt_y = trafo_bottom + BT_BUS_GAP
    c.line([(CLIENT_X, trafo_bottom), (CLIENT_X, bt_y)])
    g.bus(c, OUTGOING[0] - 30, OUTGOING[1] + 30, bt_y)
    c.text(OUTGOING[0] - 40, bt_y, f"cuadro de BT, {decimal(U_LINE)} V", RIGHT_NOTE)
    for x in OUTGOING:
        p = sym.fuse(c, x, bt_y, "")
        g.load(c, *p)
    c.text(OUTGOING[0] - 60, bt_y + 85, "salidas a la instalación del cliente", NOTE)


def _earths(c: Canvas, trafo_bottom: float) -> None:
    """Tierra de servicio (el neutro) y tierra de protección (las masas), separadas."""
    neutral_x = CLIENT_X + 160
    sym.bond(c, [(CLIENT_X + 12, trafo_bottom - 3), (neutral_x, trafo_bottom - 3),
                 (neutral_x, EARTH_Y)])
    g.ground(c, neutral_x, EARTH_Y)
    c.text(neutral_x - 50, EARTH_Y + 26, "tierra de servicio (neutro)", NOTE)
    for y in (BOUNDARY_Y + 75, trafo_bottom - 30):
        sym.bond(c, [(CLIENT_X - 30, y), (MASS_X, y)])
    sym.bond(c, [(MASS_X, BOUNDARY_Y + 75), (MASS_X, EARTH_Y)])
    g.ground(c, MASS_X, EARTH_Y)
    c.text(MASS_X - 60, EARTH_Y + 26, "tierra de protección (masas)", NOTE)
    c.text(MASS_X + 8, BOUNDARY_Y + 62, "celdas", NOTE)
    c.text(MASS_X + 8, trafo_bottom - 43, "cuba del transformador", NOTE)


def draw() -> str:
    c = Canvas(640, 580)
    _switching_centre(c)
    fuses = _client_cells(c)
    label = f"{CT_KVA} kVA, {decimal(MV_KV)}/{decimal(LV_NO_LOAD_KV)} kV, Dyn11"
    trafo_bottom = g.transformer(c, CLIENT_X, fuses + 14, label)[1]
    _low_voltage(c, trafo_bottom)
    _earths(c, trafo_bottom)
    return c.render()
