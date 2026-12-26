"""Capítulo 16: el reset con auto-reset y puente para debugWIRE, y el filtro amortiguado de AVCC."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MU = "\N{MICRO SIGN}"
SMALL = 12
UNIT = 3.0  # la unidad de schemdraw por defecto
TOP = 4.5  # raíl de +5 V del reset
Y_RST = 1.0
Y_AV = -3.5  # línea de AVCC
Y_GND = -8.0  # masa del ADC (patilla 21)


def reset() -> None:
    """DTR# -> C4 -> JP1 -> RESET, con R3 y D1 a +5 V y la salida a la patilla 29 y al ISP."""
    dtr = elm.Dot(open=True).at((0, Y_RST)).label("DTR#\nCH340C, 13", loc="left", fontsize=SMALL)
    elm.Capacitor().right(UNIT * 0.9).at(dtr.center).label("C4\n100 nF", loc="top", fontsize=SMALL)
    elm.Line().right(0.5)
    jp = elm.Dot()
    elm.Line().right(0.8).color(schem.BLUE_LINE).linewidth(4)
    elm.Dot()
    elm.Label().at((jp.center[0] + 0.4, Y_RST + 0.6)).label("JP1", fontsize=SMALL)
    elm.Label().at((jp.center[0] + 0.4, Y_RST - 0.7)).label(
        "se corta para\ndebugWIRE", fontsize=SMALL, color=schem.BLUE_LINE)
    elm.Line().right(0.8)
    node = elm.Dot()
    elm.Resistor().up().toy(TOP).label("R3\n10 kΩ", loc="bottom", fontsize=SMALL)
    elm.Line().right(UNIT * 0.8).at(node.center)
    split = elm.Dot()
    elm.Diode().up().toy(TOP).label("D1\n1N4148", loc="bottom", fontsize=SMALL)
    elm.Line().left().tox(node.center[0])
    elm.Vdd().theta(0).at((node.center[0], TOP)).label("+5 V")
    elm.Line().right(UNIT * 1.2).at(split.center)
    elm.Dot(open=True).label("RESET\nU1, 29 · ISP, 5", loc="right", fontsize=SMALL)


def avcc() -> None:
    """+5 V -> L1 -> AVCC, con C9 a la patilla 21, la rama R4-C10 y C11 en AREF."""
    elm.Dot(open=True).at((0.6, Y_AV)).label("+5 V", loc="left")
    elm.Inductor2(loops=3).right(UNIT).at((0.6, Y_AV)).label(f"L1\n10 {MU}H", loc="top",
                                                            fontsize=SMALL)
    c9 = elm.Dot()
    elm.Capacitor().down().toy(Y_GND).label("C9\n100 nF", loc="bottom", fontsize=SMALL)
    elm.Line().right(UNIT * 0.9).at(c9.center)
    r4 = elm.Dot()
    elm.Resistor().down(UNIT * 0.75).label("R4\n10 Ω", loc="bottom", fontsize=SMALL)
    elm.Capacitor().down().toy(Y_GND).label(f"C10\n1 {MU}F", loc="bottom", fontsize=SMALL)
    elm.Line().right(UNIT * 0.9).at(r4.center)
    elm.Dot(open=True).label("AVCC\nU1, 18", loc="right", fontsize=SMALL)
    x_ref = r4.center[0] + UNIT * 2.3
    aref = elm.Dot(open=True).at((x_ref, Y_AV)).label("AREF\nU1, 20", loc="right",
                                                         fontsize=SMALL)
    elm.Capacitor().down().at(aref.center).toy(Y_GND).label("C11\n100 nF", loc="bottom",
                                                             fontsize=SMALL)
    elm.Line().left().at((x_ref, Y_GND)).tox(c9.center[0])
    elm.Dot().at((r4.center[0], Y_GND))
    gnd = elm.Dot(open=True).at((x_ref + 1.2, Y_GND))
    gnd.label("GND\nU1, 21", loc="right", fontsize=SMALL)
    elm.Line().at((x_ref, Y_GND)).to(gnd.center)
    elm.Dot().at((x_ref, Y_GND))


def draw() -> str:
    with schem.drawing() as d:
        reset()
        avcc()
    return schem.to_svg(d)
