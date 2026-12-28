"""Capítulo 27: unifilar final de la vivienda de referencia con FV, batería y recarga."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_earth import RA_HOUSE, RA_HOUSE_DRY
from figures.inst_model_house import (
    DESIGNED_CIRCUITS,
    DI_LENGTH,
    FINAL_CPM_FUSE,
    FINAL_IGA,
    FINAL_RCD_GROUPS,
    RCD_SENSITIVITY_MA,
)
from figures.inst_renewables import ev_station, service_entrance
from figures.plot_axes import decimal
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

X_MAIN = 300.0
BUS_GAP = 16.0
FIRST_RCD_X, RCD_STEP = 40.0, 75.0
X_SPD = 420.0
X_C13, X_FV = 520.0, 650.0
NOTE = g.NOTE
SMALL = g.CENTERED
SPD_SIZE = (84.0, 34.0)
EARTH_Y = 520.0
LINE = 15.0
FEEDER_DROP = 50.0
INVERTER_EARTH_DX = 68.0     # px a la derecha del inversor por donde baja su masa
DI_LABEL = f"DI 2\N{MULTIPLICATION SIGN}25 + 25 mm², {decimal(DI_LENGTH)} m"
TA = f"{RCD_SENSITIVITY_MA} mA tipo A"


def _rcd_groups(c: Canvas, bus_y: float) -> None:
    """Los cinco diferenciales con los circuitos de cada uno y su nota común."""
    for k, names in enumerate(FINAL_RCD_GROUPS):
        x = FIRST_RCD_X + k * RCD_STEP
        p = s.rcd(c, x, bus_y)
        c.text(x, p[1] + 12, f"ID{k + 1}", SMALL)
        for j, name in enumerate(names):
            text = f"{name} {DESIGNED_CIRCUITS[name].breaker} A"
            c.text(x, p[1] + 12 + (j + 1) * LINE, text, SMALL)
    c.text(20, bus_y + 125, f"ID1 a ID{len(FINAL_RCD_GROUPS)}: {FINAL_IGA} A, "
           f"{RCD_SENSITIVITY_MA} mA, tipo A; fuga pesimista ≤ 9 mA cada uno", NOTE)


def _protector(c: Canvas, x: float, y: float) -> None:
    out = s.breaker(c, x, y, "respaldo")
    out = s.surge_protector(c, x, out[1], ["transitorias", "y temporales"], SPD_SIZE)
    s.bond(c, [out, (x, EARTH_Y)])


def _outgoing(c: Canvas, x: float, bus_y: float, breaker: str, cable: str) -> float:
    """Salida con automático, diferencial y cable; devuelve la y del final del cable."""
    p = s.breaker(c, x, bus_y, breaker)
    p = s.rcd(c, x, p[1], TA)
    end = p[1] + FEEDER_DROP
    g.feeder(c, p, (x, end), cable)
    return end


def _generation(c: Canvas, bus_y: float) -> tuple[Point, float]:
    """Recarga e inversor; devuelve el pie del punto de recarga y la x de la masa del inversor."""
    station = ev_station(c, X_C13, _outgoing(c, X_C13, bus_y, "C13 16 A", "2,5 mm², 15 m"),
                         "3,7 kW")
    end = _outgoing(c, X_FV, bus_y, "CFV 25 A", "6 mm², 15 m")
    g.inverter(c, X_FV, end, "")
    c.text(X_FV, end + g.INVERTER_SIDE + 16, "inversor 5 kW", SMALL)
    c.text(X_FV, end + g.INVERTER_SIDE + 31, "+ batería 10 kWh", SMALL)
    bottom = end + g.INVERTER_SIDE
    mass_x = X_FV + INVERTER_EARTH_DX
    s.bond(c, [(X_FV + g.INVERTER_SIDE / 2, bottom - 6), (mass_x, bottom - 6), (mass_x, EARTH_Y)])
    return station, mass_x


def draw() -> str:
    c = Canvas(740, 560)
    out = service_entrance(c, X_MAIN, 40, meter="contador bidireccional", di=DI_LABEL,
                           iga=f"IGA {FINAL_IGA} A", sensor="sonda",
                           fuse_rating=FINAL_CPM_FUSE).out
    c.text(X_MAIN - 14, 59, "protector de transitorias antes del contador",
           TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    bus_y = out[1] + BUS_GAP
    c.line([out, (X_MAIN, bus_y)])
    g.bus(c, 20, X_FV + 40, bus_y)
    c.text(X_MAIN + 40, bus_y - 12, "cuadro general de mando y protección", NOTE)
    _rcd_groups(c, bus_y)
    _protector(c, X_SPD, bus_y)
    station, mass_x = _generation(c, bus_y)
    s.bond(c, [station, (X_C13, EARTH_Y)])
    s.bond(c, [(X_SPD, EARTH_Y), (mass_x, EARTH_Y)])
    g.ground(c, X_SPD, EARTH_Y)
    c.text(X_SPD + 20, EARTH_Y + 18, f"tierra de las masas: RA = {decimal(RA_HOUSE)} Ω "
           f"({decimal(RA_HOUSE_DRY)} Ω en seco)", NOTE)
    return c.render()
