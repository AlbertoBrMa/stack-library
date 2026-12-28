"""Capítulo 22: unifilar de la vivienda con el inversor híbrido, los paneles y la batería."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_earth import RA_HOUSE
from figures.inst_model_house import HOUSE_IGA, RCD_SENSITIVITY_MA
from figures.inst_model_renewables import PV_KWP
from figures.inst_renewables import (
    CELL_GAP,
    CELLS,
    PANEL_H,
    battery,
    house_panel,
    pv_array,
    service_entrance,
)
from figures.plot_axes import decimal
from figures.style import SMALL_SIZE
from figures.svg import Canvas, TextStyle

X_MAIN = 90.0
BUS_Y_GAP = 14.0
BRANCH_XS = (70.0, 210.0)
X_INV = 360.0
X_PV, X_BAT = 300.0, 430.0
DC_DROP = 22.0              # px del inversor al bus de continua
EARTH_DROP = 170.0          # px del bus de continua a la tierra
BONDING_RISE = 24.0         # px sobre la tierra del puente que une las masas
DC_FUSE_GAP = 6.0
DC_LEAD = 10.0
NOTE = g.NOTE


def _inverter(c: Canvas, bus_y: float) -> float:
    """Salida del inversor con su automático y su diferencial; devuelve la y del bus de CC."""
    p = s.breaker(c, X_INV, bus_y, "25 A")
    p = s.rcd(c, X_INV, p[1], f"{RCD_SENSITIVITY_MA} mA tipo A")
    cable_end = p[1] + 60
    g.feeder(c, p, (X_INV, cable_end), "6 mm², 15 m")
    g.inverter(c, X_INV, cable_end, "inversor híbrido 5 kW")
    dc_y = cable_end + g.INVERTER_SIDE + DC_DROP
    c.line([(X_INV, cable_end + g.INVERTER_SIDE), (X_INV, dc_y)])
    c.line([(X_PV, dc_y), (X_BAT, dc_y)])
    c.text(X_INV + 8, dc_y - 9, "bus de continua", NOTE)
    return dc_y


def _dc_branch(c: Canvas, x: float, dc_y: float, bonding_y: float, label: str) -> None:
    """Fusible de continua y paneles (en X_PV) o batería, con su masa unida a la tierra."""
    p = s.fuse(c, x, dc_y + DC_FUSE_GAP, "protección CC")
    c.line([(x, dc_y), (x, dc_y + DC_FUSE_GAP)])
    top = p[1] + DC_LEAD
    c.line([p, (x, top)])
    if x == X_PV:
        pv_array(c, x, top)
        bottom = top + s.LEAD + PANEL_H
    else:
        battery(c, x, top)
        bottom = top + s.LEAD + CELLS * 2 * CELL_GAP
    anchor, dx = ("end", -34.0) if x == X_PV else ("start", 24.0)
    c.text(x + dx, bottom - 12, label, TextStyle(size=SMALL_SIZE, anchor=anchor))
    s.bond(c, [(x, bottom), (x, bonding_y)])


def draw() -> str:
    c = Canvas(580, 640)
    out = service_entrance(c, X_MAIN, 40, meter="contador bidireccional", di="DI",
                           iga=f"IGA {HOUSE_IGA} A", sensor="sonda", sensor_left=True).out
    bus_y = out[1] + BUS_Y_GAP
    c.line([out, (X_MAIN, bus_y)])
    g.bus(c, 40, X_INV + 30, bus_y)
    house_panel(c, bus_y, BRANCH_XS, X_MAIN + 130)
    dc_y = _inverter(c, bus_y)
    earth_y = dc_y + EARTH_DROP
    bonding_y = earth_y - BONDING_RISE
    for x, label in ((X_PV, f"paneles {decimal(PV_KWP)} kWp"), (X_BAT, "batería 10 kWh")):
        _dc_branch(c, x, dc_y, bonding_y, label)
    s.bond(c, [(X_PV, bonding_y), (X_BAT, bonding_y)])
    s.bond(c, [(X_INV, bonding_y), (X_INV, earth_y)])
    g.ground(c, X_INV, earth_y)
    c.text(X_INV + 18, earth_y + 4, f"tierra de {decimal(RA_HOUSE)} Ω (masas)", NOTE)
    return c.render()
