"""Capítulo 1: la práctica de la mesa (un LM7805 de 12 a 5 V con su carga y los instrumentos)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.0
SMALL = 12
MU = "\N{MICRO SIGN}"

REGULATOR_PINS = [
    elm.IcPin(name="IN", side="left", pin="1", anchorname="vin"),
    elm.IcPin(name="OUT", side="right", pin="3", anchorname="vout"),
    elm.IcPin(name="GND", side="bottom", pin="2", anchorname="gnd"),
]


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("fuente\n12 V", loc="bottom")
        elm.MeterA().right()
        vin = elm.Dot().label("ent", loc="top")
        elm.Line().right(2.6)
        reg = elm.Ic(pins=REGULATOR_PINS, size=(2.2, 1.4), plblsize=SMALL)
        reg.anchor("vin").label("LM7805", loc="top")
        elm.Line().down().at(reg.gnd).toy(0)
        elm.Dot()
        elm.Line().right(1.0).at(reg.vout)
        vout = elm.Dot().label("sal", loc="top")
        elm.Line().right(3.2)
        load = elm.Resistor().down().toy(0).label("carga\n47 Ω, 2 W", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        # Condensadores y voltímetros.
        elm.Capacitor().down().at((vin.center[0] + 1.3, TOP)).toy(0)
        elm.Label().at((vin.center[0] + 1.85, 1.6)).label(f"0,22\n{MU}F", fontsize=SMALL)
        elm.Dot().at((vin.center[0] + 1.3, TOP))
        elm.Dot().at((vin.center[0] + 1.3, 0))
        elm.Capacitor().down().at((vout.center[0] + 1.3, TOP)).toy(0)
        elm.Label().at((vout.center[0] + 1.85, 1.6)).label(f"0,1\n{MU}F", fontsize=SMALL)
        elm.Dot().at((vout.center[0] + 1.3, TOP))
        elm.Dot().at((vout.center[0] + 1.3, 0))
        elm.MeterV().down().at(vin.center).toy(0).label("V1", loc="top")
        elm.Dot().at((vin.center[0], 0))
        elm.MeterV().down().at(vout.center).toy(0).label("V2", loc="top")
        elm.Dot().at((vout.center[0], 0))
        elm.Ground().theta(0).at((0.8, 0))
    return schem.to_svg(d)
