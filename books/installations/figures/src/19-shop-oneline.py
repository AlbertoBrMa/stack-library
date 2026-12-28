"""Capítulo 19: esquema unifilar del local comercial de referencia (solución del proyecto)."""

from figures import grid_oneline as g
from figures import inst_loads as loads
from figures import inst_symbols as s
from figures.inst_model_faults import SHOP_DI
from figures.inst_protection import chain
from figures.plot_axes import decimal
from figures.style import SMALL_SIZE
from figures.svg import Canvas, TextStyle

IN_X, IN_Y = 90.0, 20.0
DI_DROP = 46.0                # px de la derivación individual en el dibujo
BUS_GAP = 14.0
STUB = 16.0
SPD_SIZE = (30.0, 22.0)
SPD_X = 140.0
NOTE = g.CENTERED
SMALL = g.MUTED_CENTERED
NOTE_STEP = 17.0
DASH = "\N{EN DASH}"
TIMES = "\N{MULTIPLICATION SIGN}"
GROUPS = (
    (250.0, ("A1, A2, A3: C10 y 30 mA", "cada uno (un tercio de la sala)",
             "A4, A5, A6: C10, un 30 mA")),
    (440.0, (f"T1{DASH}T4, R1{DASH}R3: C16", "W1: C10", "30 mA por grupos")),
)
CS1_X = 610.0
CS1_FEEDER = 40.0
CS1_LOADS = ((500.0, "C32", "C1 15 kW"), (580.0, "C10", "R4 3 kW"),
             (660.0, "guardamotor", "M1 4 kW"))


def _entrance(c: Canvas) -> float:
    """CPM, derivación individual e IGA hasta la barra del cuadro general; devuelve su y."""
    end = chain(c, IN_X, IN_Y, [("fuse", "CPM: gG 100 A"), ("meter", "contador")])
    section, metres = SHOP_DI
    g.feeder(c, end, (IN_X, end[1] + DI_DROP),
             f"derivación individual RZ1-K 4{TIMES}{decimal(section)} + 16, {decimal(metres)} m")
    end = chain(c, IN_X, end[1] + DI_DROP, [("breaker", "IGA C63 4P")])
    bus_y = end[1] + BUS_GAP
    c.line([end, (IN_X, bus_y)])
    g.bus(c, 60, 720, bus_y, "")
    c.text(720, bus_y - 16, "cuadro general (oficina)", TextStyle(size=SMALL_SIZE, anchor="end"))
    return bus_y


def _protector(c: Canvas, bus_y: float) -> None:
    c.line([(SPD_X, bus_y), (SPD_X, bus_y + STUB)])
    out = s.surge_protector(c, SPD_X, bus_y + STUB, ["T2"], SPD_SIZE)
    c.line([out, (SPD_X, out[1] + STUB)])
    g.ground(c, SPD_X, out[1] + STUB)
    c.text(SPD_X, out[1] + 2 * STUB + 8, "protector", SMALL)


def draw() -> str:
    c = Canvas(760, 480)
    bus_y = _entrance(c)
    _protector(c, bus_y)
    for x, notes in GROUPS:
        out = chain(c, x, bus_y, [("rcd", "S 300 mA")])
        for k, text in enumerate(notes):
            c.text(x + 40, out[1] + 14 + k * NOTE_STEP, text, NOTE)
    out = chain(c, CS1_X, bus_y, [("breaker", "C50 4P"), ("rcd", "S 300 mA")])
    g.feeder(c, out, (CS1_X, out[1] + CS1_FEEDER), "RZ1-K 5G10, 25 m")
    cs1_y = out[1] + CS1_FEEDER
    g.bus(c, 470, 720, cs1_y, "")
    c.text(470, cs1_y - 16, "CS1 (almacén)", TextStyle(size=SMALL_SIZE, anchor="start"))
    for x, device, load in CS1_LOADS:
        out = chain(c, x, cs1_y, [("breaker", device)])
        c.line([out, (x, out[1] + 30)])
        loads.motor(c, x, out[1] + 30, "")
        c.text(x, out[1] + 82, load, NOTE)
    return c.render()
