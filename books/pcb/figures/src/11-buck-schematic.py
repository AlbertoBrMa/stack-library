"""Capítulo 11: el esquema de la placa del buck de referencia (diseño books/pcb/designs/buck)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

TOP = 11.0
CAP_GND = 8.0
Y_BASE = 2.0
X_BASE = 4.4
X_PP = 7.6
Y_N = 4.5
Y_SW = 2.2
SMALL = 12
UNIT = 3.0  # la unidad de schemdraw por defecto
MU = "\N{MICRO SIGN}"


def input_side() -> None:
    """J1 y los tres condensadores de entrada, colgados del raíl de 12 V."""
    j1 = elm.Dot(open=True).at((0, TOP)).label("J1\n12 V", loc="left", fontsize=SMALL)
    elm.Line().right().at(j1.center).tox(X_PP + 4.5)
    caps = ((1.0, f"C3\n100 {MU}F\nelectr."), (2.7, f"C1\n22 {MU}F"), (4.4, f"C2\n22 {MU}F"))
    for x, name in caps:
        elm.Dot().at((x, TOP))
        polar = name.startswith("C3")
        cap = elm.Capacitor(polar=polar).down().at((x, TOP)).toy(CAP_GND)
        cap.label(name, loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0).at((x, CAP_GND))


def driver() -> Point:
    """El driver de lado alto del capítulo 8 de Potencia; devuelve el nudo g (emisores)."""
    pin = elm.Dot(open=True).at((0, Y_BASE)).label("J3-2\nPWM", loc="left", fontsize=SMALL)
    elm.Line().right(0.5).at(pin.center)
    split = elm.Dot()
    elm.Line().up(0.9)
    elm.Capacitor().right(UNIT * 0.8).label("C6  220 pF", loc="top", fontsize=SMALL)
    elm.Line().down(0.9)
    r1 = elm.Resistor().right(UNIT * 0.8).at(split.center)
    r1.label("R1  1 kΩ", loc="bottom", fontsize=SMALL)
    base = elm.Dot().center
    elm.Line().right().tox(X_BASE)
    q1 = elm.BjtNpn(circle=True).right().anchor("base")
    elm.Label().at((q1.collector[0] + 0.25, Y_BASE)).label("Q1", halign="left", fontsize=SMALL)
    elm.Resistor().down().at(base).toy(0).label("R3\n10 kΩ", loc="bottom", fontsize=SMALL)
    elm.Line().down().at(q1.emitter).toy(0)
    elm.Line().up().at(q1.collector).toy(Y_N)
    node = elm.Dot()
    elm.Resistor().up().toy(Y_N + 2.4).label("R2\n1 kΩ\n1206", loc="bottom", fontsize=SMALL)
    elm.Vdd().theta(0).label("+12 V", fontsize=SMALL)
    elm.Line().right().at(node.center).tox(X_PP)
    split2 = elm.Dot()
    elm.Line().up(1.0)
    q2 = elm.BjtNpn(circle=True).right().anchor("base")
    elm.Label().at((X_PP - 0.2, Y_N + 1.7)).label("Q2", halign="right", fontsize=SMALL)
    elm.Line().down(1.0).at(split2.center)
    q3 = elm.BjtPnp(circle=True).right().anchor("base")
    elm.Label().at((X_PP - 0.2, Y_N - 1.7)).label("Q3", halign="right", fontsize=SMALL)
    elm.Line().up(0.3).at(q2.collector)
    elm.Vdd().theta(0).label("+12 V", fontsize=SMALL)
    elm.Line().down().at(q3.collector).toy(0)
    elm.Line().at(q2.emitter).to(q3.emitter)
    g: Point = elm.Dot().at((q2.emitter[0], Y_N)).center
    elm.Line().left().at((q3.collector[0], 0)).tox(0.5)
    elm.Ground().theta(0).at((X_PP - 1.2, 0))
    return g


def output_side(g: Point) -> None:
    """M1, el diodo, la bobina, el condensador de salida y J2."""
    elm.Line().right(0.3).at(g)
    elm.Resistor().right(UNIT * 0.7).label("R4\n10 Ω", loc="bottom", fontsize=SMALL)
    m1 = elm.PFet().right().reverse().anchor("gate")
    elm.Label().at((m1.source[0] + 0.3, m1.gate[1] + 0.4)).label("M1\nIRF9540N",
                                                                  halign="left", fontsize=SMALL)
    elm.Line().up().at(m1.source).toy(TOP)
    elm.Line().down().at(m1.drain).toy(Y_SW)
    sw = elm.Dot().label("SW", loc="left", fontsize=SMALL).center
    d1 = elm.Diode().up().reverse().at((sw[0], 0)).to(sw)
    d1.label("D1\nSS34", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0).at((sw[0], 0))
    elm.Line().right(0.5).at(sw)
    elm.Inductor2(loops=4).right(UNIT).label(f"L1  100 {MU}H", loc="top", fontsize=SMALL)
    out = elm.Dot().center
    elm.Capacitor(polar=True).down().at(out).toy(0).label(f"C4\n100 {MU}F\nOS-CON", loc="bottom",
                                                          fontsize=SMALL)
    elm.Ground().theta(0).at((out[0], 0))
    elm.Line().right(1.2).at(out)
    elm.Dot(open=True).label("J2\n5 V, 1 A", loc="right", fontsize=SMALL)


def dividers() -> None:
    """Los dos divisores que llevan la entrada y la salida al ADC del ATmega por J3."""
    for x0, top, r_up, r_down, cap, pin in (
        (0.5, "+12 V", "R7  47 kΩ", "R8  10 kΩ", "C8  1 nF", "J3-1  VIN_ADC"),
        (8.5, "+5 V (en C4)", "R5  10 kΩ", "R6  10 kΩ", "C7  1 nF", "J3-4  VOUT_ADC"),
    ):
        elm.Vdd().theta(0).at((x0, -2.0)).label(top, fontsize=SMALL)
        elm.Resistor().down().at((x0, -2.0)).label(r_up, loc="bottom", fontsize=SMALL)
        mid = elm.Dot().center
        elm.Resistor().down().label(r_down, loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Line().right(2.6).at(mid)
        split = elm.Dot().center
        elm.Capacitor().down().label(cap, loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Line().right(1.2).at(split)
        elm.Dot(open=True).label(pin, loc="right", fontsize=SMALL)


def draw() -> str:
    with schem.drawing() as d:
        input_side()
        output_side(driver())
        dividers()
    return schem.to_svg(d)
