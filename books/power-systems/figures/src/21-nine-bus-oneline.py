"""Capítulo 21: la red de nueve nudos del WSCC, con la falta en el nudo 7 y la línea 5-7."""

from figures import grid_oneline as g
from figures.grid_model import S_BASE_MVA
from figures.grid_model_nine import NINE_LINES, NINE_LOADS, NINE_MVA, NineLine
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, anchor="middle", color=MUTE)
LINE_NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)
GEN_LEFT = TextStyle(size=SMALL_SIZE, anchor="end", color=INK)
Y_TOP, Y_MID, Y_LOW = 150.0, 370.0, 460.0
TRAFO_LEAD = 12.0       # cable entre una barra y el transformador que cuelga de ella
GEN_LEAD = 14.0         # cable entre la barra del generador y el generador
GEN_BUS_HALF = 28.0
BREAKER_DROP = 18.0     # de la barra al interruptor de la línea 5-7
GEN_CENTER = TRAFO_LEAD + g.transformer_length() + TRAFO_LEAD + GEN_LEAD + g.GEN_RADIUS
OPENED = (5, 7)
FAULTED_BUS = 7


def _line(start: int, end: int) -> NineLine:
    return next(ln for ln in NINE_LINES if {ln.start, ln.end} == {start, end})


def _gen_label(gen: int) -> str:
    return f"G{gen}: {decimal(NINE_MVA[gen - 1])} MVA"


def _gen_below(c: Canvas, x: float, y_bus: float, gen: int, label: str) -> None:
    """Transformador que baja desde una barra hasta la barra del generador y el generador."""
    c.line([(x, y_bus), (x, y_bus + TRAFO_LEAD)])
    low = g.transformer(c, x, y_bus + TRAFO_LEAD)
    c.line([low, (x, low[1] + TRAFO_LEAD)])
    y_gen_bus = low[1] + TRAFO_LEAD
    g.bus(c, x - GEN_BUS_HALF, x + GEN_BUS_HALF, y_gen_bus, str(gen))
    c.line([(x, y_gen_bus), (x, y_gen_bus + GEN_LEAD)])
    g.generator(c, x, y_gen_bus + GEN_LEAD, label)


def _path(c: Canvas, points: list[Point], ends: tuple[int, int], at: Point) -> None:
    c.line(points)
    c.text(at[0], at[1], _line(*ends).name, LINE_NOTE)


def _load(c: Canvas, x: float, y: float, bus: int) -> None:
    g.load(c, x, y, NINE_LOADS[bus].name)


def _loads_note() -> str:
    parts = [f"{ld.name} {ld.s.real * S_BASE_MVA:g} MW + {ld.s.imag * S_BASE_MVA:g} Mvar"
             for ld in sorted(NINE_LOADS.values())]
    return "Cargas: " + "; ".join(parts)


def _opened_line(c: Canvas, x: float) -> None:
    """La línea que se abre, entre sus dos interruptores, con la falta junto al nudo 7."""
    top = g.breaker(c, x, Y_TOP + BREAKER_DROP)
    c.line([(x, Y_TOP), (x, Y_TOP + BREAKER_DROP)])
    c.line([top, (x, Y_MID - 28)])
    bottom = g.breaker(c, x, Y_MID - 28)
    c.line([bottom, (x, Y_MID)])
    c.text(x + g.LABEL_GAP, Y_TOP + 110, _line(*OPENED).name,
           TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE))
    g.fault_mark(c, x, Y_TOP + 50, f"falta junto al nudo {FAULTED_BUS}", color=BLUE)


def draw() -> str:
    c = Canvas(680, 640)
    g.bus(c, 30, 260, Y_TOP, "7")
    g.bus(c, 280, 400, Y_TOP - 70, "8")
    g.bus(c, 420, 650, Y_TOP, "9")
    _gen_below(c, 60, Y_TOP, 2, _gen_label(2))
    _gen_below(c, 620, Y_TOP, 3, "")
    c.text(620 - g.GEN_RADIUS - g.LABEL_GAP, Y_TOP + GEN_CENTER, _gen_label(3), GEN_LEFT)
    _path(c, [(245, Y_TOP), (245, Y_TOP - 35), (295, Y_TOP - 35), (295, Y_TOP - 70)], (7, 8),
          (205, Y_TOP - 47))
    _path(c, [(385, Y_TOP - 70), (385, Y_TOP - 35), (435, Y_TOP - 35), (435, Y_TOP)], (8, 9),
          (443, Y_TOP - 47))
    _load(c, 340, Y_TOP - 70, 8)
    g.bus(c, 130, 270, Y_MID, "5")
    g.bus(c, 410, 550, Y_MID, "6")
    _opened_line(c, 200)
    _path(c, [(480, Y_TOP), (480, Y_MID)], (6, 9), (488, Y_TOP + 110))
    _load(c, 240, Y_MID, 5)
    _load(c, 440, Y_MID, 6)
    g.bus(c, 280, 400, Y_LOW, "4")
    _path(c, [(150, Y_MID), (150, Y_LOW - 40), (300, Y_LOW - 40), (300, Y_LOW)], (4, 5),
          (190, Y_LOW - 52))
    _path(c, [(530, Y_MID), (530, Y_LOW - 40), (380, Y_LOW - 40), (380, Y_LOW)], (4, 6),
          (450, Y_LOW - 52))
    _gen_below(c, 340, Y_LOW, 1, _gen_label(1))
    c.text(340, 598, _loads_note(), NOTE)
    c.text(340, 620, f"Los interruptores de la línea {_line(*OPENED).name} son los que despejan "
           "la falta", NOTE)
    return c.render()
