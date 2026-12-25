"""Capítulo 28: el cargador solar con MPPT (buck de referencia adaptado, medidas y ATmega)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 6.0
X_CIN, X_SW, X_BAT, X_CELL = 2.0, 6.2, 8.9, 12.0
Y_NEG = 2.2


def box(x: float, y: float, w: float, h: float, text: str) -> None:
    elm.Ic(pins=[], size=(w, h)).right().at((x, y)).anchor("center").label(text, fontsize=SMALL)


def net(point: tuple[float, float], text: str, loc: str) -> None:
    elm.Dot(open=True).at(point).label(text, loc=loc, fontsize=SMALL)


def power_path() -> None:
    elm.Solar().up().at((0, 0)).toy(TOP)
    elm.Label().at((-0.9, TOP / 2)).label("panel\n10 W", halign="right", fontsize=SMALL)
    elm.Line().right().at((0, TOP)).tox(X_CIN)
    elm.Dot().label("pv", loc="top", fontsize=SMALL)
    elm.Capacitor().down().at((X_CIN, TOP)).toy(0).label(
        "Cin\n22 \N{MICRO SIGN}F\n35 V", loc="bottom", fontsize=SMALL
    )
    elm.Line().right(1.0).at((X_CIN, TOP))
    m1 = elm.PFet().up().anchor("source").label("MIRF9540N", loc="bottom", fontsize=SMALL)
    elm.Line().right().at(m1.drain).tox(X_SW)
    elm.Dot().label("sw", loc="top", fontsize=SMALL)
    elm.Diode().down().at((X_SW, TOP)).toy(0).reverse().label("SS34", loc="bottom", fontsize=SMALL)
    elm.Inductor2().right().at((X_SW, TOP)).tox(X_BAT).label(
        "100 \N{MICRO SIGN}H, 3 A", loc="top", fontsize=SMALL
    )
    elm.Dot().label("bat", loc="top", fontsize=SMALL)
    elm.Capacitor().down().at((X_BAT, TOP)).toy(0).label(
        "Cout\n100 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL
    )
    elm.Fuse().right().at((X_BAT, TOP)).tox(X_CELL).label("3 A", loc="top", fontsize=SMALL)
    elm.Battery().down().at((X_CELL, TOP)).toy(Y_NEG).reverse()
    elm.Label().at((X_CELL - 0.5, 4.1)).label("LiFePO4\nANR26650", halign="right", fontsize=SMALL)
    elm.Dot()
    elm.Resistor().down().toy(0).label("Rm\n0,05 Ω", loc="bottom", fontsize=SMALL)
    elm.Line().left().at((X_CELL, 0)).tox(0)
    elm.Ground().theta(0).at((4.1, 0))
    elm.Line().up(1.2).at(m1.gate)
    box(m1.gate[0], m1.gate[1] + 1.9, 3.6, 1.4, "driver del cap. 8\n+ zener de 5,1 V")
    net((m1.gate[0] - 2.6, m1.gate[1] + 1.9), "OC1A", "left")
    elm.Line().right(0.8).at((m1.gate[0] - 2.6, m1.gate[1] + 1.9))


def measurements() -> None:
    elm.Line().up(1.3).at((1.1, TOP))
    net((1.1, TOP + 1.3), "ADC2 (100 k / 22 k)\ny el 7805 (5 V)", "top")
    elm.Dot().at((1.1, TOP))
    elm.Line().up(1.3).at((X_BAT + 0.9, TOP))
    elm.Dot().at((X_BAT + 0.9, TOP))
    net((X_BAT + 0.9, TOP + 1.3), "ADC0 (22 k / 47 k)", "top")
    elm.Line().right(1.0).at((X_CELL, Y_NEG))
    box(X_CELL + 2.1, Y_NEG, 2.2, 1.2, "MCP6002\n\N{MULTIPLICATION SIGN} 40")
    elm.Line().right(0.5).at((X_CELL + 3.2, Y_NEG))
    net((X_CELL + 3.7, Y_NEG), "ADC1", "right")
    elm.Thermistor().right().at((X_CELL + 0.9, 4.7)).length(2.2).label(
        "NTC 10 k, pegada\na la celda; 10 k a 5 V", loc="top", fontsize=SMALL
    )
    net((X_CELL + 3.1, 4.7), "ADC3", "right")
    elm.Line().down(0.6).at((X_CELL + 0.9, 4.7))
    elm.Ground().theta(0)


def draw() -> str:
    with schem.drawing() as d:
        power_path()
        measurements()
    return schem.to_svg(d)
