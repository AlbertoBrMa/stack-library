"""Capítulo 23: protección de una celda de litio (chip de protección y dos MOSFET enfrentados)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 6.0
RIGHT = 13.0
B_MINUS = 2.0


def draw() -> str:
    with schem.drawing() as d:
        cell = elm.BatteryCell().up().at((0, 0)).toy(TOP).reverse()
        elm.Label().at((-0.7, TOP / 2)).label("celda", halign="right")
        elm.Label().at((0.25, TOP - 0.4)).label("B+", halign="left", fontsize=SMALL)
        elm.Label().at((0.25, -0.4)).label("B\N{MINUS SIGN}", halign="left", fontsize=SMALL)
        elm.Line().right().at(cell.end).tox(RIGHT)
        elm.Dot(open=True).label("P+", loc="right")
        elm.Line().right(B_MINUS).at(cell.start)
        elm.Dot()
        q1 = elm.NFet().up().anchor("drain")
        elm.Line().right(0.8).at(q1.source)
        elm.Dot()
        elm.Line().right(0.8)
        q2 = elm.NFet().up().flip().anchor("source")
        elm.Line().right().at(q2.drain).tox(RIGHT)
        elm.Dot(open=True).label("P\N{MINUS SIGN}", loc="right")
        chip = elm.Ic(
            pins=[
                elm.IcPin(name="VDD", side="top", slot="1/1"),
                elm.IcPin(name="VSS", side="left", slot="1/1"),
                elm.IcPin(name="OD", side="bottom", slot="1/3"),
                elm.IcPin(name="OC", side="bottom", slot="2/3"),
                elm.IcPin(name="CS", side="bottom", slot="3/3"),
            ],
            size=(7.0, 2.2),
            plblsize=SMALL,
        )
        chip.at((q1.gate[0], 2.6)).anchor("OD").label("chip de protección\n(DW01A)", fontsize=SMALL)
        elm.Line().up().at(chip.VDD).toy(TOP)
        elm.Dot()
        elm.Line().left().at(chip.VSS).tox(B_MINUS)
        elm.Line().down().toy(0)
        elm.Dot()
        elm.Wire("|-").at(chip.OD).to(q1.gate)
        elm.Wire("|-").at(chip.OC).to(q2.gate)
        cs_x = chip.CS[0]
        elm.Line().down().at(chip.CS).toy(0)
        elm.Dot().at((cs_x, 0))
        elm.Label().at((q1.center[0], -0.9)).label("descarga", fontsize=SMALL)
        elm.Label().at((q2.center[0], -0.9)).label("carga", fontsize=SMALL)
    return schem.to_svg(d)
