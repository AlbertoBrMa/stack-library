"""Capítulo 6: la fuente regulada del proyecto (LM2940 de 9 a 5 V con 1 A de carga)."""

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
        elm.SourceV().up().at((0, 0)).toy(TOP).label("fuente\n9 V", loc="bottom")
        elm.MeterA().right()
        vin = elm.Dot().label("ent", loc="top")
        elm.Line().right(2.6)
        reg = elm.Ic(pins=REGULATOR_PINS, size=(2.2, 1.4), plblsize=SMALL)
        reg.anchor("vin").label("LM2940-5.0", loc="top")
        elm.Line().down().at(reg.gnd).toy(0)
        elm.Dot()
        elm.Line().right(1.0).at(reg.vout)
        vout = elm.Dot().label("sal", loc="top")
        x_out = vout.center[0]
        elm.Line().right(5.2)
        r2 = elm.Resistor().down().toy(0).label("10 Ω\n10 W", loc="bottom")
        elm.Line().left().at(r2.end).tox(0)
        r1_x = x_out + 3.4
        elm.Resistor().down().at((r1_x, TOP)).toy(0).label("10 Ω\n10 W", loc="bottom")
        elm.Dot().at((r1_x, TOP))
        elm.Dot().at((r1_x, 0))
        # Condensadores y voltímetros.
        elm.Capacitor().down().at((vin.center[0] + 1.3, TOP)).toy(0)
        elm.Label().at((vin.center[0] + 1.85, 1.6)).label(f"0,47\n{MU}F", fontsize=SMALL)
        elm.Dot().at((vin.center[0] + 1.3, TOP))
        elm.Dot().at((vin.center[0] + 1.3, 0))
        elm.Capacitor(polar=True).down().at((x_out + 1.4, TOP)).toy(0)
        elm.Label().at((x_out + 2.05, 1.6)).label(f"47 {MU}F\n25 V", fontsize=SMALL)
        elm.Dot().at((x_out + 1.4, TOP))
        elm.Dot().at((x_out + 1.4, 0))
        elm.MeterV().down().at(vin.center).toy(0).label("V1", loc="top")
        elm.Dot().at((vin.center[0], 0))
        elm.MeterV().down().at(vout.center).toy(0).label("V2", loc="top")
        elm.Dot().at((x_out, 0))
        elm.Ground().theta(0).at((0.8, 0))
    return schem.to_svg(d)
