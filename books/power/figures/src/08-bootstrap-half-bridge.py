"""Capítulo 8: el medio puente síncrono con dos MIRLZ44N y su driver con bootstrap."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
UNIT = 3.0  # la unidad de schemdraw por defecto
MU = "\N{MICRO SIGN}"
TOP = 9.5
X_FET = 10.0

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
DRIVER_PINS = [
    elm.IcPin(name="COM", side="left"),
    elm.IcPin(name="IN", side="left"),
    elm.IcPin(name="VCC", side="left"),
    elm.IcPin(name="LO", side="right"),
    elm.IcPin(name="VS", side="right"),
    elm.IcPin(name="VB", side="right"),
    elm.IcPin(name="HO", side="right"),
]


def gate_route(pin: Point, gate: Point, loc: str) -> None:
    """Del pin del driver a la puerta, por una resistencia de 10 Ω."""
    elm.Line().right(1.4).at(pin)
    elm.Resistor().right(1.4).label("10 Ω", loc=loc, fontsize=SMALL)
    elm.Line().right().tox(gate[0] - 0.4)
    elm.Line().down().toy(gate[1])
    elm.Line().right().tox(gate[0])


def output_filter(sw: Point) -> None:
    """La bobina, el condensador de salida y la carga."""
    elm.Line().right(1.6).at(sw)
    elm.Inductor().right(UNIT * 0.9).label(f"L  100 {MU}H", loc="top", fontsize=SMALL)
    out = elm.Dot().label("sal", loc="top")
    elm.Capacitor().down().length(2.0).label(f"Cout\n100 {MU}F", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Line().right(2.4).at(out.center)
    elm.Resistor().down().length(2.0).label("5 Ω", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)


def draw() -> str:
    with schem.drawing() as d:
        drv = elm.Ic(pins=DRIVER_PINS, pinspacing=1.2, edgepadH=0.6, size=(2.6, 5.4),
                     plblsize=SMALL).at((2.0, 1.0))
        drv.label("driver", loc="top")
        elm.Line().left(0.8).at(drv.IN)
        elm.Dot(open=True).label("IN (0/5 V)", loc="left")
        elm.Line().left(0.8).at(drv.COM)
        elm.Ground().theta(0)
        elm.Line().left(1.2).at(drv.VCC)
        vcc = elm.Dot()
        elm.Line().up().toy(TOP)
        elm.Vdd().theta(0).label("12 V")
        # Bootstrap: diodo de VCC a VB y condensador de VB a VS.
        elm.Line().right().at((vcc.center[0], TOP)).tox(drv.VB[0] + 1.0)
        boot = elm.Diode().down().toy(drv.VB[1]).label("Dboot\n1N4148", loc="bottom",
                                                        fontsize=SMALL)
        vb = elm.Dot().at(boot.end)
        elm.Line().left().at(vb.center).tox(drv.VB[0])
        elm.Capacitor().down().at(vb.center).toy(drv.VS[1]).label(
            "Cboot\n100 nF", loc="bottom", fontsize=SMALL
        )
        vs = elm.Dot()
        elm.Line().left().at(vs.center).tox(drv.VS[0])
        # Los dos MOSFET en serie entre Vin y masa.
        m1 = elm.NFet().right().reverse().anchor("gate").at((X_FET - 1.37, drv.VS[1] + 1.35))
        elm.Label().at((m1.drain[0] + 0.3, m1.gate[1])).label("M1\nMIRLZ44N", halign="left")
        elm.Line().up().at(m1.drain).toy(TOP)
        elm.Vdd().theta(0).label("Vin  12 V")
        gate_route(drv.HO, m1.gate, "top")
        elm.Line().down().at(m1.source).toy(drv.VS[1])
        sw = elm.Dot().label("sw", loc="right", ofst=(0.1, 0.3))
        elm.Line().left().at(sw.center).tox(vs.center[0])
        m2 = elm.NFet().right().reverse().anchor("gate").at((X_FET - 1.37, drv.LO[1] - 1.05))
        elm.Line().up().at(m2.drain).toy(sw.center[1])
        elm.Label().at((m2.drain[0] + 0.3, m2.gate[1])).label("M2\nMIRLZ44N", halign="left")
        gate_route(drv.LO, m2.gate, "bottom")
        elm.Line().down(0.4).at(m2.source)
        elm.Ground().theta(0)
        output_filter(sw.center)
    return schem.to_svg(d)
