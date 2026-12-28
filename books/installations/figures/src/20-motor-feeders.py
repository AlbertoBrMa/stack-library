"""Capítulo 20: tres salidas de motor con las mismas funciones repartidas en aparatos distintos."""

from collections.abc import Callable

from figures import grid_oneline as g
from figures import inst_loads as loads
from figures import inst_symbols as sym
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

BUS_Y = 50.0
COLUMNS = (110.0, 320.0, 530.0)
GAP = 10.0
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)

type Device = Callable[[Canvas, float, float, str], Point]

FEEDERS: tuple[tuple[tuple[tuple[Device, str], ...], tuple[str, ...]], ...] = (
    (((sym.breaker, "guardamotor"), (loads.contactor, "contactor")),
     ("guardamotor: cortocircuito,", "sobrecarga y falta de fase", "contactor: maniobra")),
    (((sym.breaker, "automático D"), (loads.contactor, "contactor"),
      (loads.thermal_relay, "relé térmico")),
     ("automático: cortocircuito", "relé: sobrecarga y falta de fase", "contactor: maniobra")),
    (((sym.fuse, "fusibles aM"), (loads.contactor, "contactor"),
      (loads.thermal_relay, "relé térmico")),
     ("fusibles: cortocircuito", "relé: sobrecarga y falta de fase", "contactor: maniobra")),
)
MOTOR_TOP = 235.0
NOTES_TOP = 322.0
NOTE_STEP = 18.0


def draw() -> str:
    c = Canvas(660, 390)
    g.bus(c, 40, 620, BUS_Y, "barras del CS1, 400 V")
    for x, (devices, notes) in zip(COLUMNS, FEEDERS, strict=True):
        point: Point = (x, BUS_Y)
        for device, label in devices:
            c.line([point, (x, point[1] + GAP)])
            point = device(c, x, point[1] + GAP, label)
        c.line([point, (x, MOTOR_TOP)])
        loads.motor(c, x, MOTOR_TOP, "M1 4 kW")
        for k, text in enumerate(notes):
            c.text(x, NOTES_TOP + NOTE_STEP * k, text, NOTE)
    return c.render()
