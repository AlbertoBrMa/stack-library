"""Capítulo 23: unifilar de la vivienda con el circuito C13 y la sonda del gestor de carga."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_house import RCD_SENSITIVITY_MA
from figures.inst_renewables import ev_station, house_panel, service_entrance
from figures.style import MUTE, THIN
from figures.svg import Canvas

X_MAIN = 90.0
X_C13 = 380.0
BRANCH_XS = (70.0, 220.0)
BUS_GAP = 14.0
LINK_X = 20.0               # x del cable de la consigna, a la izquierda de todo
NOTE = g.NOTE


def _c13(c: Canvas, bus_y: float) -> float:
    """Circuito del punto de recarga; devuelve la y de debajo del punto."""
    q = s.breaker(c, X_C13, bus_y, "C13: 32 A curva C")
    q = s.rcd(c, X_C13, q[1], f"{RCD_SENSITIVITY_MA} mA tipo A")
    c.text(X_C13 + 24, q[1] - 8, "(RDC-DD 6 mA en el SAVE)", NOTE)
    cable_end = q[1] + 60
    g.feeder(c, q, (X_C13, cable_end), "6 mm², 15 m")
    return ev_station(c, X_C13, cable_end, "7,4 kW, modo 3")[1]


def draw() -> str:
    c = Canvas(600, 450)
    entrance = service_entrance(c, X_MAIN, 40, meter="contador", di="DI", iga="IGA",
                                sensor="sonda")
    c.text(X_MAIN + 26, entrance.fuse_bottom - 2, "y protector de sobretensiones transitorias",
           NOTE)
    out = entrance.out
    bus_y = out[1] + BUS_GAP
    c.line([out, (X_MAIN, bus_y)])
    g.bus(c, 40, X_C13 + 30, bus_y)
    house_panel(c, bus_y, BRANCH_XS, X_MAIN + 150)
    bottom = _c13(c, bus_y)
    link_y = bottom + 26
    c.line([(X_MAIN - s.CT_RADIUS, entrance.sensor_y), (LINK_X, entrance.sensor_y),
            (LINK_X, link_y), (X_C13, link_y), (X_C13, bottom)], color=MUTE, width=THIN,
           dashed=True)
    c.text(120, link_y + 16, "consigna del gestor de carga (ciclo del piloto)", NOTE)
    return c.render()
